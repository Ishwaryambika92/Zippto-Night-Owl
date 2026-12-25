"""
Zippto Night Owl - Phase 3 Reproducible Data Cleaning Pipeline
==============================================================
Reads raw data from `data/raw/` (never modifying any raw files),
executes deterministic cleaning, reconciliation, and validation,
and writes cleaned datasets to `data/cleaned/` and audit artifacts to `data/audit/`.
"""

from pathlib import Path
import sys

# Ensure project root is on sys.path so `src.cleaning` imports work from any working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaning.audit_utils import (
    attach_raw_lineage,
    load_raw_datasets,
    snapshot_raw_fingerprints,
)
from src.cleaning.deduplicate import (
    quarantine_test_orders,
    verify_and_deduplicate_orders,
)
from src.cleaning.reconcile import reconcile_refunds_and_split_statuses
from src.cleaning.standardize import (
    normalize_timestamps_to_ist,
    standardize_cities,
)
from src.cleaning.validate import run_validations_and_build_reports


def main() -> None:
    raw_dir = PROJECT_ROOT / "data" / "raw"
    cleaned_dir = PROJECT_ROOT / "data" / "cleaned"
    audit_dir = PROJECT_ROOT / "data" / "audit"
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    audit_dir.mkdir(parents=True, exist_ok=True)

    # 1. Capture raw file hashes BEFORE reading so we can prove zero raw modification at the end
    print("1. Snapshotting raw file fingerprints (SHA-256)...")
    raw_fingerprints_before = snapshot_raw_fingerprints(raw_dir)

    print("2. Loading raw datasets (read-only)...")
    raw_datasets = load_raw_datasets(raw_dir)
    orders_raw = raw_datasets["orders"]

    # 2. Preserve raw lineage columns before any edits
    print("3. Preserving original row indexes, raw city/timestamp strings, and UTC flags...")
    orders_lineage = attach_raw_lineage(orders_raw)

    # 3-5. Standardize cities and convert UTC timestamps to IST (preserving app IST)
    print("4. Standardizing city names (13 raw strings -> 4 canonical cities)...")
    orders_std_city = standardize_cities(orders_lineage)

    print("5. Converting legacy_pos UTC timestamps to IST & preserving app IST timestamps...")
    orders_standardized = normalize_timestamps_to_ist(orders_std_city)

    # 6-8. Verify duplicate pairs and deterministically remove 1 duplicate per duplicate order_id
    print("6. Verifying duplicate pairs and performing deterministic deduplication...")
    orders_dedup, removed_dups, dup_stats = verify_and_deduplicate_orders(orders_standardized)

    # 9. Quarantine test orders separately
    print("7. Quarantining test orders (is_test == True)...")
    prod_orders, test_quarantine = quarantine_test_orders(orders_standardized, orders_dedup)

    # 10-14. Link -R refunds to parent delivered orders, preserve both timestamps, build net GMV
    print("8. Reconciling -R refunds to parent delivered orders & splitting status tables...")
    cleaned_tables = reconcile_refunds_and_split_statuses(prod_orders)

    # 15. Validate all invariants, financial conservation, dimension tables, and raw immutability
    print("9. Running validation assertions & building Before/After audit reports...")
    audit_df, before_after_df = run_validations_and_build_reports(
        raw_dir=raw_dir,
        raw_fingerprints_before=raw_fingerprints_before,
        raw_datasets=raw_datasets,
        orders_raw_with_lineage=orders_lineage,
        dup_stats=dup_stats,
        removed_dups=removed_dups,
        test_quarantine=test_quarantine,
        cleaned_tables=cleaned_tables,
    )

    # Write outputs only after every validation assertion passes
    print("10. Writing cleaned CSVs to data/cleaned/ and audit CSVs to data/audit/...")
    cleaned_tables["orders_cleaned_all"].to_csv(cleaned_dir / "orders_cleaned_all.csv", index=False)
    cleaned_tables["orders_delivered"].to_csv(cleaned_dir / "orders_delivered.csv", index=False)
    cleaned_tables["orders_refunded"].to_csv(cleaned_dir / "orders_refunded.csv", index=False)
    cleaned_tables["orders_cancelled"].to_csv(cleaned_dir / "orders_cancelled.csv", index=False)

    removed_dups.sort_values(["order_id", "source_row_index"]).to_csv(
        audit_dir / "duplicate_rows_removed.csv", index=False
    )
    test_quarantine.sort_values(["order_id", "source_row_index"]).to_csv(
        audit_dir / "test_orders_quarantine.csv", index=False
    )
    audit_df.to_csv(audit_dir / "cleaning_audit.csv", index=False)
    before_after_df.to_csv(audit_dir / "before_after_report.csv", index=False)

    print("\n=== ALL VALIDATIONS PASSED ===")
    print(audit_df[["check_id", "description", "expected", "actual", "status"]].to_string(index=False))
    print("\n=== BEFORE vs AFTER SUMMARY ===")
    print(before_after_df[["metric", "before_raw", "after_cleaned", "delta"]].to_string(index=False))


if __name__ == "__main__":
    main()
