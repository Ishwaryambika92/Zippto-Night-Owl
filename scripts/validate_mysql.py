"""
Zippto Night Owl — Phase 4: Post-Import MySQL Validation Suite
==============================================================
Validates row counts, primary key uniqueness, foreign key integrity,
NULL preservation, refund-parent linkage, and delivered Net GMV inside
`zippto_night_owl` without touching any other database.
"""

from decimal import Decimal
from pathlib import Path
import sys
import pandas as pd
import pymysql

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db.connection import get_connection, load_db_config

EXPECTED_ROW_COUNTS = {
    "customers": 42000,
    "stores": 28,
    "riders": 240,
    "experiment_assignment": 42000,
    "rider_hourly_cost": 24,
    "business_costs": 1,
    "orders": 335647,
    "delivered_orders": 316981,
    "refunds": 10005,
    "cancelled_orders": 8661,
}

PRIMARY_KEY_COLS = {
    "customers": "customer_id",
    "stores": "store_id",
    "riders": "rider_id",
    "experiment_assignment": "customer_id",
    "rider_hourly_cost": "hour",
    "business_costs": "id",
    "orders": "order_id",
    "delivered_orders": "order_id",
    "refunds": "order_id",
    "cancelled_orders": "order_id",
}


def _fetch_scalar(cursor: pymysql.cursors.Cursor, query: str) -> object:
    cursor.execute(query)
    row = cursor.fetchone()
    return row[0] if row else None


def validate_database(conn: pymysql.connections.Connection) -> pd.DataFrame:
    """Run all MySQL validation queries and raise RuntimeError if any check fails."""
    checks: list[dict[str, str]] = []

    def add_check(check_id: str, category: str, description: str, expected: object, actual: object, passed: bool) -> None:
        checks.append(
            {
                "check_id": check_id,
                "category": category,
                "description": description,
                "expected": str(expected),
                "actual": str(actual),
                "status": "PASS" if passed else "FAIL",
            }
        )

    with conn.cursor() as cur:
        active_db = _fetch_scalar(cur, "SELECT DATABASE()")
        add_check(
            "M00", "Database Scope", "Connected exclusively to zippto_night_owl",
            "zippto_night_owl", active_db, active_db == "zippto_night_owl",
        )

        # 1. Exact Row Count & Primary Key Uniqueness Checks
        for idx, (table, expected_cnt) in enumerate(EXPECTED_ROW_COUNTS.items(), start=1):
            pk_col = PRIMARY_KEY_COLS[table]
            cur.execute(f"SELECT COUNT(*), COUNT(DISTINCT `{pk_col}`) FROM `{table}`")
            total_cnt, distinct_pk_cnt = cur.fetchone()
            total_cnt = int(total_cnt)
            distinct_pk_cnt = int(distinct_pk_cnt)

            add_check(
                f"M{idx:02d}A", "Row Count", f"`{table}` row count",
                expected_cnt, total_cnt, total_cnt == expected_cnt,
            )
            add_check(
                f"M{idx:02d}B", "Primary Key", f"`{table}.{pk_col}` uniqueness",
                expected_cnt, distinct_pk_cnt, distinct_pk_cnt == expected_cnt == total_cnt,
            )

        # 2. Foreign Key Integrity (orphan checks via LEFT JOIN)
        fk_orphan_queries = [
            ("FK_EXP_CUST", "experiment_assignment.customer_id -> customers",
             "SELECT COUNT(*) FROM experiment_assignment e LEFT JOIN customers c ON e.customer_id = c.customer_id WHERE c.customer_id IS NULL"),
            ("FK_ORD_CUST", "orders.customer_id -> customers",
             "SELECT COUNT(*) FROM orders o LEFT JOIN customers c ON o.customer_id = c.customer_id WHERE c.customer_id IS NULL"),
            ("FK_ORD_STORE", "orders.store_id -> stores",
             "SELECT COUNT(*) FROM orders o LEFT JOIN stores s ON o.store_id = s.store_id WHERE s.store_id IS NULL"),
            ("FK_ORD_RIDER", "orders.rider_id -> riders",
             "SELECT COUNT(*) FROM orders o LEFT JOIN riders r ON o.rider_id = r.rider_id WHERE r.rider_id IS NULL"),
            ("FK_ORD_HOUR", "orders.order_hour_ist -> rider_hourly_cost",
             "SELECT COUNT(*) FROM orders o LEFT JOIN rider_hourly_cost h ON o.order_hour_ist = h.hour WHERE h.hour IS NULL"),
            ("FK_DELIV_ORD", "delivered_orders.order_id -> orders",
             "SELECT COUNT(*) FROM delivered_orders d LEFT JOIN orders o ON d.order_id = o.order_id WHERE o.order_id IS NULL"),
            ("FK_DELIV_REF", "delivered_orders.refund_order_id -> orders",
             "SELECT COUNT(*) FROM delivered_orders d LEFT JOIN orders o ON d.refund_order_id = o.order_id WHERE d.refund_order_id IS NOT NULL AND o.order_id IS NULL"),
            ("FK_REF_PARENT", "refunds.parent_order_id -> delivered_orders",
             "SELECT COUNT(*) FROM refunds r LEFT JOIN delivered_orders d ON r.parent_order_id = d.order_id WHERE d.order_id IS NULL"),
            ("FK_CANC_ORD", "cancelled_orders.order_id -> orders",
             "SELECT COUNT(*) FROM cancelled_orders c LEFT JOIN orders o ON c.order_id = o.order_id WHERE o.order_id IS NULL"),
        ]
        for fk_id, desc, sql_q in fk_orphan_queries:
            orphans = int(_fetch_scalar(cur, sql_q))
            add_check(fk_id, "Foreign Key", f"Zero orphaned rows: {desc}", 0, orphans, orphans == 0)

        # 3. NULL Preservation Checks
        null_checks = [
            ("NULL_ORD_DM", "orders.delivered_minutes IS NULL (CANCELLED+REFUNDED)",
             "SELECT SUM(delivered_minutes IS NULL) FROM orders", 18666),
            ("NULL_ORD_PROMO", "orders.promo_code IS NULL (no discount)",
             "SELECT SUM(promo_code IS NULL) FROM orders", 277075),
            ("NULL_ORD_PARENT", "orders.parent_order_id IS NULL (non-refund rows)",
             "SELECT SUM(parent_order_id IS NULL) FROM orders", 325642),
            ("NULL_DELIV_DM", "delivered_orders.delivered_minutes IS NULL",
             "SELECT SUM(delivered_minutes IS NULL) FROM delivered_orders", 0),
            ("NULL_DELIV_REF", "delivered_orders.refund_order_id IS NULL (unrefunded orders)",
             "SELECT SUM(refund_order_id IS NULL) FROM delivered_orders", 306976),
            ("NULL_REF_DM", "refunds.delivered_minutes IS NULL (all refund rows)",
             "SELECT SUM(delivered_minutes IS NULL) FROM refunds", 10005),
            ("NULL_CANC_DM", "cancelled_orders.delivered_minutes IS NULL (all cancelled rows)",
             "SELECT SUM(delivered_minutes IS NULL) FROM cancelled_orders", 8661),
        ]
        for nid, desc, sql_q, exp_nulls in null_checks:
            actual_nulls = int(_fetch_scalar(cur, sql_q))
            add_check(nid, "NULL Preservation", desc, exp_nulls, actual_nulls, actual_nulls == exp_nulls)

        # 4. Refund-Parent Reconciliation Checks
        cur.execute(
            """
            SELECT
                COUNT(*),
                SUM(
                    r.customer_id <> d.customer_id
                    OR r.store_id <> d.store_id
                    OR r.city <> d.city
                    OR ABS(r.gmv - d.refund_gmv) > 0.001
                    OR ABS(r.refund_abs_gmv - d.refund_abs_gmv) > 0.001
                    OR d.is_refunded <> 1
                    OR COALESCE(d.refund_order_id, '') <> r.order_id
                ),
                SUM(r.customer_id <> d.customer_id),
                SUM(r.store_id <> d.store_id),
                SUM(r.city <> d.city),
                SUM(ABS(r.gmv - d.refund_gmv) > 0.001),
                SUM(ABS(r.refund_abs_gmv - d.refund_abs_gmv) > 0.001),
                SUM(d.is_refunded <> 1),
                SUM(COALESCE(d.refund_order_id, '') <> r.order_id)
            FROM refunds r
            INNER JOIN delivered_orders d ON r.parent_order_id = d.order_id
            """
        )
        (
            ref_links,
            total_mismatched_records,
            cust_mism,
            store_mism,
            city_mism,
            signed_amt_mism,
            abs_amt_mism,
            flag_mism,
            rev_link_mism,
        ) = [int(x or 0) for x in cur.fetchone()]
        condition_sum = (
            cust_mism
            + store_mism
            + city_mism
            + signed_amt_mism
            + abs_amt_mism
            + flag_mism
            + rev_link_mism
        )
        add_check("REF_LINK", "Refund Linkage", "Refunds linked 1-to-1 to delivered_orders", 10005, ref_links, ref_links == 10005)
        add_check(
            "REF_ATTR",
            "Refund Linkage",
            "Zero customer/store/city/amount/flag/reverse-link mismatches",
            0,
            total_mismatched_records,
            total_mismatched_records == 0 and condition_sum == 0,
        )

        # 5. Financial Totals Check
        cur.execute(
            """
            SELECT
                CAST(SUM(gmv) AS DECIMAL(14,2)),
                CAST(SUM(refund_gmv) AS DECIMAL(14,2)),
                CAST(SUM(net_gmv) AS DECIMAL(14,2))
            FROM delivered_orders
            """
        )
        deliv_gmv, deliv_ref_gmv, deliv_net_gmv = cur.fetchone()
        add_check("FIN_DELIV_GMV", "Financials", "delivered_orders SUM(gmv)", "179631206.20", str(deliv_gmv), Decimal(str(deliv_gmv)) == Decimal("179631206.20"))
        add_check("FIN_REF_GMV", "Financials", "delivered_orders SUM(refund_gmv)", "-3374553.45", str(deliv_ref_gmv), Decimal(str(deliv_ref_gmv)) == Decimal("-3374553.45"))
        add_check("FIN_NET_GMV", "Financials", "delivered_orders SUM(net_gmv)", "176256652.75", str(deliv_net_gmv), Decimal(str(deliv_net_gmv)) == Decimal("176256652.75"))

        orders_gmv_sum = _fetch_scalar(cur, "SELECT CAST(SUM(gmv) AS DECIMAL(14,2)) FROM orders")
        add_check("FIN_ORDERS_GMV", "Financials", "orders SUM(gmv) (delivered + cancelled + refunds)", "181101264.32", str(orders_gmv_sum), Decimal(str(orders_gmv_sum)) == Decimal("181101264.32"))

    results_df = pd.DataFrame(checks)
    failed = results_df[results_df["status"] != "PASS"]
    if not failed.empty:
        raise RuntimeError(f"MySQL validation failed:\n{failed.to_string(index=False)}")
    return results_df


def main() -> None:
    config = load_db_config(PROJECT_ROOT)
    print(f"Validating MySQL database ({config.safe_summary()})...")
    conn = get_connection(config, select_database=True)
    try:
        results_df = validate_database(conn)
        print(results_df.to_string(index=False))
        print(f"\nALL {len(results_df)} MYSQL VALIDATION CHECKS PASSED.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
