"""
This script checks the data already written to disk by run.py against the
data model agreed on for this project. It is a different kind of check than
the tests in tests/test_data_generator.py. Those tests check the generation
functions directly in memory. This script checks the actual Parquet files
on disk, the real thing produced by running run.py for real, including
whatever happens during the write and the read back afterward.

How to run it:
    python -m data_generator.validate
    SPARK_ISSUES_PROFILE=small python -m data_generator.validate

Run python -m data_generator.run first. This script does not generate
anything itself, it only reads and checks what is already there. It exits
with code 0 if every check passes, and code 1 if anything fails, so it can
be used as a simple pass or fail step, not just something to read by eye.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pyspark.sql import functions as F  # noqa: E402

from spark.config import load_config  # noqa: E402
from spark.spark_session import get_spark_session  # noqa: E402

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"

EXPECTED_COLUMNS = {
    "sku_catalog": {"sku_id", "sku_name", "category", "unit_price"},
    "customers": {"customer_id", "pincode", "signup_date"},
    "orders": {
        "order_id",
        "order_date",
        "dark_store_id",
        "sku_id",
        "customer_id",
        "quantity",
        "is_retry_duplicate",
    },
}


def check(label: str, passed: bool) -> bool:
    print(f"  [{'PASS' if passed else 'FAIL'}] {label}")
    return passed


def main() -> None:
    cfg = load_config()
    print(f"Checking data in {OUTPUT_DIR} against the {cfg.profile_name} profile")

    for name in EXPECTED_COLUMNS:
        if not (OUTPUT_DIR / name).exists():
            print(f"\n  [FAIL] {name}: not found at {OUTPUT_DIR / name}")
            print("\nRun python -m data_generator.run first, then try this again.")
            sys.exit(1)

    spark = get_spark_session("data-validator", cfg=cfg)
    all_ok = True

    skus = spark.read.parquet(str(OUTPUT_DIR / "sku_catalog"))
    customers = spark.read.parquet(str(OUTPUT_DIR / "customers"))
    orders = spark.read.parquet(str(OUTPUT_DIR / "orders"))

    print("\nsku_catalog")
    all_ok &= check(
        "has exactly the expected columns", set(skus.columns) == EXPECTED_COLUMNS["sku_catalog"]
    )
    all_ok &= check(
        f"row count matches config ({cfg.data.sku_count})", skus.count() == cfg.data.sku_count
    )

    print("\ncustomers")
    all_ok &= check(
        "has exactly the expected columns", set(customers.columns) == EXPECTED_COLUMNS["customers"]
    )
    all_ok &= check(
        f"row count matches config ({cfg.data.customer_count})",
        customers.count() == cfg.data.customer_count,
    )

    print("\norders")
    all_ok &= check(
        "has exactly the expected columns", set(orders.columns) == EXPECTED_COLUMNS["orders"]
    )

    # The number of date partitions actually on disk tells us how many days
    # were generated, which we cannot otherwise know from config alone.
    partition_dirs = sorted(p.name for p in (OUTPUT_DIR / "orders").glob("order_date=*"))
    all_ok &= check(
        f"orders is actually split into date partitions on disk ({len(partition_dirs)} found)",
        len(partition_dirs) > 0,
    )

    num_days_found = max(len(partition_dirs), 1)
    expected_base_rows = cfg.data.orders_per_day * num_days_found

    dup_count = orders.filter(F.col("is_retry_duplicate")).count()
    non_dup_count = orders.count() - dup_count
    all_ok &= check(
        f"non-duplicate row count matches config times days found "
        f"(expected {expected_base_rows}, got {non_dup_count})",
        non_dup_count == expected_base_rows,
    )

    actual_dup_rate = dup_count / non_dup_count if non_dup_count else 0
    all_ok &= check(
        f"duplicate rate matches config (expected about {cfg.skew.duplicate_rate:.1%}, "
        f"got {actual_dup_rate:.1%})",
        abs(actual_dup_rate - cfg.skew.duplicate_rate) < 0.01,
    )

    sku_orphans = orders.join(skus, on="sku_id", how="left_anti").count()
    all_ok &= check("every order's sku_id exists in sku_catalog", sku_orphans == 0)

    customer_orphans = orders.join(customers, on="customer_id", how="left_anti").count()
    all_ok &= check("every order's customer_id exists in customers", customer_orphans == 0)

    non_dup_orders = orders.filter(~F.col("is_retry_duplicate"))
    hot_sku_ids = list(range(cfg.skew.top_n_skewed_skus))
    hot_count = non_dup_orders.filter(F.col("sku_id").isin(hot_sku_ids)).count()
    hot_fraction = hot_count / non_dup_orders.count()
    all_ok &= check(
        f"skew dial holds (expected at least about {cfg.skew.skew_fraction:.0%} of orders on "
        f"the top {cfg.skew.top_n_skewed_skus} SKUs, got {hot_fraction:.1%})",
        hot_fraction >= cfg.skew.skew_fraction - 0.01,
    )

    spark.stop()

    print("\n" + ("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED"))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()