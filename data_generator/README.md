# Data generator

Per DESIGN.md, this directory will hold the **one parameterized generator**
feeding the performance, correctness, and IO issue modules:

- An explicit, readable skew dial ("these N keys get X% of rows") — not an opaque
  statistical draw.
- Tunable row count (driven by the active scale profile in `config/config.yaml`).
- Tunable file/partition layout, for the small-files issue module.
