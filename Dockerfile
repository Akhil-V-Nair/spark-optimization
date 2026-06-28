# Spark Issues Series — dev/test container.
#
# Bundles Python, a JDK, and every pinned dependency from requirements.txt, so
# `docker build` replaces installing Python/JDK/venv by hand. See DESIGN.md
# for why dependency versions are pinned exactly.

FROM python:3.12-slim

# Spark needs a JVM under the hood — PySpark talks to it via py4j.
# This base image's Debian release (check with `cat /etc/os-release` inside a
# build) determines what's installable here. As of this writing it resolves
# to Trixie (Debian 13), which dropped openjdk-17-jdk from its repos entirely
# (only 21 and 25 are available) — so this uses 21, already verified
# elsewhere in this project to work fine with Spark 4.x and documented in the
# README as a supported alternative to the JDK 17 default DESIGN.md calls for.
# If the base image moves to a Debian release that ships openjdk-17 again,
# switching this back is a one-line change.
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-21-jdk-headless && \
    rm -rf /var/lib/apt/lists/*

# Debian's java-alternatives system maintains this symlink to whichever JVM
# is active, regardless of CPU architecture (amd64/arm64) — more portable
# than hardcoding a path like /usr/lib/jvm/java-17-openjdk-amd64.
ENV JAVA_HOME=/usr/lib/jvm/default-java
ENV PYTHONPATH=/app/src

WORKDIR /app

# Installing deps in their own layer (before copying the rest of the repo)
# means editing code doesn't bust the pip-install cache on rebuild.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default action: run the scaffold sanity tests.
# Override at `docker run` time for other commands, e.g.:
#   docker run --rm -it spark-optimization bash
CMD ["pytest", "tests/", "-v"]