# 0003 — Incremental extraction with a refresh window

**Context.** A full backfill since 2023 takes about 330 requests. Recent values are corrected by both sources for a few days (late-arriving data), and tomorrow's prices are published the evening before.

**Decision.** Each run requests only the months missing from bronze plus the two most recent months, which are always refreshed. Prices are requested up to tomorrow; weather up to five days ago, matching Open-Meteo's archive delay.

**Consequences.**
- A daily run makes about 15 requests instead of 330.
- Late corrections are picked up automatically, and the run is idempotent: running it twice gives the same bronze.
- Data quality tests catch the failure modes: a day without its 23–25 hourly prices, prices that stop updating, or a new generation technology that the mapping does not know.
