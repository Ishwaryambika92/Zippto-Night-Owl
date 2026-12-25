"""Duplicate verification, deterministic source-system reconciliation, and test quarantine."""

import pandas as pd
from src.cleaning.standardize import CANONICAL_CITIES

BUSINESS_COMPARE_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

SOURCE_PRIORITY = {"app": 1, "legacy_pos": 2}


def _classify_duplicate_pair(group_df: pd.DataFrame) -> str:
    """Classify a duplicate order_id group into exact or non-identical conflict type."""
    diff_city_raw = group_df["city_raw"].nunique(dropna=False) > 1
    diff_source_or_ts = (
        group_df["source_system"].nunique(dropna=False) > 1
        or group_df["created_at_raw"].nunique(dropna=False) > 1
    )
    if not diff_city_raw and not diff_source_or_ts:
        return "EXACT_IDENTICAL"
    if diff_city_raw and not diff_source_or_ts:
        return "CITY_VARIANT_ONLY"
    if not diff_city_raw and diff_source_or_ts:
        return "SOURCE_SYSTEM_AND_TS_ONLY"
    return "BOTH_CITY_AND_SOURCE_TS"


def verify_and_deduplicate_orders(df_standardized: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """
    Assert zero business-column conflicts across duplicate order_ids,
    keep one deterministic record per order_id, and return removed rows for audit.
    """
    df = df_standardized.copy()
    dup_mask = df.duplicated(subset=["order_id"], keep=False)
    dup_rows = df.loc[dup_mask].copy()

    # Assert every repeated order_id has identical normalized values across all business columns
    grouped = dup_rows.groupby("order_id", sort=False)
    mismatched_cols: dict[str, int] = {}
    for col in BUSINESS_COMPARE_COLS:
        conflicts = int((grouped[col].nunique(dropna=False) > 1).sum())
        if conflicts > 0:
            mismatched_cols[col] = conflicts
    if mismatched_cols:
        raise ValueError(
            f"Business-column mismatches found within duplicate order_ids after standardization: {mismatched_cols}"
        )

    # Compute pair-level diagnostic classification and source list vectorized before dropping
    diff_city_raw = grouped["city_raw"].nunique(dropna=False) > 1
    diff_source_or_ts = (grouped["source_system"].nunique(dropna=False) > 1) | (
        grouped["created_at_raw"].nunique(dropna=False) > 1
    )
    dup_type = pd.Series("EXACT_IDENTICAL", index=diff_city_raw.index)
    dup_type[diff_city_raw & (~diff_source_or_ts)] = "CITY_VARIANT_ONLY"
    dup_type[(~diff_city_raw) & diff_source_or_ts] = "SOURCE_SYSTEM_AND_TS_ONLY"
    dup_type[diff_city_raw & diff_source_or_ts] = "BOTH_CITY_AND_SOURCE_TS"

    dup_meta = pd.DataFrame(
        {
            "duplicate_type": dup_type,
            "duplicate_sources_seen": grouped["source_system"].agg(
                lambda s: ",".join(sorted(s.unique()))
            ),
            "raw_row_occurrences": grouped.size(),
        }
    )
    dup_meta.index.name = "order_id"

    # Deterministic priority sorting: app (1) > legacy_pos (2), canonical raw city first, original index
    df["source_priority"] = df["source_system"].map(SOURCE_PRIORITY)
    df["raw_city_not_canonical"] = (~df["city_raw"].isin(CANONICAL_CITIES)).astype("int64")
    df = df.sort_values(
        ["order_id", "source_priority", "raw_city_not_canonical", "source_row_index"],
        kind="mergesort",
    )

    is_removed = df.duplicated(subset=["order_id"], keep="first")
    kept = df.loc[~is_removed].copy()
    removed = df.loc[is_removed].copy()

    # Attach lineage info to kept & removed tables
    kept = kept.merge(dup_meta[["duplicate_sources_seen"]], on="order_id", how="left")
    kept["had_duplicate_in_raw"] = kept["duplicate_sources_seen"].notna()
    kept["duplicate_sources_seen"] = kept["duplicate_sources_seen"].fillna(kept["source_system"])

    kept_lookup = kept.set_index("order_id")[["source_row_index", "source_system"]].rename(
        columns={
            "source_row_index": "kept_source_row_index",
            "source_system": "kept_source_system",
        }
    )
    removed = removed.merge(dup_meta, on="order_id", how="left").merge(
        kept_lookup, on="order_id", how="left"
    )

    # Drop temporary sort helper columns from kept and removed
    helper_cols = ["source_priority", "raw_city_not_canonical"]
    kept = kept.drop(columns=helper_cols).sort_values("source_row_index").reset_index(drop=True)
    removed = removed.drop(columns=helper_cols).sort_values("source_row_index").reset_index(drop=True)

    type_counts = dup_meta["duplicate_type"].value_counts().to_dict()
    stats = {
        "total_duplicate_rows_removed": len(removed),
        "unique_duplicate_order_ids": len(dup_meta),
        "exact_identical_pairs": int(type_counts.get("EXACT_IDENTICAL", 0)),
        "city_variant_only_pairs": int(type_counts.get("CITY_VARIANT_ONLY", 0)),
        "source_system_and_ts_only_pairs": int(type_counts.get("SOURCE_SYSTEM_AND_TS_ONLY", 0)),
        "both_city_and_source_ts_pairs": int(type_counts.get("BOTH_CITY_AND_SOURCE_TS", 0)),
        "non_identical_pairs": int(
            len(dup_meta) - type_counts.get("EXACT_IDENTICAL", 0)
        ),
        "non_test_duplicate_rows_removed": int((~removed["is_test"]).sum()),
        "test_duplicate_rows_removed": int(removed["is_test"].sum()),
    }
    return kept, removed, stats


def quarantine_test_orders(
    df_standardized_raw: pd.DataFrame, df_dedup: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Separate production rows (is_test == False) from test rows.
    Builds test_orders_quarantine from all raw test rows (917) with a flag marking
    which rows were duplicate copies (17) vs unique test orders (900).
    """
    prod_orders = df_dedup.loc[~df_dedup["is_test"]].copy().reset_index(drop=True)

    raw_test = (
        df_standardized_raw.loc[df_standardized_raw["is_test"]]
        .copy()
        .sort_values("source_row_index")
    )
    # Mark which test rows were the winning primary records vs duplicate copies
    kept_test_indices = set(df_dedup.loc[df_dedup["is_test"], "source_row_index"])
    raw_test["is_duplicate_copy"] = ~raw_test["source_row_index"].isin(kept_test_indices)
    raw_test = raw_test.reset_index(drop=True)

    return prod_orders, raw_test
