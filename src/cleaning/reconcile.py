"""Refund reconciliation (-R convention), parent timestamp linking, and status table separation."""

import pandas as pd


def reconcile_refunds_and_split_statuses(
    prod_orders: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """
    Separate production events by status, link -R refunds to parent DELIVERED orders,
    preserve both refund and parent timestamps, and enrich delivered orders with net GMV.
    """
    df = prod_orders.copy()
    df["has_promo"] = df["promo_code"].notna()

    # Verify -R suffix invariant strictly follows REFUNDED status
    ends_with_r = df["order_id"].str.endswith("-R")
    bad_non_refund_r = df.loc[(df["status"] != "REFUNDED") & ends_with_r]
    bad_refund_no_r = df.loc[(df["status"] == "REFUNDED") & (~ends_with_r)]
    if len(bad_non_refund_r) > 0 or len(bad_refund_no_r) > 0:
        raise ValueError(
            f"-R suffix invariant violated: non_refund_with_r={len(bad_non_refund_r)}, "
            f"refund_without_r={len(bad_refund_no_r)}"
        )

    delivered_base = df.loc[df["status"] == "DELIVERED"].copy().reset_index(drop=True)
    refunded_base = df.loc[df["status"] == "REFUNDED"].copy().reset_index(drop=True)
    cancelled_base = df.loc[df["status"] == "CANCELLED"].copy().reset_index(drop=True)

    # Link each REFUNDED row to its parent DELIVERED order via stripped -R ID
    refunded_base["parent_order_id"] = refunded_base["order_id"].str.removesuffix("-R")
    if not refunded_base["parent_order_id"].is_unique:
        raise ValueError("Multiple REFUNDED rows point to the same parent_order_id.")

    parent_cols = delivered_base[
        [
            "order_id",
            "customer_id",
            "store_id",
            "city",
            "created_at_ist",
            "order_date_ist",
            "order_hour_ist",
            "is_night",
            "is_since_launch",
            "gmv",
            "discount",
            "delivery_fee",
        ]
    ].rename(
        columns={
            "order_id": "parent_order_id",
            "customer_id": "parent_customer_id",
            "store_id": "parent_store_id",
            "city": "parent_city",
            "created_at_ist": "parent_created_at_ist",
            "order_date_ist": "parent_order_date_ist",
            "order_hour_ist": "parent_order_hour_ist",
            "is_night": "parent_is_night",
            "is_since_launch": "parent_is_since_launch",
            "gmv": "parent_gmv",
            "discount": "parent_discount",
            "delivery_fee": "parent_delivery_fee",
        }
    )

    refunded_enriched = refunded_base.merge(parent_cols, on="parent_order_id", how="left")

    # Verify 100% parent linkage & attribute consistency
    unmatched_cnt = int(refunded_enriched["parent_created_at_ist"].isna().sum())
    if unmatched_cnt > 0:
        raise ValueError(f"{unmatched_cnt} REFUNDED rows failed to match a parent DELIVERED order.")

    cust_mismatch = int((refunded_enriched["customer_id"] != refunded_enriched["parent_customer_id"]).sum())
    store_mismatch = int((refunded_enriched["store_id"] != refunded_enriched["parent_store_id"]).sum())
    city_mismatch = int((refunded_enriched["city"] != refunded_enriched["parent_city"]).sum())
    if cust_mismatch or store_mismatch or city_mismatch:
        raise ValueError(
            f"Refund-parent attribute mismatch: customer={cust_mismatch}, "
            f"store={store_mismatch}, city={city_mismatch}"
        )

    over_refund = int((refunded_enriched["gmv"].abs() > refunded_enriched["parent_gmv"] + 1e-6).sum())
    if over_refund > 0:
        raise ValueError(f"{over_refund} refund rows exceed their parent order GMV.")

    refunded_enriched["refund_abs_gmv"] = refunded_enriched["gmv"].abs().round(2)
    refunded_enriched["refund_lag_hours"] = (
        (refunded_enriched["created_at_ist"] - refunded_enriched["parent_created_at_ist"])
        .dt.total_seconds()
        .div(3600.0)
        .round(4)
    )
    refunded_enriched = refunded_enriched.drop(
        columns=["parent_customer_id", "parent_store_id", "parent_city"]
    )

    # Enrich DELIVERED table with refund amount and net GMV (without profitability math)
    delivered_base["is_on_time"] = (
        delivered_base["delivered_minutes"] <= delivered_base["promised_minutes"]
    )
    refund_for_delivered = refunded_enriched[
        [
            "parent_order_id",
            "order_id",
            "created_at_ist",
            "gmv",
            "refund_abs_gmv",
        ]
    ].rename(
        columns={
            "parent_order_id": "order_id",
            "order_id": "refund_order_id",
            "created_at_ist": "refund_created_at_ist",
            "gmv": "refund_gmv",
        }
    )

    delivered_enriched = delivered_base.merge(refund_for_delivered, on="order_id", how="left")
    delivered_enriched["is_refunded"] = delivered_enriched["refund_order_id"].notna()
    delivered_enriched["refund_gmv"] = delivered_enriched["refund_gmv"].fillna(0.0).round(2)
    delivered_enriched["refund_abs_gmv"] = delivered_enriched["refund_abs_gmv"].fillna(0.0).round(2)
    delivered_enriched["is_full_refund"] = delivered_enriched["is_refunded"] & (
        (delivered_enriched["refund_abs_gmv"] - delivered_enriched["gmv"]).abs() < 0.02
    )
    delivered_enriched["net_gmv"] = (
        delivered_enriched["gmv"] + delivered_enriched["refund_gmv"]
    ).round(2)

    # Attach parent linkage columns onto REFUNDED rows inside master orders_cleaned_all
    refund_parent_meta = refunded_enriched[
        [
            "order_id",
            "parent_order_id",
            "parent_created_at_ist",
            "parent_is_night",
            "parent_is_since_launch",
        ]
    ]
    orders_cleaned_all = df.merge(refund_parent_meta, on="order_id", how="left")
    orders_cleaned_all["parent_is_night"] = orders_cleaned_all["parent_is_night"].astype("boolean")
    orders_cleaned_all["parent_is_since_launch"] = orders_cleaned_all["parent_is_since_launch"].astype("boolean")

    # Sort deterministically for clean downstream consumption while retaining source_row_index
    orders_cleaned_all = orders_cleaned_all.sort_values(["created_at_ist", "order_id"]).reset_index(drop=True)
    delivered_enriched = delivered_enriched.sort_values(["created_at_ist", "order_id"]).reset_index(drop=True)
    refunded_enriched = refunded_enriched.sort_values(["created_at_ist", "order_id"]).reset_index(drop=True)
    cancelled_base = cancelled_base.sort_values(["created_at_ist", "order_id"]).reset_index(drop=True)

    return {
        "orders_cleaned_all": orders_cleaned_all,
        "orders_delivered": delivered_enriched,
        "orders_refunded": refunded_enriched,
        "orders_cancelled": cancelled_base,
    }
