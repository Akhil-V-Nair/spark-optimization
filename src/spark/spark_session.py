"""
Shared SparkSession builder.

Every issue module should build its session through `get_spark_session` so that
scale-profile memory settings and seeded randomness (see DESIGN.md) are applied
consistently. A module that needs to demonstrate a *specific* misconfiguration
(e.g. disabling AQE to show pre-AQE skew behavior) should layer one extra
`.config(...)` on top of the returned builder pattern for that one setting —
don't fork this function per module, or settings drift silently across the
series.
"""
from __future__ import annotations

import random
from typing import Optional

import numpy as np
from pyspark.sql import SparkSession

from spark.config import Config, load_config


def seed_everything(seed: int) -> None:
    """Seed every source of randomness shared across the series.

    Covers stdlib `random` and `numpy`. Faker manages its own global RNG, so
    issue modules using Faker must additionally call `Faker.seed(seed)` right
    after constructing their Faker instance — see data_generator/ once it's
    built.
    """
    random.seed(seed)
    np.random.seed(seed)


def get_spark_session(
    app_name: str,
    cfg: Optional[Config] = None,
    profile: Optional[str] = None,
) -> SparkSession:
    """Build a SparkSession sized by the active scale profile, with seeding applied.

    Args:
        app_name: Spark application name, shown in the Spark UI / History Server.
        cfg: a pre-loaded Config. If omitted, one is loaded via `load_config(profile)`.
        profile: passed through to `load_config` if `cfg` is not given.
    """
    cfg = cfg or load_config(profile=profile)
    seed_everything(cfg.seed)

    builder = (
        SparkSession.builder.appName(app_name)
        .config("spark.driver.memory", cfg.spark.driver_memory)
        .config("spark.executor.memory", cfg.spark.executor_memory)
        .config("spark.sql.shuffle.partitions", cfg.spark.shuffle_partitions)
        .config("spark.sql.session.timeZone", "UTC")
    )
    return builder.getOrCreate()