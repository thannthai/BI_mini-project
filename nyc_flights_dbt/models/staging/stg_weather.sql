
SELECT
    origin,
    time_hour AS time_hour_utc,

    year AS obs_year,
    month AS obs_month,
    day AS obs_day,
    hour AS obs_hour,

    temp AS temp_f,
    dewp AS dewp_f,
    humid AS humid_pct,

    wind_dir AS wind_dir_deg,
    wind_speed AS wind_speed_mph,

    precip AS precip_in,
    pressure AS pressure_mb,
    visib AS visib_mi,

    CASE
        WHEN precip > 0 THEN 1
        ELSE 0
    END AS is_raining,

    CASE
        WHEN visib <= 3 THEN 1
        ELSE 0
    END AS is_low_visibility,

    CASE
        WHEN wind_speed >= 20.7 THEN 1
        ELSE 0
    END AS is_strong_wind

FROM {{ source('nyc_staging', 'weather') }}

-- Ngưỡng làm sạch loại một quan sát EWR 1048,36 mph trong bộ dữ liệu 2013.
WHERE wind_speed IS NULL
   OR wind_speed <= 200
