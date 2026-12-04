{{ config(
    pre_hook="{{ begin_dimension_key_check(['weather_key', 'origin', 'time_hour_utc']) }}",
    post_hook="{{ finish_dimension_key_check(['weather_key', 'origin', 'time_hour_utc']) }}"
) }}

WITH source_data AS (
    SELECT *
    FROM {{ ref('stg_weather') }}
),

numbered AS (
    SELECT
        CAST(
            ROW_NUMBER() OVER (
                ORDER BY time_hour_utc, origin
            )
            AS INT
        ) AS weather_key,

        origin,
        time_hour_utc,

        obs_year,
        obs_month,
        obs_day,
        obs_hour,

        temp_f,
        dewp_f,
        humid_pct,

        wind_dir_deg,
        wind_speed_mph,

        precip_in,
        pressure_mb,
        visib_mi,

        CAST(is_raining AS BIT) AS is_raining,
        CAST(is_low_visibility AS BIT)
            AS is_low_visibility,
        CAST(is_strong_wind AS BIT)
            AS is_strong_wind

    FROM source_data
),

unknown_row AS (
    SELECT
        CAST(-1 AS INT) AS weather_key,
        CAST('UNK' AS VARCHAR(3)) AS origin,
        CAST(NULL AS DATETIME2(0)) AS time_hour_utc,

        CAST(NULL AS SMALLINT) AS obs_year,
        CAST(NULL AS TINYINT) AS obs_month,
        CAST(NULL AS TINYINT) AS obs_day,
        CAST(NULL AS TINYINT) AS obs_hour,

        CAST(NULL AS FLOAT) AS temp_f,
        CAST(NULL AS FLOAT) AS dewp_f,
        CAST(NULL AS FLOAT) AS humid_pct,

        CAST(NULL AS SMALLINT) AS wind_dir_deg,
        CAST(NULL AS FLOAT) AS wind_speed_mph,

        CAST(NULL AS FLOAT) AS precip_in,
        CAST(NULL AS FLOAT) AS pressure_mb,
        CAST(NULL AS FLOAT) AS visib_mi,

        CAST(0 AS BIT) AS is_raining,
        CAST(0 AS BIT) AS is_low_visibility,
        CAST(0 AS BIT) AS is_strong_wind
)

SELECT *
FROM numbered

UNION ALL

SELECT *
FROM unknown_row
