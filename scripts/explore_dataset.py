"""
Zippto Night Owl - Raw Dataset Exploration Script (Read-Only)
=============================================================
This script inspects all files in `data/raw/` using Python and Pandas.
It does NOT modify, clean, or delete any data.
"""

import json
from pathlib import Path
import pandas as pd

# Configure Pandas so all columns and wide tables print cleanly without hiding data
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 1000)
pd.set_option("display.max_colwidth", 120)

# Locate the project root and raw data folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def classify_timestamp_format(series: pd.Series) -> pd.Series:
    """Classify raw timestamp strings into structural patterns without changing them."""
    s = series.astype(str)
    patterns = pd.Series("OTHER", index=series.index)
    patterns[s.str.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")] = "ISO_UTC_Z (YYYY-MM-DDTHH:MM:SSZ)"
    patterns[s.str.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")] = "SPACE_NAIVE (YYYY-MM-DD HH:MM:SS)"
    patterns[s.str.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}")] = "ISO_OFFSET"
    patterns[s.str.fullmatch(r"\d{4}-\d{2}-\d{2}")] = "DATE_ONLY (YYYY-MM-DD)"
    return patterns


def main() -> None:
    print("=" * 80)
    print("1 & 2. ALL FILES IN data/raw AND THEIR FORMATS")
    print("=" * 80)
    files = sorted(RAW_DIR.iterdir(), key=lambda p: p.name.lower())
    file_rows = []
    for path in files:
        ext = path.suffix.lower()
        fmt_map = {
            ".csv": "CSV (Comma-Separated Values)",
            ".json": "JSON (JavaScript Object Notation)",
            ".md": "Markdown Documentation",
        }
        file_rows.append(
            {
                "file_name": path.name,
                "extension": ext,
                "format": fmt_map.get(ext, f"Other ({ext})"),
                "size_bytes": path.stat().st_size,
                "size_mb": round(path.stat().st_size / (1024 * 1024), 4),
            }
        )
    print(pd.DataFrame(file_rows).to_string(index=False))

    # Load all CSV files into a dictionary of DataFrames (read-only)
    csv_files = [p for p in files if p.suffix.lower() == ".csv"]
    dfs: dict[str, pd.DataFrame] = {}

    for path in csv_files:
        print("\n" + "=" * 80)
        print(f"3-7. INSPECTING CSV: {path.name}")
        print("=" * 80)
        df = pd.read_csv(path)
        dfs[path.name] = df

        print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
        print(f"Column names ({len(df.columns)}): {list(df.columns)}")

        schema_df = pd.DataFrame(
            {
                "column": df.columns,
                "pandas_dtype": [str(dt) for dt in df.dtypes],
                "missing_count": df.isna().sum().values,
                "missing_pct": (df.isna().mean() * 100).round(4).values,
                "non_null_count": df.notna().sum().values,
                "nunique_non_null": [df[col].nunique(dropna=True) for col in df.columns],
            }
        )
        print("\nColumn Types, Missing Counts, and Cardinality:")
        print(schema_df.to_string(index=False))

        print(f"\nFirst 5 rows of {path.name}:")
        print(df.head(5).to_string(index=True))

    # Print full contents of the small lookup tables for complete accuracy
    print("\n" + "=" * 80)
    print("FULL SMALL REFERENCE TABLES: cost_rider_by_hour.csv & stores.csv")
    print("=" * 80)
    print("\ncost_rider_by_hour.csv (all 24 rows):")
    print(dfs["cost_rider_by_hour.csv"].to_string(index=False))
    print("\nstores.csv (all 28 rows):")
    print(dfs["stores.csv"].to_string(index=False))

    # Task 8: Duplicate order IDs in orders.csv
    orders = dfs["orders.csv"]
    print("\n" + "=" * 80)
    print("8. DUPLICATE ORDER IDs IN orders.csv")
    print("=" * 80)
    total_order_rows = len(orders)
    unique_order_ids = orders["order_id"].nunique()
    exact_full_row_dups = int(orders.duplicated().sum())
    dup_id_mask = orders["order_id"].duplicated(keep=False)
    dup_id_rows = orders.loc[dup_id_mask]
    unique_dup_order_ids = dup_id_rows["order_id"].nunique()

    print(f"Total rows in orders.csv: {total_order_rows:,}")
    print(f"Unique order_id values: {unique_order_ids:,}")
    print(f"Extra rows beyond unique order_ids (total - nunique): {total_order_rows - unique_order_ids:,}")
    print(f"Exact full-row duplicates (all 15 columns identical, extra copies): {exact_full_row_dups:,}")
    print(f"Total rows involved in any repeated order_id (keep=False): {len(dup_id_rows):,}")
    print(f"Unique order_ids appearing more than once: {unique_dup_order_ids:,}")

    # Break down repeated order_ids by how many times they appear and by status combination
    id_counts = dup_id_rows.groupby("order_id").size().value_counts().sort_index()
    print("\nDistribution of occurrences among repeated order_ids:")
    for occ, cnt in id_counts.items():
        print(f"  Appears {occ} times: {cnt:,} unique order_ids ({occ * cnt:,} rows)")

    status_combos = (
        dup_id_rows.sort_values(["order_id", "status"])
        .groupby("order_id")["status"]
        .apply(lambda s: " + ".join(s.tolist()))
        .value_counts()
    )
    print("\nStatus combinations for repeated order_ids:")
    for combo, cnt in status_combos.items():
        print(f"  {combo}: {cnt:,} unique order_ids")

    same_id_status_extra = int(orders.duplicated(subset=["order_id", "status"]).sum())
    print(f"\nDuplicate (order_id, status) extra rows: {same_id_status_extra:,}")
    if same_id_status_extra != exact_full_row_dups:
        diff_mask = orders.duplicated(subset=["order_id", "status"], keep=False) & ~orders.duplicated(keep=False)
        print(f"Rows with same (order_id, status) but differing in other columns: {int(diff_mask.sum()):,}")
        if diff_mask.any():
            sample_ids = orders.loc[diff_mask, "order_id"].head(2).tolist()
            print("Sample rows with same (order_id, status) but differing columns:")
            print(orders[orders["order_id"].isin(sample_ids)].sort_values("order_id").to_string(index=True))

    # Show sample exact duplicate and sample refund-linked order_id
    if exact_full_row_dups > 0:
        sample_exact_id = orders.loc[orders.duplicated(), "order_id"].iloc[0]
        print(f"\nSample exact duplicate order_id ({sample_exact_id}):")
        print(orders[orders["order_id"] == sample_exact_id].to_string(index=True))

    refund_ids = orders.loc[orders["status"] == "REFUNDED", "order_id"].head(1).tolist()
    if refund_ids:
        print(f"\nSample REFUNDED-linked order_id ({refund_ids[0]}):")
        print(orders[orders["order_id"] == refund_ids[0]].to_string(index=True))

    # Check -R suffix on REFUNDED order_ids and how they link back to DELIVERED order_ids
    ref_rows = orders[orders["status"] == "REFUNDED"]
    has_r_suffix = orders["order_id"].str.endswith("-R")
    print("\n`order_id` ending with '-R' by status:")
    print(pd.crosstab(orders["status"], has_r_suffix.rename("ends_with_-R"), margins=True).to_string())
    stripped_ref_ids = ref_rows["order_id"].str.removesuffix("-R")
    delivered_ids = set(orders.loc[orders["status"] == "DELIVERED", "order_id"])
    print(
        f"REFUNDED rows matching a DELIVERED order_id after removing '-R': "
        f"{int(stripped_ref_ids.isin(delivered_ids).sum()):,} / {len(ref_rows):,}"
    )

    # Check which columns differ across duplicate order_id pairs
    dup_grouped = dup_id_rows.groupby("order_id")
    diff_cols = {
        col: int((dup_grouped[col].nunique(dropna=False) > 1).sum())
        for col in orders.columns
        if col != "order_id" and (dup_grouped[col].nunique(dropna=False) > 1).any()
    }
    print(f"Columns that differ within the {unique_dup_order_ids:,} repeated order_id pairs: {diff_cols}")

    # Task 9: Unique city names across ALL CSVs that have a city column
    print("\n" + "=" * 80)
    print("9. UNIQUE CITY NAMES ACROSS ALL TABLES")
    print("=" * 80)
    for fname, df in dfs.items():
        if "city" in df.columns:
            print(f"\n[{fname}] unique raw city values ({df['city'].nunique(dropna=False)}):")
            vc = df["city"].value_counts(dropna=False)
            for val, cnt in vc.items():
                print(f"  {repr(val):20s} -> {cnt:,} rows")

    # Task 10: Timestamp formats in orders.csv (and date columns in other CSVs)
    print("\n" + "=" * 80)
    print("10. TIMESTAMP FORMATS IN orders.csv (AND DATE COLUMNS ELSEWHERE)")
    print("=" * 80)
    ts_patterns = classify_timestamp_format(orders["created_at"])
    print("orders.csv `created_at` format pattern counts:")
    print(ts_patterns.value_counts(dropna=False).to_string())

    print("\norders.csv `source_system` counts:")
    print(orders["source_system"].value_counts(dropna=False).to_string())

    print("\nCross-tab of `source_system` vs `created_at` format pattern:")
    print(pd.crosstab(orders["source_system"], ts_patterns, margins=True).to_string())

    for pat in ts_patterns.unique():
        samples = orders.loc[ts_patterns == pat, "created_at"].head(3).tolist()
        parsed = pd.to_datetime(orders.loc[ts_patterns == pat, "created_at"], errors="coerce")
        print(
            f"\nPattern `{pat}` -> samples: {samples} | "
            f"unparseable: {int(parsed.isna().sum()):,} | "
            f"min: {parsed.min()} | max: {parsed.max()}"
        )

    # Check date columns in customers.csv and experiment_assignment.csv
    cust_pat = classify_timestamp_format(dfs["customers.csv"]["signup_date"])
    print("\ncustomers.csv `signup_date` format counts:")
    print(cust_pat.value_counts().to_string())
    print(
        f"  min: {dfs['customers.csv']['signup_date'].min()} | "
        f"max: {dfs['customers.csv']['signup_date'].max()}"
    )

    exp_pat = classify_timestamp_format(dfs["experiment_assignment.csv"]["assigned_at"])
    print("\nexperiment_assignment.csv `assigned_at` format counts:")
    print(exp_pat.value_counts().to_string())
    print(
        f"  unique values: {dfs['experiment_assignment.csv']['assigned_at'].value_counts().to_dict()}"
    )

    # Task 11: Positive and negative GMV records
    print("\n" + "=" * 80)
    print("11. POSITIVE, ZERO, AND NEGATIVE GMV RECORDS IN orders.csv")
    print("=" * 80)
    gmv_sign = pd.Series("ZERO (== 0)", index=orders.index)
    gmv_sign[orders["gmv"] > 0] = "POSITIVE (> 0)"
    gmv_sign[orders["gmv"] < 0] = "NEGATIVE (< 0)"
    gmv_sign[orders["gmv"].isna()] = "MISSING (NaN)"

    print("GMV sign counts:")
    print(gmv_sign.value_counts().to_string())

    print("\nCross-tab of `status` vs GMV sign:")
    print(pd.crosstab(orders["status"], gmv_sign, margins=True).to_string())

    for label in ["POSITIVE (> 0)", "ZERO (== 0)", "NEGATIVE (< 0)"]:
        sub = orders.loc[gmv_sign == label, "gmv"]
        if len(sub) > 0:
            print(
                f"  {label}: count={len(sub):,}, min={sub.min():.2f}, "
                f"median={sub.median():.2f}, mean={sub.mean():.2f}, "
                f"max={sub.max():.2f}, sum={sub.sum():,.2f}"
            )

    # Also check discount and delivery_fee ranges for complete data dictionary
    for col in ["discount", "delivery_fee", "promised_minutes", "delivered_minutes"]:
        s = orders[col]
        print(
            f"\nColumn `{col}`: non_null={s.notna().sum():,}, missing={s.isna().sum():,}, "
            f"min={s.min()}, median={s.median()}, mean={s.mean():.2f}, max={s.max()}, "
            f"<0={(s < 0).sum():,}, ==0={(s == 0).sum():,}, >0={(s > 0).sum():,}"
        )

    # Task 12: Count cancelled, delivered, and other order statuses
    print("\n" + "=" * 80)
    print("12. ORDER STATUS COUNTS IN orders.csv")
    print("=" * 80)
    status_vc = orders["status"].value_counts(dropna=False)
    status_df = pd.DataFrame(
        {
            "status": status_vc.index,
            "count": status_vc.values,
            "pct_of_rows": (status_vc.values / len(orders) * 100).round(4),
        }
    )
    print(status_df.to_string(index=False))

    print("\nCross-tab of `status` vs `delivered_minutes` missingness:")
    print(pd.crosstab(orders["status"], orders["delivered_minutes"].isna().rename("delivered_minutes_is_na"), margins=True).to_string())

    print("\nCross-tab of `status` vs `is_test`:")
    print(pd.crosstab(orders["status"], orders["is_test"], margins=True).to_string())

    print("\n`promo_code` unique values (including missing):")
    print(orders["promo_code"].value_counts(dropna=False).to_string())

    print("\n`delivery_fee` value counts:")
    print(orders["delivery_fee"].value_counts(dropna=False).sort_index().to_string())

    print("\n`promised_minutes` value counts:")
    print(orders["promised_minutes"].value_counts(dropna=False).sort_index().to_string())

    print("\nCross-tab of (discount == 0) vs (promo_code is NaN):")
    print(pd.crosstab((orders["discount"] == 0).rename("discount_is_zero"), orders["promo_code"].isna().rename("promo_code_is_na"), margins=True).to_string())

    print("\nTest order (`is_test`) summary:")
    print("`order_id` starting letter vs `is_test`:")
    print(pd.crosstab(orders["order_id"].str[0].rename("order_id_prefix"), orders["is_test"], margins=True).to_string())
    print("`is_test == True` unique customer_ids:", orders.loc[orders["is_test"], "customer_id"].value_counts().to_dict())
    print("`is_test == True` GMV min/max:", orders.loc[orders["is_test"], "gmv"].min(), orders.loc[orders["is_test"], "gmv"].max())

    # Task 13: Experiment assignment groups
    print("\n" + "=" * 80)
    print("13. EXPERIMENT ASSIGNMENT GROUPS IN experiment_assignment.csv")
    print("=" * 80)
    exp = dfs["experiment_assignment.csv"]
    cust = dfs["customers.csv"]
    exp_vc = exp["experiment_group"].value_counts(dropna=False)
    exp_df = pd.DataFrame(
        {
            "experiment_group": exp_vc.index,
            "count": exp_vc.values,
            "pct": (exp_vc.values / len(exp) * 100).round(4),
        }
    )
    print(exp_df.to_string(index=False))
    print(f"Unique customer_id in experiment_assignment.csv: {exp['customer_id'].nunique():,} / {len(exp):,}")
    print(f"Unique customer_id in customers.csv: {cust['customer_id'].nunique():,} / {len(cust):,}")
    print(f"Customers in experiment_assignment but not customers.csv: {len(set(exp['customer_id']) - set(cust['customer_id'])):,}")
    print(f"Customers in customers.csv but not experiment_assignment: {len(set(cust['customer_id']) - set(exp['customer_id'])):,}")
    print(f"Unique customer_id in orders.csv: {orders['customer_id'].nunique():,}")
    print(f"Orders customer_ids not in customers.csv: {len(set(orders['customer_id']) - set(cust['customer_id'])):,}")
    print(f"Orders store_ids not in stores.csv: {len(set(orders['store_id']) - set(dfs['stores.csv']['store_id'])):,}")
    print(f"Orders rider_ids not in riders.csv: {len(set(orders['rider_id']) - set(dfs['riders.csv']['rider_id'])):,}")

    # Task 14: Read cost_sheet.json
    print("\n" + "=" * 80)
    print("14. cost_sheet.json CONTENTS")
    print("=" * 80)
    with open(RAW_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    print(json.dumps(cost_sheet, indent=2))

    # Primary key checks on remaining tables
    print("\n" + "=" * 80)
    print("ADDITIONAL KEY & COVERAGE CHECKS")
    print("=" * 80)
    print(f"riders.csv unique rider_id: {dfs['riders.csv']['rider_id'].nunique():,} / {len(dfs['riders.csv']):,}")
    print(f"stores.csv unique store_id: {dfs['stores.csv']['store_id'].nunique():,} / {len(dfs['stores.csv']):,}")
    print("stores.csv night_enabled counts:")
    print(dfs["stores.csv"]["night_enabled"].value_counts(dropna=False).to_string())
    print("stores.csv city x night_enabled:")
    print(pd.crosstab(dfs["stores.csv"]["city"], dfs["stores.csv"]["night_enabled"], margins=True).to_string())


if __name__ == "__main__":
    main()
