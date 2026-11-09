# Spain Grid Pulse

[![CI](https://github.com/jonathantorresdata/spain-grid-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/jonathantorresdata/spain-grid-pulse/actions/workflows/ci.yml)
[![Daily pipeline](https://github.com/jonathantorresdata/spain-grid-pulse/actions/workflows/daily.yml/badge.svg)](https://github.com/jonathantorresdata/spain-grid-pulse/actions/workflows/daily.yml)

**When is electricity cheapest in Spain, and why?** A data pipeline that collects electricity prices, the generation mix and the weather every day from public APIs, models them with dbt and publishes the answer as a page that rebuilds itself every morning.

**Live page:** https://jonathantorresdata.github.io/spain-grid-pulse/

![Spain Grid Pulse](docs/img/site_top.png)

## What the data says (Jan 2023 – Nov 2026, 33,816 hourly prices)

- **Renewables make power ~4× cheaper.** Days with 60% or more renewable generation averaged **33.5 €/MWh** on the wholesale market; days below 40% averaged **127.2 €/MWh** (correlation −0.75).
- **The hour matters as much as the day.** On 9 November 2026 the regulated retail price (PVPC) was 0.087 €/kWh at 14:00 and 0.395 €/kWh at 21:00: the same washing machine cycle cost 78% less at lunchtime.
- **Power is often free.** 941 hours in 2026 so far had a wholesale price of 0 €/MWh or below, almost all of them on sunny spring afternoons.
- **Even the retail price went negative.** The first run of the data tests flagged negative PVPC values: since September 2026 the regulated price itself has dropped below zero on nine days.

## How it works

```mermaid
flowchart LR
    A[REE apidatos<br/>prices, generation, demand] --> C[extract<br/>retries + backoff<br/>incremental by month]
    B[Open-Meteo<br/>weather in 4 places] --> C
    C --> D[(bronze<br/>raw JSON per month)]
    D --> E[dbt on DuckDB<br/>staging → silver → gold<br/>24 tests]
    E --> F[static site<br/>GitHub Pages]
    G[GitHub Actions<br/>every day 06:17 UTC] -.-> C
```

| Layer | Contents |
|---|---|
| **Bronze** | Every API response as received, one JSON file per source and month (`data/bronze/<source>/<YYYY-MM>.json`). |
| **Staging** | Views that flatten the nested JSON (REE series, Open-Meteo arrays) and keep the source file name for lineage. |
| **Silver** | One clean table per grain: `prices_hourly` (UTC key, so the 25-hour clock-change day is kept), `generation_daily`, `demand_daily`, `weather_daily`, plus a technology seed (renewable or not). |
| **Gold** | `fct_prices_hourly`, `fct_energy_daily` (prices, mix, demand and weather side by side), `dim_date` and `agg_hourly_profile`. |

### Engineering choices

- **Incremental and idempotent extraction.** Each run requests only missing months plus the two most recent ones, which are always refreshed because both sources correct recent values (late-arriving data). Files are written atomically, so a crash never leaves a half-written month. [ADR 0003](docs/adr/0003-incremental-with-refresh-window.md)
- **Resilient client.** Retries with exponential backoff on network errors, rate limits and server errors, including REE's habit of answering temporary failures with HTTP 400; client errors fail fast. Covered by unit tests.
- **Data quality as a gate.** 31 dbt tests: unique keys, value ranges, relationships, a mapping test that fails if REE adds a new generation technology, a completeness test (every past day has 23–25 hourly prices) and a freshness test. If any fails, the daily run fails and the page is not rebuilt.
- **Two timelines handled.** The spot market moved from hourly to 15-minute prices in October 2025; silver averages them to the hour so the history stays comparable.
- **Free to run.** DuckDB + dbt run in seconds; GitHub Actions schedules the job and keeps bronze between runs with its cache; GitHub Pages serves the result.

Decisions: [docs/adr](docs/adr/). Orchestrated with Airflow in [grid-pulse-airflow](https://github.com/jonathantorresdata/grid-pulse-airflow).

## Run it

Requirements: Python 3.11+.

```bash
git clone https://github.com/jonathantorresdata/spain-grid-pulse.git
cd spain-grid-pulse
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python scripts/run_pipeline.py      # first run backfills from 2023-01-01 (~330 API calls, a few minutes)
open site/index.html                # or: python -m http.server -d site
python -m pytest -q                 # unit tests
```

Later runs are incremental (about 15 API calls). `--start YYYY-MM-DD` changes the history kept; `--skip-ingest` rebuilds models and page without calling the APIs.

## Project structure

```
gridpulse/          extraction (sources, HTTP client, incremental ingest) and site builder
dbt/                staging, silver and gold models, seeds and tests
scripts/            run_pipeline.py: extract → dbt build → publish, exit code 1 on failure
tests/              unit tests for the extractor
docs/adr/           architecture decision records
.github/workflows/  CI on every push, daily pipeline + GitHub Pages deploy
```

## Data sources

- [Red Eléctrica de España, REData API](https://www.ree.es/es/apidatos): electricity prices, generation by technology, demand.
- [Open-Meteo historical weather API](https://open-meteo.com/) (CC BY 4.0): daily weather in Madrid, Zaragoza, Sevilla and Lugo.
