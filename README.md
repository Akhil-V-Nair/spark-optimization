# Spark Issues Series

Recreate real, documented Apache Spark issues with runnable code, explain the
mechanism (anchored to official Apache docs), fix it, and measure the fix with
real captured metrics — framed through a quick-commerce business scenario.

this README is just the "how do I run it" layer.

## Status

This repo is being built incrementally. Current state:

- [x] **Scaffold** (this commit): repo structure, pinned deps, scale
      profiles, seeded randomness, Dockerized one-command setup.
- [ ] Data generator
- [ ] Metrics harness
- [ ] First issue module (data skew)
- [ ] Remaining issue modules
- [ ] Visuals & write-up


## Requirements

- **Docker** (Docker Desktop on Windows/Mac, or Docker Engine on Linux) — that's it.
  Python, the JDK, and every pinned package live inside the image; nothing else
  needs to be installed on your machine. Check with `docker --version`.
- ~2GB free disk for the image

### Hardware minimums (see DESIGN.md)

| Profile | RAM | What it's for |
|---|---|---|
| `small` | 8GB | Workable — same methodology, fewer rows |
| `default` | 16GB | Comfortable — matches the row counts in DESIGN.md |
| `large` | 32GB+ | Stress profile, amplifies skew effects further |

These are the RAM figures for whatever's actually running Spark, which here
means **Docker Desktop's own memory allocation**, not just your host machine's
total RAM. If you're on the `default` profile, make sure Docker Desktop's
Settings → Resources → Memory is set to at least ~10GB (8GB for Spark's
configured `driver_memory`/`executor_memory` plus headroom for the JVM and OS) —
Docker Desktop defaults to a fraction of host RAM, which may be too low.

Pick a profile with `-e SPARK_ISSUES_PROFILE=small` on the `docker run` command.
Profiles live in `config/config.yaml`.

## Setup

```bash
git clone https://github.com/Akhil-V-Nair/spark-optimization.git
cd spark-optimizations
docker build -t spark-optimization .
docker run --rm spark-optimization
```

**Expected output:** 6 passed (3 profile-loading tests × parametrize, 1
unknown-profile test, 1 default-profile test, 1 SparkSession-starts test).
The build step takes a few minutes the first time (downloading the base
image, installing the JDK, installing pinned packages); the test run itself
is roughly 10–15 seconds. Re-running `docker run` after the first build is
fast since the image is cached — only `docker build` needs to repeat, and
only after you change `requirements.txt` or the `Dockerfile`.



To get a shell inside the container instead of running tests:

```bash
# bash/Git Bash/WSL:
docker run --rm -it -v "$(pwd):/app" spark-optimization bash

# PowerShell:
docker run --rm -it -v "${PWD}:/app" spark-optimization bash

# cmd.exe:
docker run --rm -it -v "%cd%:/app" spark-optimization bash
```

If `docker build` or `docker run` fails immediately, the most likely cause is
Docker Desktop not actually running yet — check for its icon/tray status
before looking anywhere else.

## Versions (why these pins)

Pinned in `requirements.txt` (installed inside the image), verified current as of June 2026:

- `pyspark==4.1.2` — current stable Spark 4.1.x release; requires Python ≥3.10.
- `pandas==2.2.3`, `pyarrow==17.0.0` — both above PySpark 4.1's raised minimums
  (pandas ≥2.2.0, pyarrow ≥15.0.0 as of Spark 4.1).
- `numpy==2.1.3`, `faker==40.13.0`, `pyyaml==6.0.2` — current stable releases at
  time of writing.

The JDK is pinned too, in the `Dockerfile` (`openjdk-17-jdk-headless`) — so
unlike a host-installed JDK, this is part of what's actually reproducible
between machines, not just "whatever happened to already be on your PATH."

If you're reproducing this later and these have drifted, that's fine — the point
of pinning is that *your* run is reproducible, not that it matches some external
moment in time. Update the pins deliberately, rebuild (`docker build -t spark-optimization .`),
and re-run to confirm nothing broke.
