# Spark Issues Series, development and test container.
#
# This bundles Python, a JDK, and every pinned dependency from
# requirements.txt, so running docker build does the same job as manually
# installing Python, a JDK, and a virtual environment by hand. See
# DESIGN.md for why the dependency versions are pinned to exact numbers.

FROM python:3.12-slim

# Spark needs a JVM underneath it. PySpark talks to that JVM through a
# tool called py4j.
# Which Java packages are even available here depends on which Debian
# release this base image uses (check with cat /etc/os-release inside a
# build to see). As of this writing it resolves to Trixie (Debian 13),
# and Trixie dropped openjdk-17-jdk from its package list entirely, only
# 21 and 25 are available there. So this installs 21 instead. JDK 21 has
# already been verified elsewhere in this project to work fine with Spark
# 4.x, and the README documents it as a supported alternative to the JDK
# 17 default that DESIGN.md calls for.
# If the base image ever moves to a Debian release that ships openjdk-17
# again, switching this back is a one-line change.
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-21-jdk-headless && \
    rm -rf /var/lib/apt/lists/*

# JAVA_HOME is deliberately not set here. Installing any openjdk package
# through apt always wires up /usr/bin/java through Debian's
# update-alternatives system, no matter which JDK version or Debian
# release is involved. Spark's own launch script already falls back to
# looking for java on PATH when JAVA_HOME is not set, so relying on that
# is more reliable than guessing a symlink path that may or may not exist
# on a given image (one such guess, /usr/lib/jvm/default-java, turned out
# not to exist here and broke the container at runtime, which is why this
# comment exists instead of that line).
ENV PYTHONPATH=/app/src

WORKDIR /app

# These dependencies are installed in their own layer, before the rest of
# the repo gets copied in. That way, editing code later does not force
# Docker to redo this slow pip install step over again on rebuild.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# By default, this runs the scaffold sanity tests. To run something else
# instead, override the command when starting the container, for example:
#   docker run --rm -it spark-optimization bash
CMD ["pytest", "tests/", "-v"]