"""
Scaffold sanity checks.

These don't test any issue-module logic (there isn't any yet) — they confirm the
scaffold itself works: config loads correctly for every profile, and a
SparkSession actually starts with the expected settings applied. If these
fail, nothing built on top of the scaffold can be trusted.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Allow running `pytest tests/` directly from the repo root without installing
# the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spark.config import load_config  # noqa: E402
from spark.spark_session import get_spark_session  # noqa: E402


@pytest.mark.parametrize("profile", ["small", "default", "large"])
def test_load_config_known_profiles(profile: str) -> None:
    cfg = load_config(profile=profile)
    assert cfg.profile_name == profile
    assert cfg.seed == 42
    assert cfg.data.orders_per_day > 0
    assert cfg.spark.shuffle_partitions > 0


def test_load_config_unknown_profile_raises() -> None:
    with pytest.raises(ValueError, match="Unknown profile"):
        load_config(profile="does-not-exist")


def test_load_config_default_when_unspecified(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SPARK_ISSUES_PROFILE", raising=False)
    cfg = load_config()
    assert cfg.profile_name == "default"


def test_spark_session_starts_with_small_profile() -> None:
    """Use the small profile here so the scaffold test itself stays cheap."""
    spark = get_spark_session("scaffold-smoke-test", profile="small")
    try:
        assert spark.conf.get("spark.sql.shuffle.partitions") == "8"
        df = spark.createDataFrame([(1, "a"), (2, "b")], ["id", "val"])
        assert df.count() == 2
    finally:
        spark.stop()