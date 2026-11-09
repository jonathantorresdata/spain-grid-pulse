-- Grain: one row per hour. PVPC is the regulated retail price; spot is the wholesale market.
SELECT
    p.hour_utc,
    p.hour_local,
    p.price_date,
    p.hour_of_day,
    d.day_of_week,
    d.is_weekend,
    d.season,
    p.pvpc_eur_mwh,
    p.spot_eur_mwh,
    p.spot_eur_mwh <= 0 AS is_free_or_negative
FROM {{ ref('prices_hourly') }} AS p
LEFT JOIN {{ ref('dim_date') }} AS d
    ON p.price_date = d.date_day
