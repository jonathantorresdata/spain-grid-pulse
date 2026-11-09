-- One row per hour (UTC key, so the extra hour of the October clock change is kept).
-- The spot market moved to 15-minute prices in October 2025; they are averaged to the hour.
WITH series AS (
    SELECT
        date_trunc('hour', observed_at_utc) AS hour_utc,
        series_name,
        value,
        _source_file
    FROM {{ ref('stg_ree_series') }}
    WHERE dataset = 'prices'
),

hourly AS (
    SELECT
        hour_utc,
        avg(value) FILTER (WHERE series_name = 'PVPC') AS pvpc_eur_mwh,
        avg(value) FILTER (WHERE series_name = 'Precio mercado spot') AS spot_eur_mwh,
        count(*) FILTER (WHERE series_name = 'Precio mercado spot') AS spot_intervals,
        max(_source_file) AS _source_file
    FROM series
    GROUP BY hour_utc
)

SELECT
    hour_utc,
    timezone('Europe/Madrid', timezone('UTC', hour_utc)) AS hour_local,
    CAST(timezone('Europe/Madrid', timezone('UTC', hour_utc)) AS DATE) AS price_date,
    hour(timezone('Europe/Madrid', timezone('UTC', hour_utc))) AS hour_of_day,
    pvpc_eur_mwh,
    spot_eur_mwh,
    spot_intervals,
    _source_file
FROM hourly
