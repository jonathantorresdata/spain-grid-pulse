"""Extract raw data from the REE and Open-Meteo APIs into the bronze layer.

Every API response is stored as-is, one JSON file per source and calendar month:

    data/bronze/<source>/<YYYY-MM>.json            (REE datasets)
    data/bronze/weather/<place>/<YYYY-MM>.json     (Open-Meteo)

Runs are incremental and idempotent: a month that is already complete is never
requested again, while the current month and the previous one are always
refreshed, because both APIs correct recent values for a few days.
"""

import json
import logging
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from gridpulse.http import get_json
from gridpulse.sources import (
    OPEN_METEO_BASE_URL,
    REE_BASE_URL,
    REE_DATASETS,
    WEATHER_DAILY_VARIABLES,
    WEATHER_POINTS,
    ReeDataset,
    WeatherPoint,
)

logger = logging.getLogger(__name__)

REFRESH_MONTHS = 2
# Open-Meteo's archive lags real time by about five days.
WEATHER_LAG_DAYS = 5


@dataclass(frozen=True)
class Month:
    year: int
    month: int

    @property
    def key(self) -> str:
        return f"{self.year:04d}-{self.month:02d}"

    @property
    def first_day(self) -> date:
        return date(self.year, self.month, 1)

    @property
    def last_day(self) -> date:
        return self.next().first_day - timedelta(days=1)

    def next(self) -> "Month":
        return Month(self.year + self.month // 12, self.month % 12 + 1)

    @classmethod
    def of(cls, day: date) -> "Month":
        return cls(day.year, day.month)


def months_between(start: date, end: date) -> list[Month]:
    """Every calendar month touched by the range [start, end]."""
    months, current = [], Month.of(start)
    while current.first_day <= end:
        months.append(current)
        current = current.next()
    return months


def months_to_fetch(folder: Path, start: date, end: date) -> list[Month]:
    """Months missing from bronze, plus the most recent ones, which are always refreshed."""
    all_months = months_between(start, end)
    recent = set(all_months[-REFRESH_MONTHS:])
    return [m for m in all_months if m in recent or not (folder / f"{m.key}.json").exists()]


def write_json(path: Path, payload: dict) -> None:
    """Write atomically: a crash halfway never leaves a truncated file in bronze."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False))
    tmp.replace(path)


def fetch_ree_month(dataset: ReeDataset, month: Month, until: date) -> dict:
    last = min(month.last_day, until)
    params = {
        "start_date": f"{month.first_day.isoformat()}T00:00",
        "end_date": f"{last.isoformat()}T23:59",
        "time_trunc": dataset.time_trunc,
    }
    return get_json(f"{REE_BASE_URL}/{dataset.path}", params)


def fetch_weather_month(point: WeatherPoint, month: Month, until: date) -> dict:
    params = {
        "latitude": point.latitude,
        "longitude": point.longitude,
        "start_date": month.first_day.isoformat(),
        "end_date": min(month.last_day, until).isoformat(),
        "daily": ",".join(WEATHER_DAILY_VARIABLES),
        "timezone": "Europe/Madrid",
    }
    return get_json(OPEN_METEO_BASE_URL, params)


def source_names() -> list[str]:
    """Every source the extractor knows, e.g. "prices" or "weather/madrid"."""
    return [d.name for d in REE_DATASETS] + [f"weather/{p.name}" for p in WEATHER_POINTS]


def ingest_source(bronze_dir: Path, name: str, start: date, today: date) -> int:
    """Bring one source up to date in bronze and return how many monthly files it wrote."""
    if name.startswith("weather/"):
        point = next(p for p in WEATHER_POINTS if f"weather/{p.name}" == name)
        until = today - timedelta(days=WEATHER_LAG_DAYS)
        folder = bronze_dir / name
        months = months_to_fetch(folder, start, until)
        for month in months:
            write_json(folder / f"{month.key}.json", fetch_weather_month(point, month, until))
    else:
        dataset = next(d for d in REE_DATASETS if d.name == name)
        # Day-ahead prices for tomorrow are published around 20:30, so prices go one day further.
        until = today + timedelta(days=1) if name == "prices" else today
        folder = bronze_dir / name
        months = months_to_fetch(folder, start, until)
        for month in months:
            write_json(folder / f"{month.key}.json", fetch_ree_month(dataset, month, until))
    logger.info("  %-18s %3d month(s) written", name, len(months))
    return len(months)


def ingest(bronze_dir: Path, start: date, today: date) -> dict[str, int]:
    """Bring every source up to date and return how many files each one wrote."""
    return {name: ingest_source(bronze_dir, name, start, today) for name in source_names()}
