SELECT origin, time_hour_utc, COUNT_BIG(*) AS row_count
FROM {{ ref('dim_weather') }}
WHERE weather_key <> -1
GROUP BY origin, time_hour_utc
HAVING COUNT_BIG(*) > 1 OR origin IS NULL OR time_hour_utc IS NULL
