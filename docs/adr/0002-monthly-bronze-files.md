# 0002 — One raw JSON file per source and month

**Context.** The APIs limit how much can be asked in one request, and their answers are nested JSON that may change shape over time.

**Decision.** Store every response exactly as received in `data/bronze/<source>/<YYYY-MM>.json` (weather: `data/bronze/weather/<place>/<YYYY-MM>.json`). Files are written atomically (temporary file + rename). dbt reads them with DuckDB's `read_json`, keeping the file name as lineage.

**Consequences.**
- Reprocessing never needs the API: silver and gold can be rebuilt from bronze at any time.
- A month is the unit of idempotency: re-running a month overwrites its file, so duplicates are impossible.
- Schema changes upstream are absorbed in the staging models, not in the extractor.
