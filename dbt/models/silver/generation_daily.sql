-- One row per day and technology. The "Generación total" series is a sum of the
-- others, so it is dropped here and recomputed downstream when needed.
SELECT
    CAST(timezone('Europe/Madrid', timezone('UTC', s.observed_at_utc)) AS DATE) AS generation_date,
    t.technology,
    t.family,
    t.is_renewable,
    s.value AS generation_mwh
FROM {{ ref('stg_ree_series') }} AS s
INNER JOIN {{ ref('technologies') }} AS t
    ON s.series_name = t.technology_es
WHERE s.dataset = 'generation'
