-- Every past day has 23, 24 or 25 hourly prices (clock changes); a gap means a broken load.
SELECT price_date, count(*) AS hours
FROM {{ ref('prices_hourly') }}
WHERE price_date < current_date
GROUP BY price_date
HAVING count(*) NOT BETWEEN 23 AND 25
