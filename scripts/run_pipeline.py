"""Run the whole pipeline: extract to bronze, build and test the dbt models, publish the site.

Usage:
    python scripts/run_pipeline.py                     # incremental run (normal daily use)
    python scripts/run_pipeline.py --start 2023-01-01  # backfill from a given date
    python scripts/run_pipeline.py --skip-ingest       # rebuild models and site only

Exit code 0 when every step succeeded, 1 otherwise, so a scheduler can alert on failure.
"""

import argparse
import logging
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from gridpulse.http import FetchError  # noqa: E402
from gridpulse.ingest import ingest  # noqa: E402
from gridpulse.site import build_site  # noqa: E402

BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"
DBT_DIR = PROJECT_ROOT / "dbt"
DEFAULT_START = date(2023, 1, 1)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("pipeline")


def run_dbt() -> bool:
    """dbt build: create every model in dependency order and run its tests."""
    result = subprocess.run(
        ["dbt", "build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)],
        cwd=DBT_DIR,
    )
    return result.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Spain Grid Pulse pipeline")
    parser.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START, help="first day to keep (YYYY-MM-DD)")
    parser.add_argument("--skip-ingest", action="store_true", help="do not call the APIs")
    args = parser.parse_args()

    started = time.monotonic()
    if not args.skip_ingest:
        logger.info("1/3 Extract: bronze from %s to today", args.start)
        try:
            ingest(BRONZE_DIR, args.start, date.today())
        except FetchError as error:
            logger.error("Extraction failed: %s", error)
            return 1

    logger.info("2/3 Transform and test: dbt build")
    if not run_dbt():
        logger.error("dbt build failed: models or tests did not pass")
        return 1

    logger.info("3/3 Publish: static site")
    page = build_site(PROJECT_ROOT / "data" / "gridpulse.duckdb", PROJECT_ROOT / "site")
    logger.info("Done in %.0fs: %s", time.monotonic() - started, page)
    return 0


if __name__ == "__main__":
    sys.exit(main())
