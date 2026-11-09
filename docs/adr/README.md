# Architecture decision records

| # | Decision |
|---|---|
| [0001](0001-public-apis-without-keys.md) | Use public APIs that need no key (REE apidatos, Open-Meteo) |
| [0002](0002-monthly-bronze-files.md) | Store raw responses as one JSON file per source and month |
| [0003](0003-incremental-with-refresh-window.md) | Incremental extraction with a two-month refresh window |
| [0004](0004-duckdb-and-dbt.md) | DuckDB + dbt instead of a cloud warehouse |
| [0005](0005-github-actions-and-pages.md) | GitHub Actions as the scheduler and GitHub Pages as the front end |
