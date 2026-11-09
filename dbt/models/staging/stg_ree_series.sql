-- Flatten the REE JSON documents: one row per (dataset, series, timestamp).
-- The dataset name is the bronze folder; _source_file keeps the lineage.
WITH documents AS (
    SELECT
        regexp_extract(filename, '/([a-z_]+)/[0-9]{4}-[0-9]{2}\.json$', 1) AS dataset,
        filename AS _source_file,
        unnest(included) AS series
    FROM read_json(
        [
            '{{ var("bronze_dir") }}/prices/*.json',
            '{{ var("bronze_dir") }}/generation/*.json',
            '{{ var("bronze_dir") }}/demand/*.json'
        ],
        filename = true,
        union_by_name = true,
        maximum_object_size = 100000000
    )
)

SELECT
    d.dataset,
    d.series.attributes.title AS series_name,
    v.datetime AS observed_at_utc,
    v.value,
    v.percentage AS share,
    d._source_file
FROM documents AS d,
    unnest(d.series.attributes."values") AS t(v)
WHERE v.value IS NOT NULL
