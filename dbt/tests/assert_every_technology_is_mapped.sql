-- A new technology in the REE feed would otherwise be dropped silently by the inner join
-- in generation_daily. Add it to seeds/technologies.csv when this test fails.
SELECT DISTINCT series_name
FROM {{ ref('stg_ree_series') }}
WHERE dataset = 'generation'
  AND series_name NOT IN ('Generación total')
  AND series_name NOT IN (SELECT technology_es FROM {{ ref('technologies') }})
