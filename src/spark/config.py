"""
Scale-profile + seed configuration loader for the Spark Issues series.

DESIGN.md requires the seed to be stored in config, not inline, and a
config.yaml with scale profiles so readers with less RAM can reproduce the
*methodology* even if absolute row counts differ.

Usage:
    from spark.config import load_config

    cfg = load_config()                  # profile from SPARK_ISSUES_PROFILE env, else "default"
    cfg = load_config(profile="small")   # explicit override wins over env

    cfg.seed                  -> int
    cfg.spark.driver_memory   -> str
    cfg.data.orders_per_day   -> int
    cfg.skew.skew_fraction    -> float
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Union

import yaml

# repo_root/src/spark/config.py -> repo_root
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "config.yaml"


@dataclass(frozen=True)
class SparkProfile:
    driver_memory: str
    executor_memory: str
    shuffle_partitions: int


@dataclass(frozen=True)
class SkewProfile:
    top_n_skewed_skus: int
    skew_fraction: float
    duplicate_rate: float


@dataclass(frozen=True)
class DataProfile:
    orders_per_day: int
    dark_store_count: int
    sku_count: int
    customer_count: int
    rider_count: int


@dataclass(frozen=True)
class Config:
    profile_name: str
    description: str
    seed: int
    spark: SparkProfile
    data: DataProfile
    skew: SkewProfile


def load_config(
    profile: Optional[str] = None,
    config_path: Optional[Union[Path, str]] = None,
) -> Config:
    """Load a named scale profile from config.yaml.

    Profile name resolution order: explicit `profile` arg > SPARK_ISSUES_PROFILE
    env var > "default".
    """
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    with open(path, "r") as f:
        raw: dict[str, Any] = yaml.safe_load(f)

    profile_name = profile or os.environ.get("SPARK_ISSUES_PROFILE", "default")

    try:
        profile_raw = raw["profiles"][profile_name]
    except KeyError as exc:
        available = ", ".join(raw["profiles"].keys())
        raise ValueError(
            f"Unknown profile '{profile_name}'. Available profiles: {available}"
        ) from exc

    return Config(
        profile_name=profile_name,
        description=profile_raw["description"],
        seed=raw["seed"],
        spark=SparkProfile(**profile_raw["spark"]),
        data=DataProfile(**profile_raw["data"]),
        skew=SkewProfile(**raw["skew"]),
    )