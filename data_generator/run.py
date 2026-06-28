"""
This script runs everything in generator.py and saves the result to disk as
Parquet files, inside data/generated.

How to run it:
    python -m data_generator.run
    SPARK_ISSUES_PROFILE=small python -m data_generator.run
    python -m data_generator.run --num-days 3

The orders table is saved split up by order_date, into separate folders,
one per day. That split is not just a performance trick added here. It is
the actual setup that the predicate pushdown issue needs to exist later,
since that issue is about reading only one day's folder instead of
reading everything.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# This lets the script find the spark package without needing to install
# anything first, as long as it is run from the repo root. The same trick
# is used in tests/test_scaffold.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spark.config import load_config  # noqa: E402
from spark.spark_session import get_spark_session  # noqa: E402

from data_generator.generator import generate_all  # noqa: E402

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--num-days", type=int, default=1, help="How many days of orders to generate (default: 1)"
    )
    parser.add_argument(
        "--profile", type=str, default=None, help="Override SPARK_ISSUES_PROFILE for this run"
    )
    args = parser.parse_args()


    cfg = load_config(profile=args.profile)
    spark = get_spark_session("data-generator", cfg=cfg)

    print(f"Profile: {cfg.profile_name} ({cfg.description})")
    print(
        f"Skew dial: top {cfg.skew.top_n_skewed_skus} SKUs get "
        f"{cfg.skew.skew_fraction:.0%} of orders; {cfg.skew.duplicate_rate:.1%} duplicate rate"
    )

    tables = generate_all(spark, cfg, num_days=args.num_days)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for name, df in tables.items():
        out_path = OUTPUT_DIR / name
        if name == "orders":
            df.write.mode("overwrite").partitionBy("order_date").parquet(str(out_path))
        else:
            df.write.mode("overwrite").parquet(str(out_path))
        print(f"  wrote {name} -> {out_path} ({df.count()} rows)")


    spark.stop()


if __name__ == "__main__":
    main()