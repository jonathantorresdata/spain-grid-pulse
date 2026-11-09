-- Average price by hour of the day, per year and season: the shape of a typical day.
SELECT
    year(price_date) AS year,
    season,
    hour_of_day,
    avg(spot_eur_mwh) AS spot_avg_eur_mwh,
    avg(pvpc_eur_mwh) AS pvpc_avg_eur_mwh,
    avg(CASE WHEN is_free_or_negative THEN 1 ELSE 0 END) AS share_free_or_negative,
    count(*) AS hours
FROM {{ ref('fct_prices_hourly') }}
GROUP BY ALL
