/* TV4: nạp metadata ánh xạ (mục 5.6, bài giảng slide 91-94) vào meta.data_mapping: cột đích lấy từ cột nguồn nào.
   Các dòng nối thành chuỗi CSV -> staging -> dw. Chỉ là TÀI LIỆU để truy vết nguồn gốc số liệu; SSIS và dbt không đọc.
   - Phần 1 (tệp này): CSV -> staging. Cùng tên cột; ngoại lệ duy nhất là planes: cột year của CSV đổi thành manufacture_year
     ở staging (tránh trùng nghĩa với flights.year, Mục 2.4 báo cáo).
   - Phần 2: staging -> dw CHƯA làm. Tên cột và phép biến đổi của dw đang được TV2 căn chỉnh theo Chương 4 bản mới
     (bỏ cờ trạng thái, thêm thành viên suy ra...), nên chỉ viết sau khi TV2 xong và xác nhận (xem docs/phan_cong.md).
   - Cần chạy sql/19 trước (nạp ds_table và ds_column). Chạy lại được nhiều lần: dòng đã có thì bỏ qua. */
USE NYCFlightsBI;
GO
SET NOCOUNT ON;

IF NOT EXISTS (SELECT 1 FROM meta.ds_table WHERE table_name = 'staging.flights')
    RAISERROR (N'Chưa có ds_table/ds_column: chạy sql/19_meta_populate_structure.sql trước.', 16, 1);
ELSE
BEGIN
    INSERT INTO meta.data_mapping (column_key, source_column_key, transformation)
    SELECT tgt.column_key, src.column_key,
           CASE WHEN m.stg = 'planes' AND tgt.column_name = 'manufacture_year'
                THEN N'Đổi tên cột year thành manufacture_year; chữ NA đổi thành NULL, ép kiểu'
                ELSE N'Chữ NA đổi thành NULL, ép kiểu khi nạp (SSIS)' END
    FROM (VALUES ('nyc_flights.csv', 'flights'), ('nyc_weather.csv', 'weather'), ('nyc_planes.csv', 'planes'),
                 ('nyc_airports.csv', 'airports'), ('nyc_airlines.csv', 'airlines')) AS m(csv, stg)
    JOIN meta.ds_table  stg_t ON stg_t.table_name = 'staging.' + m.stg
    JOIN meta.ds_column tgt   ON tgt.table_key = stg_t.table_key
    JOIN meta.ds_table  csv_t ON csv_t.table_name = m.csv
    JOIN meta.ds_column src   ON src.table_key = csv_t.table_key
                             AND src.column_name = CASE WHEN m.stg = 'planes' AND tgt.column_name = 'manufacture_year' THEN 'year' ELSE tgt.column_name END
    WHERE NOT EXISTS (SELECT 1 FROM meta.data_mapping e WHERE e.column_key = tgt.column_key AND e.source_column_key = src.column_key);

    -- Kết quả: số dòng ánh xạ theo bảng đích (kỳ vọng 19, 15, 9, 8, 2 = 53 dòng)
    SELECT t.table_name AS bang_dich, COUNT(*) AS so_dong_anh_xa
    FROM meta.data_mapping dm
    JOIN meta.ds_column c ON c.column_key = dm.column_key
    JOIN meta.ds_table t ON t.table_key = c.table_key
    GROUP BY t.table_name ORDER BY t.table_name;

    -- Kiểm tra cột của năm đích CSV. Bảng đệm Incremental có thể có trong danh mục.
    SELECT t.table_name, c.column_name AS cot_chua_co_anh_xa
    FROM meta.ds_column c JOIN meta.ds_table t ON t.table_key = c.table_key
    WHERE t.table_name IN ('staging.airlines', 'staging.airports', 'staging.planes',
                           'staging.weather', 'staging.flights')
      AND NOT EXISTS (SELECT 1 FROM meta.data_mapping dm WHERE dm.column_key = c.column_key);
END
GO
