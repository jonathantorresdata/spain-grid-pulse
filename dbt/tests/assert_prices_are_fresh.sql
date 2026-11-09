-- The daily run must keep prices up to date; stale data means the extraction is broken.
SELECT max(price_date) AS last_price_date
FROM {{ ref('prices_hourly') }}
HAVING max(price_date) < current_date - {{ var('max_staleness_days') }}
