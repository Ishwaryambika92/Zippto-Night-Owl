"""
Zippto Night Owl — Phase 4: Reproducible MySQL 8.0 Loader
=========================================================
Connects directly to the pre-created `zippto_night_owl` database using the
dedicated `.env` user (e.g., `zippto_user`) — never running `01_create_database.sql`
during normal loading — initializes tables via `sql/schema.sql` (`IF NOT EXISTS`),
enforces duplicate-load protection, and loads all 10 tables in strict dependency
order using 10,000-row chunks, parameterized INSERTs, and explicit transactions.
"""

from decimal import Decimal
import json
from pathlib import Path
import sys
import pandas as pd
import pymysql

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.validate_mysql import validate_database
from src.db.connection import (
    DBConfig,
    execute_sql_file,
    get_connection,
    load_db_config,
    verify_active_database,
)

CHUNK_SIZE = 10_000

LOAD_ORDER_TABLES = [
    "customers",
    "stores",
    "riders",
    "experiment_assignment",
    "rider_hourly_cost",
    "business_costs",
    "orders",
    "delivered_orders",
    "refunds",
    "cancelled_orders",
]


def _to_str(series: pd.Series) -> list[str | None]:
    return [None if pd.isna(v) else str(v) for v in series]


def _to_int(series: pd.Series) -> list[int | None]:
    return [None if pd.isna(v) else int(v) for v in series]


def _to_bool_int(series: pd.Series) -> list[int | None]:
    out: list[int | None] = []
    for v in series:
        if pd.isna(v):
            out.append(None)
        elif isinstance(v, bool):
            out.append(1 if v else 0)
        elif isinstance(v, (int, float)):
            out.append(1 if int(v) != 0 else 0)
        else:
            sv = str(v).strip().lower()
            if sv in {"true", "1"}:
                out.append(1)
            elif sv in {"false", "0"}:
                out.append(0)
            else:
                raise ValueError(f"Unexpected boolean string: {v!r}")
    return out


def _to_decimal(series: pd.Series, decimals: int = 2) -> list[Decimal | None]:
    fmt = f"{{:.{decimals}f}}"
    return [None if pd.isna(v) else Decimal(fmt.format(float(v))) for v in series]


# Column type specification for every table (matches sql/schema.sql exact order)
TABLE_COLUMN_SPECS: dict[str, list[tuple[str, str]]] = {
    "customers": [
        ("customer_id", "str"),
        ("city", "str"),
        ("signup_date", "str"),
    ],
    "stores": [
        ("store_id", "str"),
        ("city", "str"),
        ("night_enabled", "bool"),
    ],
    "riders": [
        ("rider_id", "str"),
        ("city", "str"),
    ],
    "experiment_assignment": [
        ("customer_id", "str"),
        ("experiment_group", "str"),
        ("assigned_at", "str"),
    ],
    "rider_hourly_cost": [
        ("hour", "int"),
        ("rider_cost_per_order", "dec2"),
    ],
    "orders": [
        ("order_id", "str"),
        ("customer_id", "str"),
        ("store_id", "str"),
        ("rider_id", "str"),
        ("city", "str"),
        ("source_system", "str"),
        ("status", "str"),
        ("gmv", "dec2"),
        ("discount", "dec2"),
        ("delivery_fee", "dec2"),
        ("promo_code", "str"),
        ("promised_minutes", "int"),
        ("delivered_minutes", "int"),
        ("is_test", "bool"),
        ("source_row_index", "int"),
        ("city_raw", "str"),
        ("created_at_raw", "str"),
        ("is_utc_raw", "bool"),
        ("created_at_ist", "str"),
        ("order_date_ist", "str"),
        ("order_hour_ist", "int"),
        ("is_night", "bool"),
        ("is_since_launch", "bool"),
        ("duplicate_sources_seen", "str"),
        ("had_duplicate_in_raw", "bool"),
        ("has_promo", "bool"),
        ("parent_order_id", "str"),
        ("parent_created_at_ist", "str"),
        ("parent_is_night", "bool"),
        ("parent_is_since_launch", "bool"),
    ],
    "delivered_orders": [
        ("order_id", "str"),
        ("customer_id", "str"),
        ("store_id", "str"),
        ("rider_id", "str"),
        ("city", "str"),
        ("source_system", "str"),
        ("status", "str"),
        ("gmv", "dec2"),
        ("discount", "dec2"),
        ("delivery_fee", "dec2"),
        ("promo_code", "str"),
        ("promised_minutes", "int"),
        ("delivered_minutes", "int"),
        ("is_test", "bool"),
        ("source_row_index", "int"),
        ("city_raw", "str"),
        ("created_at_raw", "str"),
        ("is_utc_raw", "bool"),
        ("created_at_ist", "str"),
        ("order_date_ist", "str"),
        ("order_hour_ist", "int"),
        ("is_night", "bool"),
        ("is_since_launch", "bool"),
        ("duplicate_sources_seen", "str"),
        ("had_duplicate_in_raw", "bool"),
        ("has_promo", "bool"),
        ("is_on_time", "bool"),
        ("refund_order_id", "str"),
        ("refund_created_at_ist", "str"),
        ("refund_gmv", "dec2"),
        ("refund_abs_gmv", "dec2"),
        ("is_refunded", "bool"),
        ("is_full_refund", "bool"),
        ("net_gmv", "dec2"),
    ],
    "refunds": [
        ("order_id", "str"),
        ("customer_id", "str"),
        ("store_id", "str"),
        ("rider_id", "str"),
        ("city", "str"),
        ("source_system", "str"),
        ("status", "str"),
        ("gmv", "dec2"),
        ("discount", "dec2"),
        ("delivery_fee", "dec2"),
        ("promo_code", "str"),
        ("promised_minutes", "int"),
        ("delivered_minutes", "int"),
        ("is_test", "bool"),
        ("source_row_index", "int"),
        ("city_raw", "str"),
        ("created_at_raw", "str"),
        ("is_utc_raw", "bool"),
        ("created_at_ist", "str"),
        ("order_date_ist", "str"),
        ("order_hour_ist", "int"),
        ("is_night", "bool"),
        ("is_since_launch", "bool"),
        ("duplicate_sources_seen", "str"),
        ("had_duplicate_in_raw", "bool"),
        ("has_promo", "bool"),
        ("parent_order_id", "str"),
        ("parent_created_at_ist", "str"),
        ("parent_order_date_ist", "str"),
        ("parent_order_hour_ist", "int"),
        ("parent_is_night", "bool"),
        ("parent_is_since_launch", "bool"),
        ("parent_gmv", "dec2"),
        ("parent_discount", "dec2"),
        ("parent_delivery_fee", "dec2"),
        ("refund_abs_gmv", "dec2"),
        ("refund_lag_hours", "dec2"),
    ],
    "cancelled_orders": [
        ("order_id", "str"),
        ("customer_id", "str"),
        ("store_id", "str"),
        ("rider_id", "str"),
        ("city", "str"),
        ("source_system", "str"),
        ("status", "str"),
        ("gmv", "dec2"),
        ("discount", "dec2"),
        ("delivery_fee", "dec2"),
        ("promo_code", "str"),
        ("promised_minutes", "int"),
        ("delivered_minutes", "int"),
        ("is_test", "bool"),
        ("source_row_index", "int"),
        ("city_raw", "str"),
        ("created_at_raw", "str"),
        ("is_utc_raw", "bool"),
        ("created_at_ist", "str"),
        ("order_date_ist", "str"),
        ("order_hour_ist", "int"),
        ("is_night", "bool"),
        ("is_since_launch", "bool"),
        ("duplicate_sources_seen", "str"),
        ("had_duplicate_in_raw", "bool"),
        ("has_promo", "bool"),
    ],
}


def convert_chunk_to_rows(
    chunk: pd.DataFrame, col_specs: list[tuple[str, str]]
) -> list[tuple[object, ...]]:
    """Convert a Pandas DataFrame chunk into pure Python tuples ready for PyMySQL."""
    expected_cols = [name for name, _ in col_specs]
    if list(chunk.columns) != expected_cols:
        raise ValueError(
            f"CSV columns do not match expected schema.\nExpected: {expected_cols}\nFound: {list(chunk.columns)}"
        )

    converted_cols: list[list[object]] = []
    for col_name, kind in col_specs:
        series = chunk[col_name]
        if kind == "str":
            converted_cols.append(_to_str(series))
        elif kind == "int":
            converted_cols.append(_to_int(series))
        elif kind == "bool":
            converted_cols.append(_to_bool_int(series))
        elif kind == "dec2":
            converted_cols.append(_to_decimal(series, decimals=2))
        else:
            raise ValueError(f"Unknown converter kind: {kind}")

    return list(zip(*converted_cols))


def check_duplicate_load_protection(conn: pymysql.connections.Connection) -> None:
    """Abort safely if ANY target table already contains data (never append or truncate)."""
    non_empty: dict[str, int] = {}
    with conn.cursor() as cursor:
        for table in LOAD_ORDER_TABLES:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            cnt = int(cursor.fetchone()[0])
            if cnt > 0:
                non_empty[table] = cnt

    if non_empty:
        raise RuntimeError(
            "Duplicate-load protection triggered! One or more tables in `zippto_night_owl` "
            f"already contain rows: {non_empty}. Aborting safely without modifying or truncating data."
        )


def load_csv_table_in_chunks(
    conn: pymysql.connections.Connection,
    table_name: str,
    csv_path: Path,
    chunk_size: int = CHUNK_SIZE,
) -> int:
    """Stream a CSV file in chunks and insert into MySQL inside one explicit transaction."""
    col_specs = TABLE_COLUMN_SPECS[table_name]
    col_names = [name for name, _ in col_specs]
    cols_sql = ", ".join(f"`{c}`" for c in col_names)
    placeholders = ", ".join(["%s"] * len(col_names))
    insert_sql = f"INSERT INTO `{table_name}` ({cols_sql}) VALUES ({placeholders})"

    # Read string-like columns explicitly as pandas string dtype so IDs never get mangled
    dtype_hints = {name: "string" for name, kind in col_specs if kind == "str"}
    total_inserted = 0

    try:
        with conn.cursor() as cursor:
            reader = pd.read_csv(
                csv_path,
                chunksize=chunk_size,
                dtype=dtype_hints,
                low_memory=False,
            )
            for chunk in reader:
                rows = convert_chunk_to_rows(chunk, col_specs)
                cursor.executemany(insert_sql, rows)
                total_inserted += len(rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return total_inserted


def load_business_costs(conn: pymysql.connections.Connection, json_path: Path) -> int:
    """Load the single cost-parameter row from data/raw/cost_sheet.json."""
    with json_path.open("r", encoding="utf-8") as f:
        cost_sheet = json.load(f)

    insert_sql = """
        INSERT INTO `business_costs` (
            `id`,
            `gross_margin_on_goods`,
            `packaging_cost_per_order`,
            `night_store_cost_per_store_per_night_inr`,
            `notes`
        ) VALUES (%s, %s, %s, %s, %s)
    """
    params = (
        1,
        Decimal(f"{float(cost_sheet['gross_margin_on_goods']):.4f}"),
        Decimal(f"{float(cost_sheet['packaging_cost_per_order']):.2f}"),
        Decimal(f"{float(cost_sheet['night_store_cost_per_store_per_night_inr']):.2f}"),
        str(cost_sheet["notes"]),
    )

    try:
        with conn.cursor() as cursor:
            cursor.execute(insert_sql, params)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return 1


def main() -> None:
    config: DBConfig = load_db_config(PROJECT_ROOT)
    print(f"Step 1/5: Loaded configuration ({config.safe_summary()})")

    # Step 2: Connect directly to pre-created `zippto_night_owl` (do not run 01_create_database.sql)
    print(f"Step 2/5: Connecting directly to existing database `{config.database}` as `{config.user}`...")
    try:
        conn = get_connection(config, select_database=True)
    except pymysql.err.OperationalError as exc:
        print(
            "\nERROR: Could not connect directly to database `zippto_night_owl`.\n"
            f"Details: {exc}\n"
            "Fix: Verify `zippto_night_owl` exists, `zippto_user` has privileges on `zippto_night_owl.*`, "
            "and `.env` has valid `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME=zippto_night_owl`.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    try:
        active_db = verify_active_database(conn)
        print(f"  Verified active database safety guard: `{active_db}`")

        # Step 3: Execute sql/schema.sql (CREATE TABLE IF NOT EXISTS)
        print("Step 3/5: Ensuring tables exist via sql/schema.sql (CREATE TABLE IF NOT EXISTS)...")
        stmt_schema = execute_sql_file(conn, PROJECT_ROOT / "sql" / "schema.sql")
        print(f"  Executed {stmt_schema} statement(s) from sql/schema.sql.")

        # Step 4: Duplicate-load protection check across all 10 tables
        print("Step 4/5: Checking duplicate-load protection (verifying all target tables are empty)...")
        check_duplicate_load_protection(conn)
        print("  All 10 target tables are empty — safe to proceed.")

        # Step 5: Import tables in exact dependency order + post-import validation
        print("Step 5/5: Importing data in dependency order (10,000-row chunks, explicit transactions)...")
        source_map: dict[str, Path] = {
            "customers": PROJECT_ROOT / "data" / "raw" / "customers.csv",
            "stores": PROJECT_ROOT / "data" / "raw" / "stores.csv",
            "riders": PROJECT_ROOT / "data" / "raw" / "riders.csv",
            "experiment_assignment": PROJECT_ROOT / "data" / "raw" / "experiment_assignment.csv",
            "rider_hourly_cost": PROJECT_ROOT / "data" / "raw" / "cost_rider_by_hour.csv",
            "business_costs": PROJECT_ROOT / "data" / "raw" / "cost_sheet.json",
            "orders": PROJECT_ROOT / "data" / "cleaned" / "orders_cleaned_all.csv",
            "delivered_orders": PROJECT_ROOT / "data" / "cleaned" / "orders_delivered.csv",
            "refunds": PROJECT_ROOT / "data" / "cleaned" / "orders_refunded.csv",
            "cancelled_orders": PROJECT_ROOT / "data" / "cleaned" / "orders_cancelled.csv",
        }

        for table_name in LOAD_ORDER_TABLES:
            src_path = source_map[table_name]
            if table_name == "business_costs":
                inserted = load_business_costs(conn, src_path)
            else:
                inserted = load_csv_table_in_chunks(conn, table_name, src_path, CHUNK_SIZE)
            print(f"  Loaded `{table_name}`: {inserted:,} rows from {src_path.name}")

        print("\nRunning post-import SQL validation checks...")
        results_df = validate_database(conn)
        print("\n=== MYSQL POST-IMPORT VALIDATION RESULTS ===")
        print(results_df.to_string(index=False))

    finally:
        conn.close()


if __name__ == "__main__":
    main()
