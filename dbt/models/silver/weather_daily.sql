-- One row per day and place.
SELECT
    weather_date,
    place,
    temperature_mean_c,
    wind_speed_max_kmh,
    solar_radiation_mj_m2,
    precipitation_mm
FROM {{ ref('stg_weather_daily') }}
WHERE temperature_mean_c IS NOT NULL
