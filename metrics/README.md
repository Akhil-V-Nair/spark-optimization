# Metrics harness

Per DESIGN.md, this directory will hold the per-stage/task metrics
collection built once and reused by every issue module:

- Task-duration spread, shuffle bytes, spill bytes, GC time.
- Collected via a SparkListener or the History Server REST API.
- Written out as one CSV per run (the evidence — committed to the repo per
  DESIGN.md, unlike generated data itself).
