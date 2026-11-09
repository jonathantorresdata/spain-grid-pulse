-- Open-Meteo returns one array per variable; unnesting them together keeps each day aligned.
WITH documents AS (
    SELECT
        regexp_extract(filename, '/weather/([a-z_]+)/', 1) AS place,
        filename AS _source_file,
        daily
    FROM read_json('{{ var("bronze_dir") }}/weather/*/*.json', filename = true, union_by_name = true)
)

SELECT
    place,
    CAST(unnest(daily.time) AS DATE) AS weather_date,
    unnest(daily.temperature_2m_mean) AS temperature_mean_c,
    unnest(daily.wind_speed_10m_max) AS wind_speed_max_kmh,
    unnest(daily.shortwave_radiation_sum) AS solar_radiation_mj_m2,
    unnest(daily.precipitation_sum) AS precipitation_mm,
    _source_file
FROM documents
