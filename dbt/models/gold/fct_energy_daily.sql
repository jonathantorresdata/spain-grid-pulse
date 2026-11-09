-- Grain: one row per day. Prices, generation mix, demand and weather side by side, so
-- questions such as "do windy days make electricity cheaper?" need no joins.
-- Each source is aggregated to one row per day BEFORE joining, to avoid multiplying rows.
WITH prices AS (
    SELECT
        price_date,
        avg(spot_eur_mwh) AS spot_avg_eur_mwh,
        min(spot_eur_mwh) AS spot_min_eur_mwh,
        max(spot_eur_mwh) AS spot_max_eur_mwh,
        avg(pvpc_eur_mwh) AS pvpc_avg_eur_mwh,
        count(*) FILTER (WHERE spot_eur_mwh <= 0) AS hours_free_or_negative
    FROM {{ ref('prices_hourly') }}
    GROUP BY price_date
),

generation AS (
    SELECT
        generation_date,
        sum(generation_mwh) AS generation_mwh,
        sum(generation_mwh) FILTER (WHERE is_renewable) AS renewable_mwh,
        sum(generation_mwh) FILTER (WHERE family = 'Wind') AS wind_mwh,
        sum(generation_mwh) FILTER (WHERE family = 'Solar') AS solar_mwh,
        sum(generation_mwh) FILTER (WHERE family = 'Gas') AS gas_mwh
    FROM {{ ref('generation_daily') }}
    GROUP BY generation_date
),

weather AS (
    SELECT
        weather_date,
        avg(wind_speed_max_kmh) FILTER (WHERE place IN ('zaragoza', 'lugo')) AS wind_speed_max_kmh,
        avg(solar_radiation_mj_m2) FILTER (WHERE place IN ('sevilla', 'madrid')) AS solar_radiation_mj_m2,
        avg(temperature_mean_c) FILTER (WHERE place = 'madrid') AS madrid_temperature_c
    FROM {{ ref('weather_daily') }}
    GROUP BY weather_date
)

SELECT
    d.date_day,
    d.year_month,
    d.season,
    d.is_weekend,
    p.spot_avg_eur_mwh,
    p.spot_min_eur_mwh,
    p.spot_max_eur_mwh,
    p.pvpc_avg_eur_mwh,
    p.hours_free_or_negative,
    dem.demand_mwh,
    g.generation_mwh,
    g.renewable_mwh / g.generation_mwh AS renewable_share,
    g.wind_mwh / g.generation_mwh AS wind_share,
    g.solar_mwh / g.generation_mwh AS solar_share,
    g.gas_mwh / g.generation_mwh AS gas_share,
    w.wind_speed_max_kmh,
    w.solar_radiation_mj_m2,
    w.madrid_temperature_c
FROM {{ ref('dim_date') }} AS d
LEFT JOIN prices AS p ON d.date_day = p.price_date
LEFT JOIN generation AS g ON d.date_day = g.generation_date
LEFT JOIN {{ ref('demand_daily') }} AS dem ON d.date_day = dem.demand_date
LEFT JOIN weather AS w ON d.date_day = w.weather_date
