-- One row per day: national electricity demand.
SELECT
    CAST(timezone('Europe/Madrid', timezone('UTC', observed_at_utc)) AS DATE) AS demand_date,
    value AS demand_mwh
FROM {{ ref('stg_ree_series') }}
WHERE dataset = 'demand'
  AND series_name = 'Demanda'
