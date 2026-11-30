/* TV4: dữ liệu khởi tạo cho phần meta mở rộng (chạy sau sql/17).
   Chạy lại được nhiều lần: mỗi INSERT có WHERE NOT EXISTS.
   Giá trị bám docs/report_outline.md mục 5.4 (R1-R5) và mục 1.5 (ngưỡng KPI).
   Danh mục cột (ds_table, ds_column) và data_mapping nạp ở script khác, sau khi TV2 chốt các bảng dw. */
USE NYCFlightsBI;
GO

/* ---------- Danh mục cho ds_* ---------- */
INSERT INTO meta.ds_data_store(data_store_name, description)
SELECT v.n, v.d FROM (VALUES
 ('Source', N'Năm tệp CSV nguồn (nyc_flights, nyc_weather, nyc_planes, nyc_airports, nyc_airlines)'),
 ('Stage',  N'Schema staging trong SQL Server, bản sao gần như nguyên gốc của CSV'),
 ('DDS',    N'Schema dw, kho dữ liệu đa chiều do dbt dựng'),
 ('Meta',   N'Schema meta, metadata ETL và audit'),
 ('Mining', N'Schema mining, kết quả data mining do Python ghi (không lẫn với dw)')
) v(n, d)
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_data_store t WHERE t.data_store_name = v.n);

INSERT INTO meta.ds_table_type(table_type, description)
SELECT v.n, v.d FROM (VALUES
 ('source',    N'Tệp nguồn'),
 ('stage',     N'Bảng staging'),
 ('dimension', N'Bảng chiều của kho dữ liệu'),
 ('fact',      N'Bảng sự kiện của kho dữ liệu'),
 ('meta',      N'Bảng metadata và audit'),
 ('result',    N'Bảng kết quả mô hình data mining')
) v(n, d)
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_table_type t WHERE t.table_type = v.n);

INSERT INTO meta.ds_column_type(column_type, description)
SELECT v.n, v.d FROM (VALUES
 ('surrogate key',        N'Khóa đại diện do kho dữ liệu sinh (INT hoặc hash)'),
 ('natural key',          N'Khóa tự nhiên lấy từ nguồn'),
 ('degenerate dimension', N'Mã giữ trên bảng fact, không có bảng chiều riêng (dest_code, tailnum)'),
 ('foreign key',          N'Khóa ngoại tới bảng chiều'),
 ('measure',              N'Số đo trên bảng fact'),
 ('attribute',            N'Thuộc tính mô tả'),
 ('audit',                N'Cột phục vụ audit (thời điểm nạp, mã lần chạy)')
) v(n, d)
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_column_type t WHERE t.column_type = v.n);
GO

/* ---------- event_type: thêm mã cho DQ và dbt (khóa từ 10 để không đụng 1-4 của TV1) ---------- */
INSERT INTO meta.event_type(event_type_key, event_code)
SELECT v.k, v.c FROM (VALUES
 (10, 'DQ_RULE_RUN'),
 (11, 'DQ_REJECT'),
 (12, 'DBT_MODEL'),
 (13, 'DBT_TEST')
) v(k, c)
WHERE NOT EXISTS (SELECT 1 FROM meta.event_type t WHERE t.event_type_key = v.k OR t.event_code = v.c);
GO

/* ---------- dq_rule: R1-R5 theo bảng 5.4 của outline ---------- */
-- Loại: E lỗi / W cảnh báo. Nhóm: I đầu vào / C đối chiếu chéo. Hành động: R từ chối / A cho qua.
-- Mức rủi ro là đề xuất. R1-R3, R5 áp cho nhiều bảng hoặc nhiều cột nên target_table để NULL (xem description).
INSERT INTO meta.dq_rule(rule_code, rule_name, description, rule_type, rule_category, risk_level,
                         [status], [action], target_table, target_column, threshold, valid_from)
SELECT v.rule_code, v.rule_name, v.description, v.rule_type, v.rule_category, v.risk_level,
       'A', v.[action], v.target_table, v.target_column, v.threshold, CONVERT(DATE, '20130101', 112)
FROM (VALUES
 ('R1', 'key_not_null',
  N'Cột thuộc khóa tự nhiên không được NULL; áp cho flights, weather, planes, airports, airlines',
  'E', 'I', 5, 'R', CAST(NULL AS VARCHAR(150)), CAST(NULL AS VARCHAR(128)), CAST(NULL AS VARCHAR(50))),
 ('R2', 'key_unique',
  N'Khóa không trùng: flights (bộ 7 cột), weather (origin, time_hour), planes, airports, airlines',
  'E', 'I', 5, 'R', NULL, NULL, NULL),
 ('R3', 'value_range',
  N'Phạm vi giá trị: tháng 1-12, ngày 1-31, giờ HHMM hợp lệ, độ ẩm không quá 100, hướng gió 0-360; áp cho flights và weather',
  'W', 'I', 2, 'A', NULL, NULL, NULL),
 ('R4', 'wind_speed_max',
  N'wind_speed vượt 200 dặm/giờ: từ chối dòng weather ở dbt và ghi vào meta.dq_reject (demo từ chối)',
  'E', 'I', 3, 'R', 'staging.weather', 'wind_speed', '200'),
 ('R5', 'missing_reference',
  N'Tham chiếu thiếu: tailnum thiếu hoặc không có trong planes, dest không có trong airports, chuyến không ghép được weather; áp cho flights (demo cảnh báo)',
  'W', 'C', 1, 'A', 'staging.flights', NULL, NULL)
) v(rule_code, rule_name, description, rule_type, rule_category, risk_level, [action], target_table, target_column, threshold)
WHERE NOT EXISTS (SELECT 1 FROM meta.dq_rule t
                  WHERE t.rule_code = v.rule_code AND t.valid_from = CONVERT(DATE, '20130101', 112));
GO

/* ---------- business_rule: tham số nghiệp vụ (docs/report_outline.md mục 1.5) ---------- */
INSERT INTO meta.business_rule(rule_name, rule_value, description, valid_from)
SELECT v.n, v.val, v.d, CONVERT(DATE, '20130101', 112) FROM (VALUES
 ('late_threshold_min',        '15',   N'Chuyến trễ khi arr_delay từ ngưỡng này trở lên (phút)'),
 ('min_flights_per_group',     '500',  N'Số chuyến tối thiểu của một nhóm để đưa vào so sánh'),
 ('anomaly_cancel_rate_pct',   '10',   N'Ngày bất thường khi tỷ lệ hủy từ ngưỡng này trở lên (%)'),
 ('anomaly_ontime_rate_pct',   '50',   N'Ngày bất thường khi tỷ lệ đúng giờ thấp hơn ngưỡng này (%)'),
 ('rain_precip_gt',            '0',    N'Có mưa khi precip lớn hơn ngưỡng này (inch)'),
 ('low_visib_max_mi',          '3',    N'Tầm nhìn thấp khi visib không quá ngưỡng này (dặm)'),
 ('strong_wind_min_mph',       '20.7', N'Gió mạnh khi wind_speed từ ngưỡng này trở lên (dặm/giờ)'),
 ('plane_age_young_max_years', '5',    N'Nhóm tuổi máy bay "mới": tuổi nhỏ hơn ngưỡng này (năm)'),
 ('plane_age_old_min_years',   '15',   N'Nhóm tuổi máy bay "cũ": tuổi từ ngưỡng này trở lên (năm); giữa hai ngưỡng là nhóm trung bình')
) v(n, val, d)
WHERE NOT EXISTS (SELECT 1 FROM meta.business_rule t
                  WHERE t.rule_name = v.n AND t.valid_from = CONVERT(DATE, '20130101', 112));
GO

SELECT rule_key, rule_code, rule_name, rule_type, rule_category, risk_level, [status], [action],
       target_table, target_column, threshold, valid_from, valid_to
FROM meta.dq_rule ORDER BY rule_code;
SELECT business_rule_key, rule_name, rule_value, valid_from, valid_to FROM meta.business_rule ORDER BY business_rule_key;
SELECT * FROM meta.event_type ORDER BY event_type_key;
