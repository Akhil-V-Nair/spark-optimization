"""
This file builds the fake data used across the project: the orders table,
the product catalog (sku_catalog), and the customers table.

Everything here is built using Spark's own functions to create columns
(F.rand, F.when, F.element_at), instead of writing a Python loop that
creates rows one at a time. At the sizes this project works with (hundreds
of thousands to millions of rows), a Python loop would be slow, and it
would also defeat the point of using Spark to generate the data in the
first place.

The skew dial is just a setting that controls how unevenly orders land on
a small group of products instead of spreading out evenly across all of
them. A small number of products are picked as the hot ones. For every
order, a random roll decides whether it lands on one of those hot products
or on any product at random. The percentage of orders that land on the
hot products is controlled by skew_fraction in config.yaml, so the amount
of skew can be turned up or down without touching this code. Reading
generate_orders from top to bottom shows exactly how this works, there is
no hidden statistics behind it.

A note on repeatability: F.rand(seed) gives the same random numbers every
time, as long as the seed and the way the data is split across machines
stay the same. That is why every part of this file goes through
get_spark_session, which fixes the number of partitions for the active
profile. If the profile changes, or the Spark version changes, the exact
row by row values could change even with the same seed, but the overall
shape of the skew (the percentage of orders on hot products) will not
change.
"""
from __future__ import annotations

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from spark.config import Config


def generate_sku_catalog(spark: SparkSession, cfg: Config) -> DataFrame:
    """A small lookup table of every product. It is small enough that Spark
    can later just copy the whole thing to every machine instead of
    splitting it up across the cluster."""
    n = cfg.data.sku_count
    return (
        spark.range(n)
        .withColumnRenamed("id", "sku_id")
        .withColumn("sku_name", F.concat(F.lit("SKU-"), F.col("sku_id")))
        .withColumn(
            "category",
            F.element_at(
                F.array(*[F.lit(c) for c in ("grocery", "dairy", "snacks", "household", "produce")]),
                (F.col("sku_id") % 5 + 1).cast("int"),
            ),
        )
        .withColumn("unit_price", F.round(F.rand(cfg.seed) * 500 + 10, 2))
    )


def generate_customers(spark: SparkSession, cfg: Config) -> DataFrame:
    """A table of every customer, grouped by pincode so orders can later be
    analyzed area by area (covered in DESIGN.md)."""
    n = cfg.data.customer_count
    return (
        spark.range(n)
        .withColumnRenamed("id", "customer_id")
        # The pincode range is small on purpose, much smaller than the
        # number of customers, so many customers end up sharing the same
        # pincode. That is what makes grouping by area meaningful later.
        .withColumn("pincode", (110000 + (F.rand(cfg.seed + 100) * 900).cast("int")))
        .withColumn(
            "signup_date",
            F.date_sub(F.current_date(), (F.rand(cfg.seed + 101) * 730).cast("int")),
        )
    )


def generate_orders(
    spark: SparkSession,
    cfg: Config,
    num_days: int = 1,
) -> DataFrame:
    """The main orders table. How much skew there is, and how many orders
    get duplicated, both come from the config file, never typed directly
    into this code (covered in DESIGN.md).

    Columns:
        order_id, order_date, dark_store_id, sku_id, customer_id, quantity,
        is_retry_duplicate (true or false. This is marked directly instead
        of being left hidden, so tests and later code can check exactly
        which rows are duplicates without guessing.)
    """
    n = cfg.data.orders_per_day * num_days
    top_n = cfg.skew.top_n_skewed_skus
    skew_fraction = cfg.skew.skew_fraction
    duplicate_rate = cfg.skew.duplicate_rate

    if top_n > cfg.data.sku_count:
        raise ValueError(
            f"skew.top_n_skewed_skus ({top_n}) cannot exceed data.sku_count ({cfg.data.sku_count})"
        )

    # The hot product ids are simply the first N ids (0 up to top_n minus
    # 1). They are not a random subset, and they do not change between
    # runs, so anyone reading this code can see exactly which products are
    # hot.
    hot_sku_ids = F.array(*[F.lit(i) for i in range(top_n)])

    base = (
        spark.range(n)
        .withColumnRenamed("id", "order_id")
        .withColumn(
            "order_date",
            F.date_sub(F.current_date(), (F.col("order_id") % F.lit(max(num_days, 1))).cast("int")),
        )
        .withColumn("dark_store_id", (F.rand(cfg.seed + 1) * cfg.data.dark_store_count).cast("int"))
        .withColumn("customer_id", (F.rand(cfg.seed + 2) * cfg.data.customer_count).cast("int"))
        .withColumn("_skew_roll", F.rand(cfg.seed + 3))
        .withColumn(
            "sku_id",
            F.when(
                F.col("_skew_roll") < F.lit(skew_fraction),
                # Landed on a hot product: pick one of the hot product ids
                # at random.
                F.element_at(hot_sku_ids, (F.rand(cfg.seed + 4) * F.lit(top_n)).cast("int") + 1),
            ).otherwise(
                # Otherwise: pick from every product at random. Hot
                # products can still show up here too, just by chance,
                # same as in real life. This branch is not what causes
                # the skew though, the branch above is.
                (F.rand(cfg.seed + 5) * cfg.data.sku_count).cast("int")
            ),
        )
        .withColumn("quantity", (F.rand(cfg.seed + 6) * 5 + 1).cast("int"))
        .withColumn("is_retry_duplicate", F.lit(False))
        .drop("_skew_roll")
    )

    # This simulates checkout retries (covered in DESIGN.md). A
    # percentage of orders get repeated with the exact same order_id, as
    # if the customer's request was retried and created a second row for
    # the same order. Each repeated row is marked is_retry_duplicate true,
    # instead of being hidden, so it is easy to check later exactly which
    # rows are duplicates.
    duplicates = (
        base.withColumn("_dup_roll", F.rand(cfg.seed + 7))
        .filter(F.col("_dup_roll") < F.lit(duplicate_rate))
        .drop("_dup_roll")
        .withColumn("is_retry_duplicate", F.lit(True))
    )

    return base.unionByName(duplicates)


def generate_all(spark: SparkSession, cfg: Config, num_days: int = 1) -> dict[str, DataFrame]:
    """A shortcut that builds all three tables at once."""
    return {
        "sku_catalog": generate_sku_catalog(spark, cfg),
        "customers": generate_customers(spark, cfg),
        "orders": generate_orders(spark, cfg, num_days=num_days),
    }