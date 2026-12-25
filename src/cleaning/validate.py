"""Validation suite and Before/After audit report generation."""

from pathlib import Path
import pandas as pd
from src.cleaning.audit_utils import snapshot_raw_fingerprints
from src.cleaning.standardize import CANONICAL_CITIES


def _add_check(
    records: list[dict[str, object]],
    check_id: str,
    category: str,
    description: str,
    expected: object,
    actual: object,
    passed: bool,
    details: str = "",
) -> None:
    records.append(
        {
            "check_id": check_id,
            "category": category,
            "description": description,
            "expected": str(expected),
            "actual": str(actual),
            "status": "PASS" if passed else "FAIL",
            "details": details,
        }
    )


def run_validations_and_build_reports(
    raw_dir: Path,
    raw_fingerprints_before: dict[str, dict[str, object]],
    raw_datasets: dict[str, object],
    orders_raw_with_lineage: pd.DataFrame,
    dup_stats: dict[str, int],
    removed_dups: pd.DataFrame,
    test_quarantine: pd.DataFrame,
    cleaned_tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Validate all cleaning invariants, financial conservation, dimension FKs,
    and raw-file immutability. Returns (cleaning_audit_df, before_after_report_df).
    """
    checks: list[dict[str, object]] = []

    orders_all = cleaned_tables["orders_cleaned_all"]
    delivered = cleaned_tables["orders_delivered"]
    refunded = cleaned_tables["orders_refunded"]
    cancelled = cleaned_tables["orders_cancelled"]

    # 1. Row-count & reconciliation checks
    raw_rows = len(orders_raw_with_lineage)
    _add_check(
        checks, "V01", "Row Counts", "Raw orders.csv row count",
        340249, raw_rows, raw_rows == 340249,
    )
    _add_check(
        checks, "V02", "Deduplication", "Duplicate rows removed",
        3702, len(removed_dups), len(removed_dups) == 3702,
        f"Exact pairs={dup_stats['exact_identical_pairs']}, Non-identical pairs={dup_stats['non_identical_pairs']}; "
        f"non-test={dup_stats['non_test_duplicate_rows_removed']}, test={dup_stats['test_duplicate_rows_removed']}",
    )
    _add_check(
        checks, "V03", "Test Quarantine", "Raw test rows quarantined",
        917, len(test_quarantine), len(test_quarantine) == 917,
        f"Unique test order_ids={test_quarantine['order_id'].nunique()}, duplicate test copies={int(test_quarantine['is_duplicate_copy'].sum())}",
    )
    _add_check(
        checks, "V04", "Row Counts", "Unique production events remaining (orders_cleaned_all)",
        335647, len(orders_all), len(orders_all) == 335647,
    )
    _add_check(
        checks, "V05", "Status Split", "Delivered production orders",
        316981, len(delivered), len(delivered) == 316981,
    )
    _add_check(
        checks, "V06", "Status Split", "Unique production refund rows",
        10005, len(refunded), len(refunded) == 10005,
    )
    _add_check(
        checks, "V07", "Status Split", "Unique production cancelled rows",
        8661, len(cancelled), len(cancelled) == 8661,
    )

    # Waterfall sum check
    status_sum = len(delivered) + len(refunded) + len(cancelled)
    _add_check(
        checks, "V08", "Row Counts", "Status tables sum equals orders_cleaned_all",
        len(orders_all), status_sum, status_sum == len(orders_all),
    )

    # 2. Uniqueness & standardization checks
    unique_prod_ids = orders_all["order_id"].is_unique and (
        len(orders_all) == orders_all["order_id"].nunique()
    )
    _add_check(
        checks, "V09", "Uniqueness", "Zero duplicate production order_ids",
        0, int(orders_all["order_id"].duplicated().sum()), unique_prod_ids,
    )

    city_set = set(orders_all["city"].unique())
    unmapped = len(city_set - CANONICAL_CITIES) + int(orders_all["city"].isna().sum())
    _add_check(
        checks, "V10", "Standardization", "Zero unmapped or non-canonical cities",
        0, unmapped, (unmapped == 0) and (city_set == CANONICAL_CITIES),
        f"Canonical cities observed: {sorted(city_set)}",
    )

    invalid_ts = int(orders_all["created_at_ist"].isna().sum()) + int(
        refunded["parent_created_at_ist"].isna().sum()
    )
    _add_check(
        checks, "V11", "Timestamps", "Zero invalid (NaT) timestamps after conversion",
        0, invalid_ts, invalid_ts == 0,
        f"IST range: {orders_all['created_at_ist'].min()} to {orders_all['created_at_ist'].max()}",
    )

    raw_utc_cnt = int(orders_raw_with_lineage["is_utc_raw"].sum())
    _add_check(
        checks, "V12", "Timestamps", "Raw UTC rows (legacy_pos) documented",
        102224, raw_utc_cnt, raw_utc_cnt == 102224,
        f"Retained UTC-origin rows in production cleaned table: {int(orders_all['is_utc_raw'].sum())}",
    )

    # 3. Refund-parent reconciliation check
    matched_refunds = int(delivered["is_refunded"].sum())
    _add_check(
        checks, "V13", "Refund Linkage", "Delivered orders flagged is_refunded match orders_refunded count",
        len(refunded), matched_refunds, matched_refunds == len(refunded),
        f"Full refunds={int(delivered['is_full_refund'].sum())}, Partial refunds={matched_refunds - int(delivered['is_full_refund'].sum())}",
    )

    # 4. Missing values preservation check
    deliv_missing_dm = int(delivered["delivered_minutes"].isna().sum())
    non_deliv_nonnull_dm = int(refunded["delivered_minutes"].notna().sum()) + int(
        cancelled["delivered_minutes"].notna().sum()
    )
    promo_mismatch = int(
        (orders_all["promo_code"].isna() != (orders_all["discount"] == 0.0)).sum()
    )
    _add_check(
        checks, "V14", "Missing Values", "delivered_minutes preserved as NaN on non-delivered & 0 missing on delivered",
        "0 missing on delivered / 0 filled on cancelled+refunded",
        f"delivered_missing={deliv_missing_dm}, non_delivered_filled={non_deliv_nonnull_dm}, promo_discount_mismatch={promo_mismatch}",
        deliv_missing_dm == 0 and non_deliv_nonnull_dm == 0 and promo_mismatch == 0,
    )

    # 5. Financial conservation checks (no unexpected loss of GMV, discount, or delivery_fee)
    unique_test = test_quarantine.loc[~test_quarantine["is_duplicate_copy"]]
    raw_gmv = float(orders_raw_with_lineage["gmv"].sum())
    reconstructed_gmv = float(
        orders_all["gmv"].sum() + removed_dups["gmv"].sum() + unique_test["gmv"].sum()
    )
    gmv_diff = abs(raw_gmv - reconstructed_gmv)

    raw_disc = float(orders_raw_with_lineage["discount"].sum())
    reconstructed_disc = float(
        orders_all["discount"].sum() + removed_dups["discount"].sum() + unique_test["discount"].sum()
    )
    disc_diff = abs(raw_disc - reconstructed_disc)

    raw_fee = float(orders_raw_with_lineage["delivery_fee"].sum())
    reconstructed_fee = float(
        orders_all["delivery_fee"].sum()
        + removed_dups["delivery_fee"].sum()
        + unique_test["delivery_fee"].sum()
    )
    fee_diff = abs(raw_fee - reconstructed_fee)

    net_gmv_expected = float(delivered["gmv"].sum() + refunded["gmv"].sum())
    net_gmv_actual = float(delivered["net_gmv"].sum())
    net_gmv_diff = abs(net_gmv_expected - net_gmv_actual)

    fin_ok = max(gmv_diff, disc_diff, fee_diff, net_gmv_diff) < 1e-3
    _add_check(
        checks, "V15", "Financial Conservation", "Zero unexpected loss across GMV, discount, delivery_fee & net_gmv",
        "< 0.001 delta",
        f"gmv_delta={gmv_diff:.6f}, disc_delta={disc_diff:.6f}, fee_delta={fee_diff:.6f}, net_gmv_delta={net_gmv_diff:.6f}",
        fin_ok,
        f"Production Delivered GMV={delivered['gmv'].sum():,.2f}, Refund GMV={refunded['gmv'].sum():,.2f}, "
        f"Delivered Net GMV={net_gmv_actual:,.2f}, Cancelled GMV={cancelled['gmv'].sum():,.2f}",
    )

    # 6. Dimension & foreign-key integrity checks
    customers = raw_datasets["customers"]
    stores = raw_datasets["stores"]
    riders = raw_datasets["riders"]
    exp = raw_datasets["experiment_assignment"]
    rider_costs = raw_datasets["cost_rider_by_hour"]

    unmatched_cust = len(set(orders_all["customer_id"]) - set(customers["customer_id"]))
    unmatched_store = len(set(orders_all["store_id"]) - set(stores["store_id"]))
    unmatched_rider = len(set(orders_all["rider_id"]) - set(riders["rider_id"]))

    orders_store_city = orders_all[["store_id", "city"]].merge(
        stores[["store_id", "city"]], on="store_id", suffixes=("_ord", "_store")
    )
    store_city_mismatch = int((orders_store_city["city_ord"] != orders_store_city["city_store"]).sum())

    orders_rider_city = orders_all[["rider_id", "city"]].merge(
        riders[["rider_id", "city"]], on="rider_id", suffixes=("_ord", "_rider")
    )
    rider_city_mismatch = int((orders_rider_city["city_ord"] != orders_rider_city["city_rider"]).sum())

    orders_cust_city = orders_all[["customer_id", "city"]].merge(
        customers[["customer_id", "city"]], on="customer_id", suffixes=("_ord", "_cust")
    )
    cust_city_mismatch = int((orders_cust_city["city_ord"] != orders_cust_city["city_cust"]).sum())

    cost_sheet = raw_datasets["cost_sheet"]
    required_cost_keys = {
        "gross_margin_on_goods",
        "packaging_cost_per_order",
        "night_store_cost_per_store_per_night_inr",
    }
    cost_keys_ok = required_cost_keys.issubset(set(cost_sheet.keys()))

    dim_ok = (
        unmatched_cust == 0
        and unmatched_store == 0
        and unmatched_rider == 0
        and store_city_mismatch == 0
        and rider_city_mismatch == 0
        and cust_city_mismatch == 0
        and customers["customer_id"].is_unique
        and stores["store_id"].is_unique
        and riders["rider_id"].is_unique
        and exp["customer_id"].is_unique
        and set(rider_costs["hour"]) == set(range(24))
        and cost_keys_ok
    )
    _add_check(
        checks, "V16", "Referential Integrity", "All production FKs, city matches, dimension PKs, and cost tables valid",
        0,
        f"unmatched_cust={unmatched_cust}, unmatched_store={unmatched_store}, unmatched_rider={unmatched_rider}, "
        f"store_city_mismatch={store_city_mismatch}, rider_city_mismatch={rider_city_mismatch}, cust_city_mismatch={cust_city_mismatch}",
        dim_ok,
    )

    # 7. Raw files immutability check (SHA-256 & mtime comparison)
    raw_fingerprints_after = snapshot_raw_fingerprints(raw_dir)
    raw_unchanged = raw_fingerprints_before == raw_fingerprints_after
    _add_check(
        checks, "V17", "Source Integrity", "All 9 files in data/raw/ remain byte-for-byte unchanged",
        True, raw_unchanged, raw_unchanged,
        f"Verified SHA-256 & mtime across {len(raw_fingerprints_after)} raw files",
    )

    audit_df = pd.DataFrame(checks)
    if (audit_df["status"] != "PASS").any():
        failed = audit_df.loc[audit_df["status"] != "PASS", ["check_id", "description", "expected", "actual"]]
        raise RuntimeError(f"Validation failed!\n{failed.to_string(index=False)}")

    # Build structured Before-and-After comparison table
    raw_pos_gmv = float(orders_raw_with_lineage.loc[orders_raw_with_lineage["gmv"] > 0, "gmv"].sum())
    raw_neg_gmv = float(orders_raw_with_lineage.loc[orders_raw_with_lineage["gmv"] < 0, "gmv"].sum())
    clean_pos_gmv = float(orders_all.loc[orders_all["gmv"] > 0, "gmv"].sum())
    clean_neg_gmv = float(orders_all.loc[orders_all["gmv"] < 0, "gmv"].sum())

    before_after_rows = [
        ("Total order rows", len(orders_raw_with_lineage), len(orders_all), len(orders_all) - len(orders_raw_with_lineage), "Removed 3,702 duplicate rows & 900 unique test orders (from 917 raw test rows)"),
        ("Unique order_ids", orders_raw_with_lineage["order_id"].nunique(), orders_all["order_id"].nunique(), orders_all["order_id"].nunique() - orders_raw_with_lineage["order_id"].nunique(), "Excluded 900 unique test order_ids into quarantine"),
        ("Duplicate order rows", int(orders_raw_with_lineage["order_id"].duplicated().sum()), 0, -int(orders_raw_with_lineage["order_id"].duplicated().sum()), "Saved 3,702 removed duplicate rows in data/audit/duplicate_rows_removed.csv"),
        ("Test order rows (is_test=True)", int(orders_raw_with_lineage["is_test"].sum()), 0, -int(orders_raw_with_lineage["is_test"].sum()), "Quarantined all 917 raw test rows in data/audit/test_orders_quarantine.csv"),
        ("DELIVERED rows", int((orders_raw_with_lineage["status"] == "DELIVERED").sum()), len(delivered), len(delivered) - int((orders_raw_with_lineage["status"] == "DELIVERED").sum()), "3,477 dup rows + 870 unique test orders separated"),
        ("REFUNDED rows", int((orders_raw_with_lineage["status"] == "REFUNDED").sum()), len(refunded), len(refunded) - int((orders_raw_with_lineage["status"] == "REFUNDED").sum()), "123 dup refund rows removed; 10,005 linked via -R to parent delivered orders"),
        ("CANCELLED rows", int((orders_raw_with_lineage["status"] == "CANCELLED").sum()), len(cancelled), len(cancelled) - int((orders_raw_with_lineage["status"] == "CANCELLED").sum()), "102 dup cancelled rows + 30 unique test cancelled orders separated"),
        ("Distinct city strings", orders_raw_with_lineage["city_raw"].nunique(), orders_all["city"].nunique(), orders_all["city"].nunique() - orders_raw_with_lineage["city_raw"].nunique(), "13 raw city variants mapped to 4 canonical cities"),
        ("UTC-formatted rows (legacy_pos)", raw_utc_cnt, 0, -raw_utc_cnt, "Converted all UTC timestamps to IST; preserved is_utc_raw flag (102,224)"),
        ("Unparseable timestamps (NaT)", 0, 0, 0, "Zero invalid timestamps before or after conversion"),
        ("Missing delivered_minutes", int(orders_raw_with_lineage["delivered_minutes"].isna().sum()), int(orders_all["delivered_minutes"].isna().sum()), int(orders_all["delivered_minutes"].isna().sum()) - int(orders_raw_with_lineage["delivered_minutes"].isna().sum()), "Preserved as NaN on CANCELLED (8,661) + REFUNDED (10,005); 0 missing on DELIVERED"),
        ("Missing promo_code", int(orders_raw_with_lineage["promo_code"].isna().sum()), int(orders_all["promo_code"].isna().sum()), int(orders_all["promo_code"].isna().sum()) - int(orders_raw_with_lineage["promo_code"].isna().sum()), "Preserved as NaN where discount == 0.0"),
        ("Positive GMV sum (INR)", round(raw_pos_gmv, 2), round(clean_pos_gmv, 2), round(clean_pos_gmv - raw_pos_gmv, 2), f"Delivered GMV={delivered['gmv'].sum():.2f} + Cancelled GMV={cancelled['gmv'].sum():.2f}"),
        ("Negative GMV / Refunds sum (INR)", round(raw_neg_gmv, 2), round(clean_neg_gmv, 2), round(clean_neg_gmv - raw_neg_gmv, 2), "Difference equals 123 duplicate refund copies removed"),
        ("Delivered Net GMV (INR)", "N/A (unlinked)", round(net_gmv_actual, 2), "N/A", "Delivered GMV + Refund GMV across 316,981 delivered orders"),
    ]

    before_after_df = pd.DataFrame(
        before_after_rows,
        columns=["metric", "before_raw", "after_cleaned", "delta", "notes"],
    )
    return audit_df, before_after_df
