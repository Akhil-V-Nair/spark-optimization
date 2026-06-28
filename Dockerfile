# Spark Issues Series — dev/test container.
#
# Bundles Python, a JDK, and every pinned dependency from requirements.txt, so
# `docker build` replaces installing Python/JDK/venv by hand. See DESIGN.md
# for why dependency versions are pinned exactly.

FROM python:3.12-slim

# Spark needs a JVM under the hood — PySpark talks to it via py4j.
# Debian Bookworm (this image's base) ships OpenJDK 17 in its main repos,
# matching the JDK 17 default DESIGN.md calls for.
RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-17-jdk-headless && \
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