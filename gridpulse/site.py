"""Build the public static site (site/index.html) from the gold tables.

The page is a single HTML file: the data is embedded as JSON and drawn with Chart.js,
so it can be served by GitHub Pages with no backend.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb

REPO_URL = "https://github.com/jonathantorresdata/spain-grid-pulse"


def _rows(con: duckdb.DuckDBPyConnection, sql: str) -> list[dict]:
    cursor = con.execute(sql)
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def collect(db_path: Path) -> dict:
    """Query everything the page shows."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        # The wholesale (spot) price for tomorrow is published before the retail PVPC price.
        # The page is about the retail price, so it shows the latest day that already has it.
        last_day = con.execute(
            "SELECT max(price_date) FROM gold.fct_prices_hourly WHERE pvpc_eur_mwh IS NOT NULL"
        ).fetchone()[0]
        next_day = _rows(con, f"""
            SELECT hour_of_day AS hour, round(pvpc_eur_mwh / 1000, 4) AS pvpc_eur_kwh, round(spot_eur_mwh, 2) AS spot
            FROM gold.fct_prices_hourly WHERE price_date = DATE '{last_day}' ORDER BY hour_utc""")
        profile_year = con.execute("""
            SELECT max(year) FROM (SELECT year FROM gold.agg_hourly_profile GROUP BY year HAVING sum(hours) >= 8000)""").fetchone()[0]
        profile = _rows(con, f"""
            SELECT season, hour_of_day AS hour, round(spot_avg_eur_mwh, 1) AS spot
            FROM gold.agg_hourly_profile WHERE year = {profile_year} ORDER BY season, hour_of_day""")
        monthly = _rows(con, """
            SELECT year_month AS month, round(avg(spot_avg_eur_mwh), 1) AS spot,
                   round(100 * avg(renewable_share), 1) AS renewable_pct,
                   sum(hours_free_or_negative) AS free_hours
            FROM gold.fct_energy_daily WHERE spot_avg_eur_mwh IS NOT NULL
            GROUP BY year_month ORDER BY year_month""")
        daily = _rows(con, """
            SELECT strftime(date_day, '%Y-%m-%d') AS day, round(100 * renewable_share, 1) AS renewable_pct,
                   round(spot_avg_eur_mwh, 1) AS spot
            FROM gold.fct_energy_daily
            WHERE renewable_share IS NOT NULL AND spot_avg_eur_mwh IS NOT NULL ORDER BY date_day""")
        corr = con.execute("""
            SELECT round(corr(renewable_share, spot_avg_eur_mwh), 2),
                   round(corr(wind_speed_max_kmh, spot_avg_eur_mwh), 2)
            FROM gold.fct_energy_daily""").fetchone()
        green = con.execute("""
            SELECT round(avg(spot_avg_eur_mwh) FILTER (WHERE renewable_share >= 0.6), 1),
                   round(avg(spot_avg_eur_mwh) FILTER (WHERE renewable_share < 0.4), 1)
            FROM gold.fct_energy_daily""").fetchone()
        last30 = con.execute(f"""
            SELECT round(avg(spot_avg_eur_mwh), 1), round(100 * avg(renewable_share), 1)
            FROM gold.fct_energy_daily
            WHERE date_day > DATE '{last_day}' - INTERVAL 30 DAY AND date_day <= DATE '{last_day}'""").fetchone()
        year_ago = con.execute(f"""
            SELECT round(avg(spot_avg_eur_mwh), 1) FROM gold.fct_energy_daily
            WHERE date_day > DATE '{last_day}' - INTERVAL 395 DAY AND date_day <= DATE '{last_day}' - INTERVAL 365 DAY""").fetchone()[0]
        free_this_year = con.execute(f"""
            SELECT count(*) FROM gold.fct_prices_hourly
            WHERE is_free_or_negative AND year(price_date) = year(DATE '{last_day}')""").fetchone()[0]
        coverage = con.execute("SELECT min(price_date), max(price_date), count(*) FROM gold.fct_prices_hourly").fetchone()

    return {
        "day": str(last_day), "next_day": next_day, "profile_year": profile_year, "profile": profile,
        "monthly": monthly, "daily": daily, "corr_renewables": corr[0], "corr_wind": corr[1],
        "spot_green": green[0], "spot_brown": green[1], "spot_30d": last30[0], "renewable_30d": last30[1],
        "spot_year_ago": year_ago, "free_hours_year": free_this_year,
        "coverage": {"from": str(coverage[0]), "to": str(coverage[1]), "hours": coverage[2]},
        "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def build_site(db_path: Path, out_dir: Path) -> Path:
    data = collect(db_path)
    template = (Path(__file__).parent / "site_template.html").read_text()
    html = template.replace("__DATA__", json.dumps(data, default=str)).replace("__REPO__", REPO_URL)
    out_dir.mkdir(parents=True, exist_ok=True)
    page = out_dir / "index.html"
    page.write_text(html)
    return page
