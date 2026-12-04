SELECT 'row_counts' AS violation
FROM {{ ref('mart_day_features') }}
HAVING COUNT(*) <> (SELECT COUNT(DISTINCT date_key) FROM {{ ref('fact_flight') }})
    OR COALESCE(SUM(flights), 0) <> (SELECT COUNT(*) FROM {{ ref('fact_flight') }})

UNION ALL

SELECT 'invalid_daily_features'
FROM {{ ref('mart_day_features') }}
WHERE flights < 1 OR cancel_rate NOT BETWEEN 0 AND 1
   OR late_rate NOT BETWEEN 0 AND 1 OR rain_share NOT BETWEEN 0 AND 1
   OR (has_weather = 0 AND (rain_share IS NOT NULL OR visib_mean IS NOT NULL OR wind_mean IS NOT NULL))

{% if var('full_2013', false) %}
UNION ALL

SELECT 'days_without_weather'
FROM {{ ref('mart_day_features') }}
WHERE has_weather = 0
HAVING COUNT(*) <> 1 OR MIN(full_date) <> CONVERT(DATE, '20131231', 112)
{% endif %}
