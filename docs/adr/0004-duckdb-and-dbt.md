# 0004 — DuckDB and dbt instead of a cloud warehouse

**Context.** The data is small (tens of thousands of hourly rows) and the project must run for free every day.

**Decision.** Transform with dbt on DuckDB, an embedded analytical database. Layers: staging (views that flatten the JSON), silver (clean tables, one grain each) and gold (facts, a date dimension and an hourly profile), with schema and singular tests.

**Consequences.**
- The whole pipeline runs in under a minute on a laptop or a CI runner, at no cost.
- The dbt project is portable: the same models would run on Databricks or another adapter with small dialect changes.
