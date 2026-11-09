-- One row per calendar day covered by the data, with the attributes used to slice it.
WITH bounds AS (
    SELECT min(price_date) AS first_day, max(price_date) AS last_day FROM {{ ref('prices_hourly') }}
)

SELECT
    CAST(day AS DATE) AS date_day,
    year(day) AS year,
    month(day) AS month,
    strftime(day, '%Y-%m') AS year_month,
    isodow(day) AS day_of_week,
    isodow(day) >= 6 AS is_weekend,
    CASE
        WHEN month(day) IN (12, 1, 2) THEN 'Winter'
        WHEN month(day) IN (3, 4, 5) THEN 'Spring'
        WHEN month(day) IN (6, 7, 8) THEN 'Summer'
        ELSE 'Autumn'
    END AS season
FROM bounds, range(bounds.first_day, bounds.last_day + INTERVAL 1 DAY, INTERVAL 1 DAY) AS t(day)
