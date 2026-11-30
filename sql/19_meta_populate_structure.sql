/* TV4: nạp metadata cấu trúc (mục 5.6, bài giảng slide 95-98) vào meta.ds_table và meta.ds_column.
   "Từ điển dữ liệu" của hệ thống: có những bảng nào, mỗi bảng có cột nào (kiểu, khóa chính, khóa ngoại, loại cột).
   Chỉ là TÀI LIỆU: SSIS và dbt không đọc các bảng này.
   - Lấy tự động từ danh mục hệ thống của SQL Server cho 4 schema: staging, dw, meta, mining.
     Riêng 5 tệp CSV nguồn (schema 'source') không có trong SQL Server nên liệt kê cố định bên dưới (tiêu đề cột của các tệp .csv trong thư mục data).
   - Chạy lại được nhiều lần (idempotent): bảng/cột mới thì thêm, đã có thì cập nhật kiểu và khóa; KHÔNG xóa gì
     (cột bị bỏ khỏi dw, ví dụ sau khi TV2 căn chỉnh theo Chương 4, vẫn nằm lại trong ds_column; xem truy vấn kiểm tra ở cuối).
     Nên chạy lại sau mỗi lần dbt đổi cấu trúc dw.
   - Quy ước đặt tên database: schema staging, dw, meta, mining cùng nằm trong một database NYCFlightsBI.
     Nếu máy bạn để staging hoặc dw ở database khác (ví dụ NYCFlightsBI_dw), SỬA HAI DÒNG @stage_db và @dw_db bên dưới.
   - dw dựng bằng dbt nên thường KHÔNG có ràng buộc khóa chính/khóa ngoại trong SQL Server. Vì vậy is_pk và is_fk của dw được SUY RA theo quy ước:
     cột đầu tiên của bảng dw là khóa chính (khóa đại diện); trong fact_*, cột kết thúc bằng _key (không phải khóa chính) là khóa ngoại.
   - Loại cột (ds_column_type) suy theo tên cột, đúng cho thiết kế hiện tại của dw; xem phần CASE bên dưới nếu cần đổi.
   Thứ tự: 17, 18 (đã có) -> 19 (tệp này) -> 20 (data_mapping). */
USE NYCFlightsBI;
GO
SET NOCOUNT ON;

/* ---------- Danh mục cho schema mining: đã có trong sql/18; chèn lại ở đây (không trùng) phòng khi chưa chạy lại sql/18 ---------- */
INSERT INTO meta.ds_data_store (data_store_name, description)
SELECT 'Mining', N'Schema mining, kết quả data mining do Python ghi (không lẫn với dw)'
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_data_store WHERE data_store_name = 'Mining');
INSERT INTO meta.ds_table_type (table_type, description)
SELECT 'result', N'Bảng kết quả mô hình data mining'
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_table_type WHERE table_type = 'result');

/* ---------- Database chứa staging và dw (mặc định: database hiện tại) ---------- */
DECLARE @stage_db SYSNAME = DB_NAME();   -- SỬA nếu staging nằm ở database khác
DECLARE @dw_db    SYSNAME = DB_NAME();   -- SỬA nếu dw nằm ở database khác (ví dụ N'NYCFlightsBI_dw')

/* ---------- 1. Gom cột của mọi bảng/view vào bảng tạm #src ---------- */
IF OBJECT_ID(N'tempdb..#src') IS NOT NULL DROP TABLE #src;
CREATE TABLE #src (
    schema_name VARCHAR(20) NOT NULL, table_name VARCHAR(150) NOT NULL, column_id INT NOT NULL, column_name VARCHAR(128) NOT NULL,
    data_type VARCHAR(50) NOT NULL, is_nullable BIT NOT NULL, is_identity BIT NOT NULL, is_pk BIT NOT NULL, is_fk BIT NOT NULL,
    ctype VARCHAR(50) NULL
);

DECLARE @tpl NVARCHAR(MAX) = N'
INSERT INTO #src (schema_name, table_name, column_id, column_name, data_type, is_nullable, is_identity, is_pk, is_fk)
SELECT @schema, o.name, c.column_id, c.name,
       CASE WHEN t.name IN (''varchar'', ''char'', ''varbinary'', ''binary'') THEN t.name + ''('' + CASE WHEN c.max_length = -1 THEN ''max'' ELSE CAST(c.max_length AS VARCHAR(10)) END + '')''
            WHEN t.name IN (''nvarchar'', ''nchar'') THEN t.name + ''('' + CASE WHEN c.max_length = -1 THEN ''max'' ELSE CAST(c.max_length / 2 AS VARCHAR(10)) END + '')''
            WHEN t.name IN (''decimal'', ''numeric'') THEN t.name + ''('' + CAST(c.precision AS VARCHAR(10)) + '','' + CAST(c.scale AS VARCHAR(10)) + '')''
            WHEN t.name IN (''datetime2'', ''time'', ''datetimeoffset'') THEN t.name + ''('' + CAST(c.scale AS VARCHAR(10)) + '')''
            ELSE t.name END,
       c.is_nullable, c.is_identity,
       CASE WHEN EXISTS (SELECT 1 FROM {DB}.sys.index_columns ic JOIN {DB}.sys.indexes i ON i.object_id = ic.object_id AND i.index_id = ic.index_id
                         WHERE i.is_primary_key = 1 AND ic.object_id = c.object_id AND ic.column_id = c.column_id) THEN 1 ELSE 0 END,
       CASE WHEN EXISTS (SELECT 1 FROM {DB}.sys.foreign_key_columns fk
                         WHERE fk.parent_object_id = c.object_id AND fk.parent_column_id = c.column_id) THEN 1 ELSE 0 END
FROM {DB}.sys.columns c
JOIN {DB}.sys.objects o ON o.object_id = c.object_id AND o.type IN (''U'', ''V'')
JOIN {DB}.sys.schemas s ON s.schema_id = o.schema_id AND s.name = @schema
JOIN {DB}.sys.types t ON t.user_type_id = c.user_type_id';

DECLARE @src TABLE (db SYSNAME, sch VARCHAR(20));
INSERT INTO @src VALUES (@stage_db, 'staging'), (@dw_db, 'dw'), (DB_NAME(), 'meta'), (DB_NAME(), 'mining');
DECLARE @db SYSNAME, @sch VARCHAR(20), @sql NVARCHAR(MAX);
DECLARE cur CURSOR LOCAL FAST_FORWARD FOR SELECT db, sch FROM @src;
OPEN cur; FETCH NEXT FROM cur INTO @db, @sch;
WHILE @@FETCH_STATUS = 0
BEGIN
    SET @sql = REPLACE(@tpl, N'{DB}', QUOTENAME(@db));
    EXEC sp_executesql @sql, N'@schema VARCHAR(20)', @schema = @sch;
    FETCH NEXT FROM cur INTO @db, @sch;
END
CLOSE cur; DEALLOCATE cur;

-- 5 tệp CSV nguồn (không có trong SQL Server): tiêu đề cột lấy từ các tệp .csv trong thư mục data; dữ liệu là chữ, ô thiếu ghi là NA
INSERT INTO #src (schema_name, table_name, column_id, column_name, data_type, is_nullable, is_identity, is_pk, is_fk) VALUES
 ('source', 'nyc_flights.csv', 1, 'year', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 2, 'month', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 3, 'day', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 4, 'dep_time', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 5, 'sched_dep_time', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 6, 'dep_delay', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 7, 'arr_time', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 8, 'sched_arr_time', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 9, 'arr_delay', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 10, 'carrier', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 11, 'flight', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 12, 'tailnum', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 13, 'origin', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 14, 'dest', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 15, 'air_time', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 16, 'distance', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 17, 'hour', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 18, 'minute', 'text', 1, 0, 0, 0),
 ('source', 'nyc_flights.csv', 19, 'time_hour', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 1, 'origin', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 2, 'year', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 3, 'month', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 4, 'day', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 5, 'hour', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 6, 'temp', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 7, 'dewp', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 8, 'humid', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 9, 'wind_dir', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 10, 'wind_speed', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 11, 'wind_gust', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 12, 'precip', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 13, 'pressure', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 14, 'visib', 'text', 1, 0, 0, 0),
 ('source', 'nyc_weather.csv', 15, 'time_hour', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 1, 'tailnum', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 2, 'year', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 3, 'type', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 4, 'manufacturer', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 5, 'model', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 6, 'engines', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 7, 'seats', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 8, 'speed', 'text', 1, 0, 0, 0),
 ('source', 'nyc_planes.csv', 9, 'engine', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 1, 'faa', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 2, 'name', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 3, 'lat', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 4, 'lon', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 5, 'alt', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 6, 'tz', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 7, 'dst', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airports.csv', 8, 'tzone', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airlines.csv', 1, 'carrier', 'text', 1, 0, 0, 0),
 ('source', 'nyc_airlines.csv', 2, 'name', 'text', 1, 0, 0, 0);

IF NOT EXISTS (SELECT 1 FROM #src WHERE schema_name = 'staging') PRINT N'CẢNH BÁO: không thấy bảng nào của schema staging trong database ' + @stage_db + N'. Kiểm tra @stage_db.';
IF NOT EXISTS (SELECT 1 FROM #src WHERE schema_name = 'dw')      PRINT N'CẢNH BÁO: không thấy bảng nào của schema dw trong database ' + @dw_db + N'. Kiểm tra @dw_db.';

/* ---------- 2. Suy ra khóa và loại cột ---------- */
-- khóa chính: theo danh mục; với dw (do dbt dựng, thường không có ràng buộc) lấy cột đầu tiên của bảng
UPDATE s SET is_pk = 1
FROM #src s
WHERE s.is_pk = 0 AND s.schema_name = 'dw'
  AND s.column_id = (SELECT MIN(x.column_id) FROM #src x WHERE x.schema_name = s.schema_name AND x.table_name = s.table_name);
-- khóa ngoại: theo danh mục; với fact_* lấy các cột *_key không phải khóa chính
UPDATE s SET is_fk = 1
FROM #src s
WHERE s.is_fk = 0 AND s.is_pk = 0 AND s.schema_name = 'dw' AND s.table_name LIKE 'fact\_%' ESCAPE '\' AND s.column_name LIKE '%\_key' ESCAPE '\';

UPDATE #src SET ctype =
  CASE
    WHEN schema_name IN ('source', 'staging') THEN 'attribute'
    WHEN column_name IN ('run_id', 'loaded_at') OR column_name LIKE '%timestamp%' OR column_name LIKE '%\_at\_utc' ESCAPE '\' THEN 'audit'
    WHEN schema_name = 'dw' AND table_name LIKE 'fact\_%' ESCAPE '\' THEN
         CASE WHEN is_pk = 1 THEN 'surrogate key'
              WHEN column_name IN ('flight_number', 'sched_dep_time', 'tailnum', 'dest_code') THEN 'degenerate dimension'
              WHEN is_fk = 1 THEN 'foreign key'
              WHEN column_name LIKE '%\_min' ESCAPE '\' OR column_name LIKE '%\_miles' ESCAPE '\' OR column_name = 'flight_count' THEN 'measure'
              ELSE 'attribute' END
    WHEN schema_name = 'dw' THEN
         CASE WHEN is_pk = 1 THEN 'surrogate key'
              WHEN column_name IN ('carrier', 'faa', 'origin_faa', 'dest_faa', 'tailnum', 'full_date', 'status_code', 'time_hour_utc')
                   OR (table_name = 'dim_weather' AND column_name = 'origin') THEN 'natural key'
              ELSE 'attribute' END
    ELSE  -- meta, mining
         CASE WHEN is_pk = 1 AND (is_identity = 1 OR column_name LIKE '%\_key' ESCAPE '\') THEN 'surrogate key'
              WHEN is_pk = 1 THEN 'natural key'
              WHEN is_fk = 1 THEN 'foreign key'
              ELSE 'attribute' END
  END;

/* ---------- 3. Mô tả ngắn cho các bảng chính ---------- */
IF OBJECT_ID(N'tempdb..#desc') IS NOT NULL DROP TABLE #desc;
CREATE TABLE #desc (table_name VARCHAR(150) PRIMARY KEY, description NVARCHAR(500));
INSERT INTO #desc VALUES
 ('nyc_flights.csv',  N'Chuyến bay cất cánh từ EWR, JFK, LGA năm 2013 (nguồn Kaggle)'),
 ('nyc_weather.csv',  N'Thời tiết theo giờ tại 3 sân bay đi'),
 ('nyc_planes.csv',   N'Thông tin máy bay'),
 ('nyc_airports.csv', N'Thông tin sân bay'),
 ('nyc_airlines.csv', N'Hãng bay'),
 ('staging.flights',  N'Bản sao nyc_flights.csv: chữ NA đổi thành NULL, ép kiểu'),
 ('staging.weather',  N'Bản sao nyc_weather.csv'),
 ('staging.planes',   N'Bản sao nyc_planes.csv (cột year đổi thành manufacture_year)'),
 ('staging.airports', N'Bản sao nyc_airports.csv'),
 ('staging.airlines', N'Bản sao nyc_airlines.csv'),
 ('dw.fact_flight',   N'Bảng fact: mỗi dòng một chuyến bay theo lịch cất cánh (grain)'),
 ('dw.dim_date',      N'Chiều ngày (365 ngày năm 2013)'),
 ('dw.dim_time_of_day', N'Chiều giờ cất cánh theo lịch (24 giờ) và buổi trong ngày'),
 ('dw.dim_airline',   N'Chiều hãng bay'),
 ('dw.dim_airport',   N'Chiều sân bay (dùng cho cả sân bay đi và sân bay đến)'),
 ('dw.dim_origin_airport', N'View của dim_airport cho vai sân bay đi'),
 ('dw.dim_dest_airport',   N'View của dim_airport cho vai sân bay đến'),
 ('dw.dim_plane',     N'Chiều máy bay (tuổi, nhóm tuổi, hãng sản xuất)'),
 ('dw.dim_weather',   N'Chiều thời tiết theo giờ tại sân bay đi'),
 ('dw.dim_flight_status', N'Chiều trạng thái chuyến bay (4 trạng thái, Mục 1.5)'),
 ('mining.day_cluster',        N'Nhóm của từng ngày (phân cụm k-means)'),
 ('mining.cluster_profile',    N'Đặc điểm từng nhóm ngày'),
 ('mining.k_selection',        N'Số nhóm thử và điểm silhouette'),
 ('mining.model_metrics',      N'AUC của mô hình phân loại chuyến trễ'),
 ('mining.feature_importance', N'Mức quan trọng của từng yếu tố đối với chuyến trễ');

/* ---------- 4. Nạp ds_table ---------- */
;WITH t AS (
    SELECT DISTINCT schema_name, table_name,
           CASE WHEN schema_name = 'source' THEN table_name ELSE schema_name + '.' + table_name END AS full_name
    FROM #src
), c AS (
    SELECT full_name,
           CASE WHEN schema_name = 'source'  THEN 'source'
                WHEN schema_name = 'staging' THEN 'stage'
                WHEN schema_name = 'meta'    THEN 'meta'
                WHEN schema_name = 'mining'  THEN 'result'
                WHEN table_name LIKE 'fact\_%' ESCAPE '\' THEN 'fact'
                ELSE 'dimension' END AS ttype,
           CASE WHEN schema_name = 'source'  THEN 'Source'
                WHEN schema_name = 'staging' THEN 'Stage'
                WHEN schema_name = 'meta'    THEN 'Meta'
                WHEN schema_name = 'mining'  THEN 'Mining'
                ELSE 'DDS' END AS store
    FROM t
)
INSERT INTO meta.ds_table (table_name, table_type_key, data_store_key, description)
SELECT c.full_name, tt.table_type_key, ds.data_store_key, d.description
FROM c
JOIN meta.ds_table_type tt ON tt.table_type = c.ttype
JOIN meta.ds_data_store ds ON ds.data_store_name = c.store
LEFT JOIN #desc d ON d.table_name = c.full_name
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_table e WHERE e.table_name = c.full_name);

-- bổ sung mô tả cho bảng đã có nhưng chưa có mô tả
UPDATE e SET description = d.description
FROM meta.ds_table e JOIN #desc d ON d.table_name = e.table_name
WHERE e.description IS NULL;

/* ---------- 5. Nạp ds_column: thêm cột mới, cập nhật cột đã có ---------- */
IF OBJECT_ID(N'tempdb..#col') IS NOT NULL DROP TABLE #col;
SELECT t.table_key, s.column_name, s.data_type, s.is_pk, s.is_fk, s.is_nullable, s.is_identity, ct.column_type_key
INTO #col
FROM #src s
JOIN meta.ds_table t ON t.table_name = CASE WHEN s.schema_name = 'source' THEN s.table_name ELSE s.schema_name + '.' + s.table_name END
LEFT JOIN meta.ds_column_type ct ON ct.column_type = s.ctype;

UPDATE e SET data_type = c.data_type, is_pk = c.is_pk, is_fk = c.is_fk, is_nullable = c.is_nullable,
             is_identity = c.is_identity, column_type_key = c.column_type_key
FROM meta.ds_column e
JOIN #col c ON c.table_key = e.table_key AND c.column_name = e.column_name
WHERE e.data_type <> c.data_type OR e.is_pk <> c.is_pk OR e.is_fk <> c.is_fk OR e.is_nullable <> c.is_nullable
   OR e.is_identity <> c.is_identity OR ISNULL(e.column_type_key, -1) <> ISNULL(c.column_type_key, -1);

INSERT INTO meta.ds_column (table_key, column_name, data_type, is_pk, is_fk, is_nullable, is_identity, column_type_key)
SELECT c.table_key, c.column_name, c.data_type, c.is_pk, c.is_fk, c.is_nullable, c.is_identity, c.column_type_key
FROM #col c
WHERE NOT EXISTS (SELECT 1 FROM meta.ds_column e WHERE e.table_key = c.table_key AND e.column_name = c.column_name);

/* ---------- 6. Kết quả ---------- */
SELECT ds.data_store_name AS data_store, COUNT(DISTINCT t.table_key) AS so_bang, COUNT(c.column_key) AS so_cot
FROM meta.ds_data_store ds
LEFT JOIN meta.ds_table t ON t.data_store_key = ds.data_store_key
LEFT JOIN meta.ds_column c ON c.table_key = t.table_key
GROUP BY ds.data_store_name ORDER BY ds.data_store_name;

-- Kiểm tra: cột còn trong ds_column nhưng không còn trong danh mục hiện tại (cột đã bị bỏ khỏi dw hoặc staging). Không tự xóa.
SELECT t.table_name, e.column_name AS cot_khong_con_trong_danh_muc
FROM meta.ds_column e
JOIN meta.ds_table t ON t.table_key = e.table_key
WHERE NOT EXISTS (SELECT 1 FROM #col c WHERE c.table_key = e.table_key AND c.column_name = e.column_name)
  AND LEFT(t.table_name, 3) <> 'nyc'
ORDER BY t.table_name, e.column_name;
GO
