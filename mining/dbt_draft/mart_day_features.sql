{#
  BẢN NHÁP cho TV2 (TV4 viết logic; TV2 đưa vào dự án dbt và review).
  Đặt vào: nyc_flights_dbt/models/marts/mining/mart_day_features.sql (hoặc chỗ khác theo quy ước của TV2).
  Xem giải thích: mining/dbt_draft/README.md và docs/phan_cong.md (mục TV2).

  Mục đích: bảng đặc trưng theo ngày cho data mining (Q9). MỘT DÒNG MỘT NGÀY (365 dòng).
  Python (mining/day_clusters.py) đọc bảng này để phân cụm các ngày.

  Chỉ dùng các cột của dw không đổi giữa bản cũ và bản mới của Chương 4:
    fact_flight: date_key, flight_status_key
    dim_flight_status: flight_status_key, status_code ('on_time', 'late', 'departed_no_arrival', 'cancelled')
    dim_date: date_key, full_date
    dim_weather: weather_key, obs_year, obs_month, obs_day, precip_in, visib_mi, wind_speed_mph
  (không dùng cờ is_late/is_cancelled hay flight_count ở fact, vì các cột đó sắp bị bỏ theo Chương 4 bản mới;
   không dùng has_arrival_data của dim_flight_status vì tên cột đang đổi).

  Định nghĩa (khớp Mục 1.5 báo cáo):
    cancel_rate = số chuyến cancelled / TẤT CẢ chuyến trong ngày
    late_rate   = số chuyến late / số chuyến CÓ arr_delay (late + on_time)
    thời tiết   = trung bình các giờ quan trắc của ngày giờ New York (obs_year/obs_month/obs_day là giờ New York)
  Ngày 31/12 không có dòng thời tiết nào, nên 3 cột thời tiết của ngày đó là NULL (has_weather = 0).
  Dòng thời tiết bị từ chối ở staging (wind_speed > 200, quy tắc R4) không có trong dw nên tự nhiên không tính.
  Dòng Unknown của dim_weather (weather_key = -1, ngày NULL) bị loại.
#}

WITH flights_by_day AS (
    SELECT
        d.full_date,
        COUNT(*) AS flights,
        SUM(CASE WHEN s.status_code = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_flights,
        SUM(CASE WHEN s.status_code = 'late' THEN 1 ELSE 0 END) AS late_flights,
        SUM(CASE WHEN s.status_code IN ('late', 'on_time') THEN 1 ELSE 0 END) AS flights_with_arrival
    FROM {{ ref('fact_flight') }} AS f
    INNER JOIN {{ ref('dim_date') }} AS d
        ON d.date_key = f.date_key
    INNER JOIN {{ ref('dim_flight_status') }} AS s
        ON s.flight_status_key = f.flight_status_key
    GROUP BY d.full_date
),

weather_by_day AS (
    SELECT
        DATEFROMPARTS(w.obs_year, w.obs_month, w.obs_day) AS full_date,
        -- tỷ lệ giờ có mưa; giờ thiếu precip_in (NULL) không tính vào mẫu số (AVG bỏ qua NULL)
        AVG(CASE
                WHEN w.precip_in IS NULL THEN NULL
                WHEN w.precip_in > 0 THEN CAST(1 AS FLOAT)
                ELSE CAST(0 AS FLOAT)
            END) AS rain_share,
        AVG(w.visib_mi) AS visib_mean,
        AVG(w.wind_speed_mph) AS wind_mean
    FROM {{ ref('dim_weather') }} AS w
    WHERE w.weather_key <> -1
    GROUP BY DATEFROMPARTS(w.obs_year, w.obs_month, w.obs_day)
)

SELECT
    f.full_date,
    f.flights,
    CAST(f.cancelled_flights AS FLOAT) / f.flights AS cancel_rate,
    CAST(f.late_flights AS FLOAT) / NULLIF(f.flights_with_arrival, 0) AS late_rate,
    w.rain_share,
    w.visib_mean,
    w.wind_mean,
    CAST(CASE WHEN w.full_date IS NULL THEN 0 ELSE 1 END AS BIT) AS has_weather
FROM flights_by_day AS f
LEFT JOIN weather_by_day AS w
    ON w.full_date = f.full_date
