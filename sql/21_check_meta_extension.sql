/* TV4: kiểm tra phần meta mở rộng sau khi chạy sql/17 và sql/18.
   Chỉ ĐỌC dữ liệu thật; các thử nghiệm ghi (dq_reject, CHECK) chạy trong giao dịch rồi ROLLBACK nên không để lại dòng nào.
   Cách dùng:
     1. Chạy 17, 18, 21 -> mọi dòng phải PASS.
     2. Chạy lại 17, 18, 21 lần hai -> kết quả và bảng số dòng cuối phải y hệt lần một (chạy lại không sinh trùng).
   Phần cuối (ds_table, ds_column, data_mapping) chỉ chạy sau khi đã chạy sql/19 và sql/20; chưa chạy thì được bỏ qua, không báo FAIL. */
USE NYCFlightsBI;
GO
SET NOCOUNT ON;

IF OBJECT_ID(N'tempdb..#r') IS NOT NULL DROP TABLE #r;
CREATE TABLE #r (
    check_no INT IDENTITY(1,1),
    check_name NVARCHAR(200) NOT NULL,
    expected INT NOT NULL,
    actual INT NULL
);

-- 1. Chín bảng mới đều có
INSERT #r(check_name, expected, actual)
SELECT N'Có đủ 9 bảng mới trong meta', 9, COUNT(*)
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name = 'meta' AND t.name IN
 ('ds_data_store','ds_table_type','ds_table','ds_column_type','ds_column',
  'data_mapping','dq_rule','dq_reject','business_rule');

-- 2. event_log có thêm 3 cột
INSERT #r(check_name, expected, actual)
SELECT N'event_log có 3 cột mới (rule_key, event_category, duration_ms)', 3,
       (SELECT COUNT(*) FROM sys.columns
        WHERE object_id = OBJECT_ID(N'meta.event_log')
          AND name IN ('rule_key','event_category','duration_ms'));

-- 3. dq_rule: R1-R5, mỗi mã một dòng còn hiệu lực
INSERT #r(check_name, expected, actual)
SELECT N'dq_rule có 5 quy tắc còn hiệu lực', 5, COUNT(*) FROM meta.dq_rule WHERE valid_to IS NULL;
INSERT #r(check_name, expected, actual)
SELECT N'dq_rule có đủ mã R1..R5', 5, COUNT(DISTINCT rule_code)
FROM meta.dq_rule WHERE rule_code IN ('R1','R2','R3','R4','R5');

-- 4. R4: ngưỡng, bảng, cột, hành động
INSERT #r(check_name, expected, actual)
SELECT N'R4 = từ chối wind_speed > 200 trên staging.weather', 1, COUNT(*)
FROM meta.dq_rule
WHERE rule_code = 'R4' AND [action] = 'R' AND threshold = '200'
  AND target_table = 'staging.weather' AND target_column = 'wind_speed';
INSERT #r(check_name, expected, actual)
SELECT N'R5 là cảnh báo cho qua (W, A)', 1, COUNT(*)
FROM meta.dq_rule WHERE rule_code = 'R5' AND rule_type = 'W' AND [action] = 'A';

-- 5. business_rule
INSERT #r(check_name, expected, actual)
SELECT N'business_rule có 9 tham số còn hiệu lực', 9, COUNT(*) FROM meta.business_rule WHERE valid_to IS NULL;
INSERT #r(check_name, expected, actual)
SELECT N'late_threshold_min = 15', 1, COUNT(*)
FROM meta.business_rule WHERE rule_name = 'late_threshold_min' AND rule_value = '15' AND valid_to IS NULL;

-- 6. Danh mục ds_*
INSERT #r(check_name, expected, actual) SELECT N'ds_data_store có 5 dòng (Source, Stage, DDS, Meta, Mining)', 5, COUNT(*) FROM meta.ds_data_store;
INSERT #r(check_name, expected, actual) SELECT N'ds_table_type có 6 dòng (source, stage, dimension, fact, meta, result)', 6, COUNT(*) FROM meta.ds_table_type;
INSERT #r(check_name, expected, actual) SELECT N'ds_column_type có 7 dòng', 7, COUNT(*) FROM meta.ds_column_type;

-- 7. event_type: mã của TV1 (1-4) vẫn còn, mã mới (10-13) đã thêm
INSERT #r(check_name, expected, actual)
SELECT N'event_type có đủ khóa 1-4 và 10-13', 8, COUNT(*)
FROM meta.event_type WHERE event_type_key IN (1,2,3,4,10,11,12,13);

-- 8. Dữ liệu của TV1 không bị ảnh hưởng
INSERT #r(check_name, expected, actual)
SELECT N'meta.status vẫn đủ 3 trạng thái (1,2,3)', 3, COUNT(*) FROM meta.status WHERE status_key IN (1,2,3);
INSERT #r(check_name, expected, actual)
SELECT N'Hai luồng Incremental theo tháng có watermark', 2, COUNT(*)
FROM meta.data_flow
WHERE load_mode = 'INCREMENTAL' AND flow_name IN ('inc_weather', 'inc_flights') AND lset IS NOT NULL;

-- 9. Mọi khóa ngoại trong meta đều tin cậy (không có dòng mồ côi)
INSERT #r(check_name, expected, actual)
SELECT N'Khóa ngoại meta không bị "not trusted"', 0, COUNT(*)
FROM sys.foreign_keys WHERE parent_object_id IN
 (SELECT object_id FROM sys.tables WHERE schema_id = SCHEMA_ID(N'meta')) AND is_not_trusted = 1;

-- 10. Thử ghi dq_reject: chèn một dòng được, chèn trùng bị chặn; sau đó ROLLBACK
DECLARE @rk INT = (SELECT TOP 1 rule_key FROM meta.dq_rule WHERE rule_code = 'R4' AND valid_to IS NULL);
DECLARE @run UNIQUEIDENTIFIER = NEWID();
DECLARE @before BIGINT = (SELECT COUNT(*) FROM meta.dq_reject);
DECLARE @ok1 INT = 0, @dup_blocked INT = 0, @bad_blocked INT = 0;

IF @rk IS NOT NULL
BEGIN
    BEGIN TRAN;
    BEGIN TRY
        INSERT meta.dq_reject(rule_key, table_name, row_key, row_content, run_id)
        VALUES (@rk, 'weather', N'EWR|test', N'{"test":1}', @run);
        SET @ok1 = 1;
    END TRY
    BEGIN CATCH
        SET @ok1 = 0;
    END CATCH;

    BEGIN TRY  -- trùng (rule_key, table_name, row_key) phải bị chặn bởi UQ_meta_dq_reject_row
        INSERT meta.dq_reject(rule_key, table_name, row_key, row_content, run_id)
        VALUES (@rk, 'weather', N'EWR|test', N'{"test":2}', @run);
    END TRY
    BEGIN CATCH
        SET @dup_blocked = CASE WHEN ERROR_NUMBER() IN (2601, 2627) THEN 1 ELSE 0 END;
    END CATCH;

    BEGIN TRY  -- action ngoài R/A/F phải bị chặn bởi CHECK
        INSERT meta.dq_rule(rule_code, rule_name, rule_type, rule_category, risk_level, [status], [action], valid_from)
        VALUES ('RX', 'test', 'E', 'I', 1, 'A', 'X', '20130101');
    END TRY
    BEGIN CATCH
        SET @bad_blocked = CASE WHEN ERROR_NUMBER() = 547 THEN 1 ELSE 0 END;
    END CATCH;

    ROLLBACK;
END;

INSERT #r(check_name, expected, actual) VALUES (N'dq_reject nhận một dòng hợp lệ', 1, @ok1);
INSERT #r(check_name, expected, actual) VALUES (N'dq_reject chặn dòng trùng (chạy lại dbt không sinh trùng)', 1, @dup_blocked);
INSERT #r(check_name, expected, actual) VALUES (N'dq_rule chặn action không hợp lệ', 1, @bad_blocked);
INSERT #r(check_name, expected, actual)
SELECT N'Thử nghiệm không để lại dòng nào trong dq_reject', 0, (SELECT COUNT(*) FROM meta.dq_reject) - @before;
GO

-- 7. ds_table, ds_column, data_mapping (chỉ kiểm tra sau khi đã chạy sql/19; phần ánh xạ sau khi đã chạy sql/20)
IF EXISTS (SELECT 1 FROM meta.ds_table)
BEGIN
    -- SQL 19 also catalogs the technical batch tables. CSV mapping covers these five targets.
    DECLARE @CsvStagingTargets TABLE (table_key INT PRIMARY KEY);
    INSERT @CsvStagingTargets (table_key)
    SELECT table_key FROM meta.ds_table
    WHERE table_name IN ('staging.airlines', 'staging.airports', 'staging.planes',
                         'staging.weather', 'staging.flights');

    INSERT #r(check_name, expected, actual)
    SELECT N'ds_table có đủ 5 tệp CSV nguồn', 5, COUNT(*) FROM meta.ds_table WHERE table_name LIKE 'nyc[_]%.csv';
    INSERT #r(check_name, expected, actual)
    SELECT N'ds_table có đủ 5 bảng đích nạp CSV', 5, COUNT(*) FROM @CsvStagingTargets;
    INSERT #r(check_name, expected, actual)
    SELECT N'ds_column: mọi bảng đều có ít nhất một cột (số bảng không có cột)', 0,
           (SELECT COUNT(*) FROM meta.ds_table t WHERE NOT EXISTS (SELECT 1 FROM meta.ds_column c WHERE c.table_key = t.table_key));
    IF EXISTS (SELECT 1 FROM meta.data_mapping)
    BEGIN
        INSERT #r(check_name, expected, actual)
        SELECT N'data_mapping: số dòng CSV -> staging bằng số cột staging', 
               (SELECT COUNT(*) FROM meta.ds_column c JOIN @CsvStagingTargets t ON t.table_key = c.table_key),
               (SELECT COUNT(*) FROM meta.data_mapping dm JOIN meta.ds_column c ON c.column_key = dm.column_key
                JOIN @CsvStagingTargets t ON t.table_key = c.table_key JOIN meta.ds_column sc ON sc.column_key = dm.source_column_key
                JOIN meta.ds_table st ON st.table_key = sc.table_key
                WHERE st.table_name LIKE 'nyc[_]%.csv');
        INSERT #r(check_name, expected, actual)
        SELECT N'data_mapping: số cột staging chưa có ánh xạ', 0,
               (SELECT COUNT(*) FROM meta.ds_column c JOIN @CsvStagingTargets t ON t.table_key = c.table_key
                WHERE NOT EXISTS (SELECT 1 FROM meta.data_mapping dm WHERE dm.column_key = c.column_key));
    END
END
GO

-- Kết quả
SELECT check_no, check_name, expected, actual,
       CASE WHEN actual = expected THEN 'PASS' ELSE 'FAIL' END AS result
FROM #r ORDER BY check_no;

SELECT SUM(CASE WHEN actual = expected THEN 1 ELSE 0 END) AS pass_count,
       SUM(CASE WHEN actual = expected THEN 0 ELSE 1 END) AS fail_count
FROM #r;

-- Số dòng từng bảng mới: so sánh giữa lần chạy thứ nhất và thứ hai
SELECT N'dq_rule' AS table_name, COUNT(*) AS row_count FROM meta.dq_rule
UNION ALL SELECT 'business_rule', COUNT(*) FROM meta.business_rule
UNION ALL SELECT 'dq_reject', COUNT(*) FROM meta.dq_reject
UNION ALL SELECT 'ds_data_store', COUNT(*) FROM meta.ds_data_store
UNION ALL SELECT 'ds_table_type', COUNT(*) FROM meta.ds_table_type
UNION ALL SELECT 'ds_column_type', COUNT(*) FROM meta.ds_column_type
UNION ALL SELECT 'event_type', COUNT(*) FROM meta.event_type
UNION ALL SELECT 'ds_table', COUNT(*) FROM meta.ds_table
UNION ALL SELECT 'ds_column', COUNT(*) FROM meta.ds_column
UNION ALL SELECT 'data_mapping', COUNT(*) FROM meta.data_mapping;
GO
