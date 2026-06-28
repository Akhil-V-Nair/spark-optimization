# Spark Issues Series

Recreate real, documented Apache Spark issues with runnable code, explain the
mechanism (anchored to official Apache docs), fix it, and measure the fix with
real captured metrics — framed through a quick-commerce business scenario.


## Requirements

- **JDK 17 or 21** — Spark 4.x defaults to JDK 17 (DESIGN.md §7); JDK 21 also works
  and is what this scaffold was verified against. Check with `java -version`.

- **Python 3.10–3.13** (PySpark 4.1.2's supported range)
- ~2GB free disk for the venv + pinned packages

### Hardware minimums (DESIGN.md §7)

| Profile | RAM | What it's for |
|---|---|---|
| `small` | 8GB | Workable — same methodology, fewer rows |
| `default` | 16GB | Comfortable — matches the row counts in DESIGN.md §1b |
| `large` | 32GB+ | Stress profile, amplifies skew effects further |

Pick a profile with `PROFILE=small make setup` or at runtime via
`SPARK_ISSUES_PROFILE=small`. Profiles live in `config/config.yaml`.

## Setup

```bash
git clone https://github.com/Akhil-V-Nair/spark-optimization.git
cd spark-optimizations
make setup          # creates .venv, installs pinned deps from requirements.txt
make test           # runs the Phase 0 scaffold sanity tests
```

**Expected output for `make test`:** 6 passed (3 profile-loading tests × parametrize,
1 unknown-profile test, 1 default-profile test, 1 SparkSession-starts test) in
roughly 10-15 seconds once the venv exists. Expect a few minutes the first time
`make setup` runs — PySpark itself is a sizeable install. This exact sequence
(`make setup` → `make test`) was run end-to-end while building this scaffold,
on JDK 21 / Python 3.12 / Ubuntu 24.04, and produced the output above.

If `make test` fails immediately with a Java-related error, it's almost always a
missing or wrong-major-version JDK — re-check `java -version` against the JDK 17
requirement above before looking anywhere else.

## Versions (why these pins)

Pinned in `requirements.txt`, verified current as of June 2026:

- `pyspark==4.1.2` — current stable Spark 4.1.x release; requires Python ≥3.10.
- `pandas==2.2.3`, `pyarrow==17.0.0` — both above PySpark 4.1's raised minimums
  (pandas ≥2.2.0, pyarrow ≥15.0.0 as of Spark 4.1).
- `numpy==2.1.3`, `faker==40.13.0`, `pyyaml==6.0.2` — current stable releases at
  time of writing.

If you're reproducing this later and these have drifted, that's fine — the point
of pinning is that *your* run is reproducible, not that it matches some external
moment in time. Update the pins deliberately and re-run `make test` to confirm
nothing broke.

## Repo structure

```
.
├── DESIGN.md              # read this first — full rationale, scope, confidence labels
├── config/
│   └── config.yaml        # scale profiles (small/default/large) + the shared seed
├── src/spark_issues/       # shared scaffold: config loader + SparkSession builder
├── data_generator/        # Phase 1 — not built yet
├── metrics/               # Phase 2 — not built yet
├── episodes/              # Phase 3+ — not built yet
├── tests/                 # Phase 0 scaffold sanity tests
├── Makefile
├── requirements.txt
└── LICENSE                # MIT
```

## Reproducibility notes

- Every episode will seed numpy, Faker, and Spark sampling from the single
  `seed` value in `config/config.yaml` (DESIGN.md §7) — never hardcoded inline.
- Generated data and DB volumes are `.gitignore`d; metrics CSVs and plots are
  **not** — they're the evidence that the fix actually worked, and get committed.

## License

MIT — see [LICENSE](./LICENSE).
