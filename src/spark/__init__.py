"""Shared scaffold: config loading + SparkSession builder.

Every issue module imports from here rather than re-implementing config/session
setup, so the seed, scale profile, and Spark settings stay consistent across the
series (see DESIGN.md).
"""