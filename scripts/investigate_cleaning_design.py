"""
Zippto Night Owl - Phase 2: Read-Only Cleaning Design Investigation
====================================================================
Inspects actual raw records in `data/raw/` to design deterministic cleaning,
reconciliation, standardization, and audit rules without modifying any raw data
or executing destructive operations.
"""

from pathlib import Path
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1200)
pd.set_option("display.max_colwidth", 120)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

CITY_MAP = {
    "Bengaluru": "Bengaluru",
    "bengaluru ": "Bengaluru",
    "Bangalore": "Bengaluru",
    "BLR": "Bengaluru",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Bombay": "Mumbai",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Gurgaon": "Gurugram",
    "Hyderabad": "Hyderabad",
    "hyderabad ": "Hyderabad",
    "Hyd": "Hyderabad",
}


def convert_to_ist(df: pd.DataFrame) -> pd.Series:
    """Convert raw `created_at` to IST (timezone-naive Asia/Kolkata) using `source_system`."""
    ist_ts = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    app_mask = df["source_system"] == "app"
    pos_mask = df["source_system"] == "legacy_pos"

    ist_ts.loc[app_mask] = pd.to_datetime(
        df.loc[app_mask, "created_at"], format="%Y-%m-%d %H:%M:%S"
    )
    utc_parsed = pd.to_datetime(
        df.loc[pos_mask, "created_at"], format="%Y-%m-%dT%H:%M:%SZ", utc=True
    )
    ist_ts.loc[pos_mask] = utc_parsed.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    return ist_ts


def main() -> None:
    orders = pd.read_csv(RAW_DIR / "orders.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")

    print("=" * 90)
    print("A. CHECK FOR HIDDEN EMPTY / WHITESPACE STRINGS ACROSS ALL TABLES")
    print("=" * 90)
    for name, df in [
        ("orders.csv", orders),
        ("customers.csv", customers),
        ("stores.csv", stores),
        ("riders.csv", riders),
        ("experiment_assignment.csv", exp),
    ]:
        str_cols = df.select_dtypes(include=["object", "string"]).columns
        issues = {}
        for col in str_cols:
            s = df[col].dropna()
            empty_ws = int((s.str.strip() == "").sum())
            lead_trail = int((s != s.str.strip()).sum())
            if empty_ws > 0 or lead_trail > 0:
                issues[col] = {"empty_or_ws_only": empty_ws, "leading_or_trailing_ws": lead_trail}
        print(f"{name}: {issues if issues else 'No empty or leading/trailing-whitespace issues'}")

    print("\n" + "=" * 90)
    print("B. DEEP DIVE ON ALL 3,702 DUPLICATE ORDER_ID PAIRS")
    print("=" * 90)
    dup_mask = orders.duplicated(subset=["order_id"], keep=False)
    dups = orders.loc[dup_mask].copy()
    dups["city_std"] = dups["city"].map(CITY_MAP)
    dups["created_at_ist"] = convert_to_ist(dups)

    # Sort each pair consistently so row_a vs row_b comparison is clear
    dups = dups.sort_values(["order_id", "source_system", "created_at", "city"]).reset_index()
    even = dups.iloc[::2].reset_index(drop=True)
    odd = dups.iloc[1::2].reset_index(drop=True)

    assert (even["order_id"] == odd["order_id"]).all(), "Expected all duplicate order_ids to occur in pairs!"

    exact_pair = pd.Series(True, index=even.index)
    for col in orders.columns:
        exact_pair &= even[col].eq(odd[col]) | (even[col].isna() & odd[col].isna())

    diff_city_raw = even["city"] != odd["city"]
    diff_source = even["source_system"] != odd["source_system"]
    diff_created_raw = even["created_at"] != odd["created_at"]
    diff_city_std = even["city_std"] != odd["city_std"]
    diff_ist = even["created_at_ist"] != odd["created_at_ist"]

    conflict_type = pd.Series("UNKNOWN", index=even.index)
    conflict_type[exact_pair] = "1_EXACT_IDENTICAL_PAIR"
    conflict_type[(~exact_pair) & diff_city_raw & (~diff_source) & (~diff_created_raw)] = "2_CITY_VARIANT_ONLY"
    conflict_type[(~exact_pair) & (~diff_city_raw) & diff_source & diff_created_raw] = "3_SOURCE_SYSTEM_AND_TS_ONLY"
    conflict_type[(~exact_pair) & diff_city_raw & diff_source & diff_created_raw] = "4_BOTH_CITY_AND_SOURCE_TS"

    print("Breakdown of all 3,702 duplicate pairs:")
    print(conflict_type.value_counts().sort_index().to_string())
    print("\nBreakdown by status & conflict type:")
    print(pd.crosstab(even["status"], conflict_type, margins=True).to_string())
    print("\nBreakdown by is_test & conflict type:")
    print(pd.crosstab(even["is_test"], conflict_type, margins=True).to_string())

    print("\nAfter standardizing city + converting UTC->IST:")
    print(f"  Pairs still differing in city_std: {int(diff_city_std.sum())}")
    print(f"  Pairs still differing in created_at_ist: {int(diff_ist.sum())}")
    if diff_ist.any():
        deltas = (even.loc[diff_ist, "created_at_ist"] - odd.loc[diff_ist, "created_at_ist"]).abs()
        print("  IST delta stats when differing:", deltas.describe())
    other_diffs = {}
    for col in orders.columns:
        if col in {"city", "created_at", "source_system"}:
            continue
        mism = ~(even[col].eq(odd[col]) | (even[col].isna() & odd[col].isna()))
        if mism.any():
            other_diffs[col] = int(mism.sum())
    print(f"  Pairs differing in ANY other column: {other_diffs if other_diffs else 'NONE (0 pairs)'}")

    # Check source_system breakdown for exact duplicates
    print("\nAmong 1,133 EXACT duplicate pairs, source_system & status:")
    print(pd.crosstab(even.loc[exact_pair, "status"], even.loc[exact_pair, "source_system"], margins=True).to_string())

    canonical_cities = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
    cross_dups = dups[dups["order_id"].isin(even.loc[diff_source, "order_id"])]
    print("\nAmong 1,547 cross-system duplicate pairs, canonical raw city rate by source_system:")
    print(
        pd.crosstab(
            cross_dups["source_system"],
            cross_dups["city"].isin(canonical_cities).rename("is_canonical_raw_city"),
            margins=True,
        ).to_string()
    )

    print("\nTest duplicate pairs (17) by status:")
    print(even.loc[even["is_test"], "status"].value_counts().to_string())

    # Show 2 concrete real examples of each non-identical conflict bucket + 1 exact + 1 refund dup + 1 cancelled dup + 1 test dup
    for label in [
        "1_EXACT_IDENTICAL_PAIR",
        "2_CITY_VARIANT_ONLY",
        "3_SOURCE_SYSTEM_AND_TS_ONLY",
        "4_BOTH_CITY_AND_SOURCE_TS",
    ]:
        sample_oids = even.loc[conflict_type == label, "order_id"].head(2).tolist()
        print(f"\n--- Sample pairs for {label}: {sample_oids} ---")
        print(
            dups[dups["order_id"].isin(sample_oids)][
                ["index", "order_id", "store_id", "city", "city_std", "created_at", "created_at_ist", "source_system", "status", "gmv", "is_test"]
            ].to_string(index=False)
        )

    for special_name, cond in [
        ("REFUNDED non-identical duplicate", (even["status"] == "REFUNDED") & (~exact_pair)),
        ("CANCELLED non-identical duplicate", (even["status"] == "CANCELLED") & (~exact_pair)),
        ("TEST (is_test=True) duplicate", even["is_test"]),
    ]:
        if cond.any():
            oid = even.loc[cond, "order_id"].iloc[0]
            print(f"\n--- Sample pair for {special_name}: {oid} ---")
            print(
                dups[dups["order_id"] == oid][
                    ["index", "order_id", "customer_id", "store_id", "city", "created_at", "created_at_ist", "source_system", "status", "gmv", "is_test"]
                ].to_string(index=False)
            )

    print("\n" + "=" * 90)
    print("C. CITY STANDARDIZATION & CROSS-TABLE CONSISTENCY CHECK")
    print("=" * 90)
    unmapped_cities = set(orders["city"].unique()) - set(CITY_MAP.keys())
    print("Unmapped raw city strings in orders.csv:", unmapped_cities)
    orders_city_std = orders["city"].map(CITY_MAP)
    orders_with_store = orders[["order_id", "store_id", "rider_id", "customer_id", "is_test"]].copy()
    orders_with_store["orders_city_std"] = orders_city_std
    orders_with_store = orders_with_store.merge(stores[["store_id", "city"]], on="store_id", how="left").rename(columns={"city": "store_city"})
    orders_with_store = orders_with_store.merge(riders[["rider_id", "city"]], on="rider_id", how="left").rename(columns={"city": "rider_city"})
    orders_with_store = orders_with_store.merge(customers[["customer_id", "city"]], on="customer_id", how="left").rename(columns={"city": "customer_city"})

    print("orders_city_std != store_city count:", int((orders_with_store["orders_city_std"] != orders_with_store["store_city"]).sum()))
    print("orders_city_std != rider_city count:", int((orders_with_store["orders_city_std"] != orders_with_store["rider_city"]).sum()))
    non_test_cust = orders_with_store[~orders_with_store["is_test"]]
    print("Non-test orders where orders_city_std != customer_city:", int((non_test_cust["orders_city_std"] != non_test_cust["customer_city"]).sum()))

    print("\n" + "=" * 90)
    print("D. TIMESTAMP CONVERSION & BOUNDARY CHECKS (IST)")
    print("=" * 90)
    all_ist = convert_to_ist(orders)
    print(f"Total rows: {len(all_ist):,}, Failed conversions (NaT): {int(all_ist.isna().sum())}")
    print(f"Overall IST min: {all_ist.min()} | IST max: {all_ist.max()}")
    # Check boundary exactness around 04:00:00 and 00:00:00 and 2026-09-28 00:00:00
    t_str = all_ist.dt.strftime("%H:%M:%S")
    print("Orders placed at exact '00:00:00' IST:", int((t_str == "00:00:00").sum()))
    print("Orders placed at exact '04:00:00' IST:", int((t_str == "04:00:00").sum()))
    print("Orders placed at '2026-09-28 00:00:00' IST:", int((all_ist == pd.Timestamp("2026-09-28 00:00:00")).sum()))
    print("Orders by source_system in night window (hours 0..3 IST):")
    night_mask = all_ist.dt.hour.isin([0, 1, 2, 3])
    print(pd.crosstab(orders["source_system"], night_mask.rename("is_night_hour_0_to_3_ist"), margins=True).to_string())

    print("\n" + "=" * 90)
    print("E. REFUND RECONCILIATION (-R CONVENTION) & CANCELLED ORDERS CHECK")
    print("=" * 90)
    orders["created_at_ist"] = all_ist
    orders["city_std"] = orders_city_std

    # Simulate deduplicated view in memory (read-only) using deterministic priority: app < legacy_pos
    orders["source_priority"] = orders["source_system"].map({"app": 1, "legacy_pos": 2})
    dedup = (
        orders.sort_values(["order_id", "source_priority", "created_at_ist", "city"])
        .drop_duplicates(subset=["order_id"], keep="first")
        .copy()
    )
    print(f"Simulated deduplicated unique order_ids: {len(dedup):,} (removed {len(orders) - len(dedup):,} extra rows)")
    print("Status counts after deduplication (including test):")
    print(dedup["status"].value_counts().to_string())
    print("Status counts after deduplication AND separating test orders:")
    print(dedup.loc[~dedup["is_test"], "status"].value_counts().to_string())

    deliv = dedup[dedup["status"] == "DELIVERED"].set_index("order_id")
    ref = dedup[dedup["status"] == "REFUNDED"].copy()
    ref["parent_order_id"] = ref["order_id"].str.removesuffix("-R")
    merged_ref = ref.merge(
        deliv[["customer_id", "store_id", "rider_id", "city_std", "created_at_ist", "gmv", "discount", "delivery_fee", "is_test"]],
        left_on="parent_order_id",
        right_index=True,
        how="left",
        suffixes=("_refund", "_parent"),
    )
    print(f"\nUnique REFUNDED rows: {len(merged_ref):,}")
    print("Matched to parent DELIVERED order:", int(merged_ref["gmv_parent"].notna().sum()))
    print("Unmatched REFUNDED rows:", int(merged_ref["gmv_parent"].isna().sum()))
    print("Customer ID mismatches between refund and parent:", int((merged_ref["customer_id_refund"] != merged_ref["customer_id_parent"]).sum()))
    print("Store ID mismatches between refund and parent:", int((merged_ref["store_id_refund"] != merged_ref["store_id_parent"]).sum()))
    print("City mismatches between refund and parent:", int((merged_ref["city_std_refund"] != merged_ref["city_std_parent"]).sum()))
    print("Any refund where abs(refund.gmv) > parent.gmv:", int((merged_ref["gmv_refund"].abs() > merged_ref["gmv_parent"] + 1e-6).sum()))
    full_ref = (merged_ref["gmv_refund"].abs() - merged_ref["gmv_parent"]).abs() < 0.02
    print(f"Full refunds (abs(refund) ~= parent GMV): {int(full_ref.sum()):,} | Partial refunds: {int((~full_ref).sum()):,}")
    time_diff_hrs = (merged_ref["created_at_ist_refund"] - merged_ref["created_at_ist_parent"]).dt.total_seconds() / 3600.0
    print(f"Refund timestamp minus Parent order timestamp (hours): min={time_diff_hrs.min():.2f}, median={time_diff_hrs.median():.2f}, max={time_diff_hrs.max():.2f}")
    print("Refunds occurring BEFORE parent order:", int((time_diff_hrs < 0).sum()))
    # Check pre-launch vs post-launch alignment between parent and refund
    launch_dt = pd.Timestamp("2026-09-28 00:00:00")
    parent_post = merged_ref["created_at_ist_parent"] >= launch_dt
    refund_post = merged_ref["created_at_ist_refund"] >= launch_dt
    print("Parent vs Refund launch-period alignment:")
    print(pd.crosstab(parent_post.rename("parent_since_launch"), refund_post.rename("refund_since_launch"), margins=True).to_string())
    parent_night = merged_ref["created_at_ist_parent"].dt.hour.isin([0, 1, 2, 3])
    refund_night = merged_ref["created_at_ist_refund"].dt.hour.isin([0, 1, 2, 3])
    print("Parent vs Refund night-window alignment:")
    print(pd.crosstab(parent_night.rename("parent_is_night"), refund_night.rename("refund_is_night"), margins=True).to_string())

    print("\nSample 5 REFUNDED rows paired with their parent DELIVERED rows:")
    print(
        merged_ref[
            ["order_id", "parent_order_id", "created_at_ist_parent", "created_at_ist_refund", "gmv_parent", "gmv_refund", "discount_parent", "delivery_fee_parent"]
        ].head(5).to_string(index=False)
    )


if __name__ == "__main__":
    main()
