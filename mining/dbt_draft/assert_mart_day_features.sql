{#
  BẢN NHÁP cho TV2. Đặt vào nyc_flights_dbt/tests/assert_mart_day_features.sql.
  Test singular của dbt: trả về dòng nào thì test FAIL (không có dòng nào là đạt).
  Kiểm tra: đủ 365 ngày; tổng chuyến bằng fact_flight; các tỷ lệ nằm trong [0, 1]; ngày không có thời tiết đúng 1 (31/12).
#}

SELECT 'tong_so_ngay_khac_365' AS loi, COUNT(*) AS gia_tri
FROM {{ ref('mart_day_features') }}
HAVING COUNT(*) <> 365

UNION ALL

SELECT 'tong_chuyen_khac_fact_flight', SUM(flights)
FROM {{ ref('mart_day_features') }}
HAVING SUM(flights) <> (SELECT COUNT(*) FROM {{ ref('fact_flight') }})

UNION ALL

SELECT 'ti_le_ngoai_khoang_0_1', COUNT(*)
FROM {{ ref('mart_day_features') }}
WHERE cancel_rate NOT BETWEEN 0 AND 1
   OR late_rate NOT BETWEEN 0 AND 1
   OR rain_share NOT BETWEEN 0 AND 1
HAVING COUNT(*) > 0

UNION ALL

SELECT 'so_ngay_thieu_thoi_tiet_khac_1', COUNT(*)
FROM {{ ref('mart_day_features') }}
WHERE has_weather = 0
HAVING COUNT(*) <> 1
