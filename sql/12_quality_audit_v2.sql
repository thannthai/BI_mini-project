/* Audit v2 theo docs/report_outline.md:5.4. Không sửa log lịch sử.
   R1-R5 ghi nhận ở staging; hành động từ chối DW do dbt thực hiện.
   P1/P2 là kiểm tra snapshot bổ sung, không thay mã rule nghiệp vụ.
   Cài sau 17_meta_extension_ddl.sql và 18_meta_seed.sql.
   Chạy sau Full Load hoặc sau khi đủ snapshot 2013, không chạy giữa các tháng.
*/
USE NYCFlightsBI;
GO
-- Route the same audit rules to the published snapshot or the candidate rows.
IF OBJECT_ID('staging.airlines_full','U') IS NULL
    SELECT TOP (0) * INTO staging.airlines_full FROM staging.airlines;
GO
CREATE OR ALTER FUNCTION meta.audit_airlines(@UseBuffer bit)
RETURNS TABLE AS RETURN (
    SELECT * FROM staging.airlines WHERE @UseBuffer=0
    UNION ALL SELECT * FROM staging.airlines_full WHERE @UseBuffer=1
);
GO
IF OBJECT_ID('staging.airports_full','U') IS NULL
    SELECT TOP (0) * INTO staging.airports_full FROM staging.airports;
GO
CREATE OR ALTER FUNCTION meta.audit_airports(@UseBuffer bit)
RETURNS TABLE AS RETURN (
    SELECT * FROM staging.airports WHERE @UseBuffer=0
    UNION ALL SELECT * FROM staging.airports_full WHERE @UseBuffer=1
);
GO
IF OBJECT_ID('staging.planes_full','U') IS NULL
    SELECT TOP (0) * INTO staging.planes_full FROM staging.planes;
GO
CREATE OR ALTER FUNCTION meta.audit_planes(@UseBuffer bit)
RETURNS TABLE AS RETURN (
    SELECT * FROM staging.planes WHERE @UseBuffer=0
    UNION ALL SELECT * FROM staging.planes_full WHERE @UseBuffer=1
);
GO
IF OBJECT_ID('staging.weather_full','U') IS NULL
    SELECT TOP (0) * INTO staging.weather_full FROM staging.weather;
GO
CREATE OR ALTER FUNCTION meta.audit_weather(@UseBuffer bit)
RETURNS TABLE AS RETURN (
    SELECT * FROM staging.weather WHERE @UseBuffer=0
    UNION ALL SELECT * FROM staging.weather_full WHERE @UseBuffer=1
);
GO
IF OBJECT_ID('staging.flights_full','U') IS NULL
    SELECT TOP (0) * INTO staging.flights_full FROM staging.flights;
GO
CREATE OR ALTER FUNCTION meta.audit_flights(@UseBuffer bit)
RETURNS TABLE AS RETURN (
    SELECT * FROM staging.flights WHERE @UseBuffer=0
    UNION ALL SELECT * FROM staging.flights_full WHERE @UseBuffer=1
);
GO
CREATE OR ALTER PROCEDURE meta.usp_quality_audit
    @PackageName VARCHAR(150)='01_FullLoad.dtsx',
    @RunIdText VARCHAR(36)=NULL,
    @EmitJson BIT=0,
    @UseBuffer BIT=0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @RunId UNIQUEIDENTIFIER=CASE WHEN @RunIdText IS NULL THEN NEWID()
                                       ELSE TRY_CONVERT(UNIQUEIDENTIFIER,@RunIdText) END,
            @CheckedAt DATETIME2(7)=SYSUTCDATETIME();
    DECLARE @PackageKey INT=(SELECT package_key FROM meta.package WHERE package_name=@PackageName);
    IF @RunId IS NULL OR @PackageKey IS NULL
        THROW 50501,'Quality audit requires a valid RunId and registered package',1;

    DECLARE @R4Key INT, @R4ThresholdText VARCHAR(50), @R4Threshold FLOAT;
    SELECT TOP (1) @R4Key=rule_key, @R4ThresholdText=LTRIM(RTRIM(threshold))
    FROM meta.dq_rule
    WHERE rule_code='R4' AND [status]='A' AND valid_to IS NULL
      AND valid_from<=CONVERT(DATE,@CheckedAt)
    ORDER BY valid_from DESC, rule_key DESC;
    IF @R4Key IS NULL
        THROW 50502,'No active R4 wind-speed rule is in effect',1;
    SET @R4Threshold=TRY_CONVERT(FLOAT,NULLIF(@R4ThresholdText,''));
    IF @R4Threshold IS NULL OR @R4Threshold<0 OR @R4ThresholdText NOT LIKE '%[0-9]%'
        THROW 50503,'R4 threshold must be a non-negative numeric wind speed in mph',1;
    DECLARE @Q TABLE(rule_code VARCHAR(2),check_name VARCHAR(100),observed BIGINT,
                     expected BIGINT NULL,result VARCHAR(10),detail NVARCHAR(1000));

    -- R1: số dòng có ít nhất một thành phần khóa tự nhiên NULL.
    INSERT INTO @Q
    SELECT 'R1','null_key_airlines',COUNT_BIG(*),0,'PASS',N'Khóa carrier' FROM meta.audit_airlines(@UseBuffer) WHERE carrier IS NULL
    UNION ALL SELECT 'R1','null_key_airports',COUNT_BIG(*),0,'PASS',N'Khóa faa' FROM meta.audit_airports(@UseBuffer) WHERE faa IS NULL
    UNION ALL SELECT 'R1','null_key_planes',COUNT_BIG(*),0,'PASS',N'Khóa tailnum' FROM meta.audit_planes(@UseBuffer) WHERE tailnum IS NULL
    UNION ALL SELECT 'R1','null_key_weather',COUNT_BIG(*),0,'PASS',N'Khóa origin + time_hour UTC'
      FROM meta.audit_weather(@UseBuffer) WHERE origin IS NULL OR time_hour IS NULL
    UNION ALL SELECT 'R1','null_key_flights',COUNT_BIG(*),0,'PASS',N'Khóa tự nhiên 7 cột'
      FROM meta.audit_flights(@UseBuffer) WHERE year IS NULL OR month IS NULL OR day IS NULL OR carrier IS NULL
        OR flight IS NULL OR origin IS NULL OR sched_dep_time IS NULL;

    -- R2: số nhóm khóa trùng, không phải số dòng dư.
    INSERT INTO @Q
    SELECT 'R2','duplicate_airline_keys',COUNT_BIG(*),0,'PASS',N'Số nhóm carrier trùng'
      FROM (SELECT carrier FROM meta.audit_airlines(@UseBuffer) GROUP BY carrier HAVING COUNT_BIG(*)>1)q
    UNION ALL SELECT 'R2','duplicate_airport_keys',COUNT_BIG(*),0,'PASS',N'Số nhóm faa trùng'
      FROM (SELECT faa FROM meta.audit_airports(@UseBuffer) GROUP BY faa HAVING COUNT_BIG(*)>1)q
    UNION ALL SELECT 'R2','duplicate_plane_keys',COUNT_BIG(*),0,'PASS',N'Số nhóm tailnum trùng'
      FROM (SELECT tailnum FROM meta.audit_planes(@UseBuffer) GROUP BY tailnum HAVING COUNT_BIG(*)>1)q
    UNION ALL SELECT 'R2','duplicate_weather_keys',COUNT_BIG(*),0,'PASS',N'Số nhóm origin + time_hour trùng'
      FROM (SELECT origin,time_hour FROM meta.audit_weather(@UseBuffer) GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1)q
    UNION ALL SELECT 'R2','duplicate_flight_keys',COUNT_BIG(*),0,'PASS',N'Số nhóm khóa tự nhiên 7 cột trùng'
      FROM (SELECT year,month,day,carrier,flight,origin,sched_dep_time FROM meta.audit_flights(@UseBuffer)
            GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1)q;

    -- R3: ngày thực tế hợp lệ, không dùng offset UTC cố định thay giờ địa phương.
    INSERT INTO @Q
    SELECT 'R3','invalid_flight_calendar_fields',COUNT_BIG(*),0,'PASS',N'Năm 2013, ngày hợp lệ, giờ 0..23, phút 0..59'
      FROM meta.audit_flights(@UseBuffer) WHERE year IS NULL OR year<>2013 OR month IS NULL OR month NOT BETWEEN 1 AND 12
        OR day IS NULL OR day NOT BETWEEN 1 AND 31 OR hour IS NULL OR hour NOT BETWEEN 0 AND 23
        OR minute IS NULL OR minute NOT BETWEEN 0 AND 59
        OR TRY_CONVERT(DATE,CONCAT(year,RIGHT(CONCAT('0',month),2),RIGHT(CONCAT('0',day),2)),112) IS NULL
    UNION ALL SELECT 'R3','invalid_weather_calendar_fields',COUNT_BIG(*),0,'PASS',N'Lịch weather: năm 2013, ngày hợp lệ, giờ 0..23'
      FROM meta.audit_weather(@UseBuffer) WHERE year IS NULL OR year<>2013 OR month IS NULL OR month NOT BETWEEN 1 AND 12
        OR day IS NULL OR day NOT BETWEEN 1 AND 31 OR hour IS NULL OR hour NOT BETWEEN 0 AND 23
        OR TRY_CONVERT(DATE,CONCAT(year,RIGHT(CONCAT('0',month),2),RIGHT(CONCAT('0',day),2)),112) IS NULL
    UNION ALL SELECT 'R3','schedule_hour_minute_mismatch',COUNT_BIG(*),0,'PASS',N'Giờ/phút khớp sched_dep_time'
      FROM meta.audit_flights(@UseBuffer) WHERE hour<>sched_dep_time/100 OR minute<>sched_dep_time%100
    UNION ALL SELECT 'R3','invalid_hhmm',COUNT_BIG(*),0,'PASS',N'Số giá trị HHMM sai; NULL giờ thực tế được giữ; 2400 hợp lệ'
      FROM meta.audit_flights(@UseBuffer) f CROSS APPLY(VALUES(f.dep_time),(f.sched_dep_time),(f.arr_time),(f.sched_arr_time))t(v)
      WHERE t.v IS NOT NULL AND (t.v<0 OR t.v>2400 OR(t.v/100>23 AND t.v<>2400) OR t.v%100>59)
    UNION ALL SELECT 'R3','humidity_out_of_range',COUNT_BIG(*),0,'PASS',N'Độ ẩm 0..100; NULL nguồn được giữ'
      FROM meta.audit_weather(@UseBuffer) WHERE humid<0 OR humid>100
    UNION ALL SELECT 'R3','wind_direction_out_of_range',COUNT_BIG(*),0,'PASS',N'Hướng gió 0..360; NULL nguồn được giữ'
      FROM meta.audit_weather(@UseBuffer) WHERE wind_dir<0 OR wind_dir>360;

    INSERT INTO @Q
    SELECT 'R4',CONCAT('wind_speed_above_',@R4ThresholdText),COUNT_BIG(*),0,'PASS',
      CONCAT(N'Tốc độ gió vượt ',@R4ThresholdText,N' mph. Giữ dòng trong staging để đối chiếu.')
      FROM meta.audit_weather(@UseBuffer) WHERE wind_speed>@R4Threshold;

    INSERT INTO @Q
    SELECT 'R5','missing_weather_reference',COUNT_BIG(*),0,'PASS',N'Giữ chuyến bay; nối origin + time_hour UTC'
      FROM meta.audit_flights(@UseBuffer) f WHERE NOT EXISTS(
        SELECT 1 FROM meta.audit_weather(@UseBuffer) w WHERE w.origin=f.origin AND w.time_hour=f.time_hour)
    UNION ALL SELECT 'R5','missing_tailnum',COUNT_BIG(*),0,'PASS',N'Tailnum NULL, tách biệt mã có giá trị nhưng không tra được'
      FROM meta.audit_flights(@UseBuffer) WHERE tailnum IS NULL
    UNION ALL SELECT 'R5','unmatched_nonnull_tailnum',COUNT_BIG(*),0,'PASS',N'Giữ mã máy bay gốc; DW dùng Unknown'
      FROM meta.audit_flights(@UseBuffer) f WHERE f.tailnum IS NOT NULL AND NOT EXISTS(
        SELECT 1 FROM meta.audit_planes(@UseBuffer) p WHERE p.tailnum=f.tailnum)
    UNION ALL SELECT 'R5','unmatched_destination',COUNT_BIG(*),0,'PASS',N'Giữ mã sân bay đích gốc; DW dùng Unknown'
      FROM meta.audit_flights(@UseBuffer) f WHERE NOT EXISTS(SELECT 1 FROM meta.audit_airports(@UseBuffer) a WHERE a.faa=f.dest)
    UNION ALL SELECT 'R5','unmatched_carrier',COUNT_BIG(*),0,'PASS',N'Tham chiếu hãng bay bổ sung'
      FROM meta.audit_flights(@UseBuffer) f WHERE NOT EXISTS(SELECT 1 FROM meta.audit_airlines(@UseBuffer) a WHERE a.carrier=f.carrier)
    UNION ALL SELECT 'R5','unmatched_origin',COUNT_BIG(*),0,'PASS',N'Tham chiếu sân bay đi bổ sung'
      FROM meta.audit_flights(@UseBuffer) f WHERE NOT EXISTS(SELECT 1 FROM meta.audit_airports(@UseBuffer) a WHERE a.faa=f.origin);

    INSERT INTO @Q
    SELECT 'P1',v.n,v.actual,v.expected,'PASS',N'Pipeline: số dòng snapshot CSV 2013 đầy đủ'
      FROM (VALUES
        ('rowcount_airlines',(SELECT COUNT_BIG(*) FROM meta.audit_airlines(@UseBuffer)),16),
        ('rowcount_airports',(SELECT COUNT_BIG(*) FROM meta.audit_airports(@UseBuffer)),1458),
        ('rowcount_planes',(SELECT COUNT_BIG(*) FROM meta.audit_planes(@UseBuffer)),3322),
        ('rowcount_weather',(SELECT COUNT_BIG(*) FROM meta.audit_weather(@UseBuffer)),26115),
        ('rowcount_flights',(SELECT COUNT_BIG(*) FROM meta.audit_flights(@UseBuffer)),336776)
      )v(n,actual,expected);
    INSERT INTO @Q
    SELECT 'P2',v.n,v.actual,v.expected,'PASS',N'Snapshot: NA thành NULL, không điền 0'
      FROM (VALUES
        ('missing_dep_delay',(SELECT COUNT_BIG(*) FROM meta.audit_flights(@UseBuffer) WHERE dep_delay IS NULL),8255),
        ('missing_arr_delay',(SELECT COUNT_BIG(*) FROM meta.audit_flights(@UseBuffer) WHERE arr_delay IS NULL),9430),
        ('literal_NA_tailnum',(SELECT COUNT_BIG(*) FROM meta.audit_flights(@UseBuffer) WHERE tailnum='NA'),0),
        ('missing_manufacture_year',(SELECT COUNT_BIG(*) FROM meta.audit_planes(@UseBuffer) WHERE manufacture_year IS NULL),70),
        ('missing_plane_speed',(SELECT COUNT_BIG(*) FROM meta.audit_planes(@UseBuffer) WHERE speed IS NULL),3299),
        ('missing_wind_gust',(SELECT COUNT_BIG(*) FROM meta.audit_weather(@UseBuffer) WHERE wind_gust IS NULL),20778),
        ('missing_pressure',(SELECT COUNT_BIG(*) FROM meta.audit_weather(@UseBuffer) WHERE pressure IS NULL),2729)
      )v(n,actual,expected);
    UPDATE @Q SET result=CASE WHEN rule_code LIKE 'P%' THEN 'FAIL' ELSE 'WARN' END WHERE observed<>expected;

    -- SUCCESS của event nghĩa audit đã chạy; chất lượng nằm trong checks/result.
    BEGIN TRY
        BEGIN TRANSACTION;
        INSERT INTO meta.event_log
            (run_id,package_key,event_type_key,status_key,event_category,rule_key,message)
        SELECT @RunId,@PackageKey,4,2,'DQ',CASE WHEN r.rule_code='R4' THEN @R4Key ELSE dr.rule_key END,
          (SELECT '2.0' AS audit_version,r.rule_code,
             CASE r.rule_code WHEN 'R1' THEN 'E' WHEN 'R2' THEN 'E' WHEN 'R4' THEN 'E'
                              WHEN 'R3' THEN 'W' WHEN 'R5' THEN 'W' ELSE 'PIPELINE' END AS rule_type,
             CASE WHEN r.rule_code IN ('R1','R2','R4') THEN 'R' ELSE 'A' END AS dw_action,
             JSON_QUERY((SELECT q.check_name,q.observed,q.expected,q.result,q.detail,
                                CASE WHEN q.rule_code='R4' THEN @R4Threshold END AS threshold_mph FROM @Q q
                         WHERE q.rule_code=r.rule_code FOR JSON PATH)) AS checks
           FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM (SELECT DISTINCT rule_code FROM @Q) AS r
        OUTER APPLY (
            SELECT TOP (1) d.rule_key
            FROM meta.dq_rule AS d
            WHERE r.rule_code IN ('R1','R2','R3','R5')
              AND d.rule_code=r.rule_code AND d.valid_to IS NULL
            ORDER BY d.valid_from DESC, d.rule_key DESC
        ) AS dr;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
    IF @EmitJson=1
      SELECT '2.0' AS audit_version,'docs/report_outline.md:5.4' AS rule_contract,
             CONVERT(VARCHAR(36),@RunId) AS audit_run_id,@PackageName AS package_name,
             CONVERT(VARCHAR(33),@CheckedAt,126) AS checked_at_utc,
             JSON_QUERY((SELECT rule_code,check_name,observed,expected,result,detail,
                                CASE WHEN rule_code='R4' THEN @R4Threshold END AS threshold_mph
                         FROM @Q ORDER BY rule_code,check_name FOR JSON PATH)) AS checks
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
END;
GO

CREATE OR ALTER PROCEDURE meta.usp_full_load_quality_gate
    @RunIdText VARCHAR(36)
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @RunId UNIQUEIDENTIFIER = TRY_CONVERT(UNIQUEIDENTIFIER, @RunIdText);
    DECLARE @Reason VARCHAR(MAX);
    DECLARE @Checks TABLE (
        rule_code VARCHAR(2),
        check_name VARCHAR(100),
        observed BIGINT,
        expected BIGINT
    );

    INSERT INTO @Checks (rule_code, check_name, observed, expected)
    SELECT JSON_VALUE(audit.payload, '$.rule_code'), c.check_name, c.observed, c.expected
    FROM meta.event_log AS e
    JOIN meta.package AS p ON p.package_key = e.package_key
    CROSS APPLY (VALUES (CASE WHEN ISJSON(e.message) = 1 THEN e.message END)) AS audit(payload)
    CROSS APPLY OPENJSON(audit.payload, '$.checks') WITH (
        check_name VARCHAR(100) '$.check_name',
        observed BIGINT '$.observed',
        expected BIGINT '$.expected'
    ) AS c
    WHERE e.run_id = @RunId
      AND p.package_name = '01_FullLoad.dtsx'
      AND e.event_type_key = 4 AND e.status_key = 2 AND e.event_category = 'DQ'
      AND JSON_VALUE(audit.payload, '$.rule_code') IN ('R1', 'R2', 'P1');

    -- Each mandatory rule has one result per staging table. Block if the audit is incomplete.
    IF (SELECT COUNT(*) FROM @Checks) <> 15
       OR (SELECT COUNT(*) FROM (
           SELECT rule_code FROM @Checks
           GROUP BY rule_code HAVING COUNT(*) = 5 AND COUNT(DISTINCT check_name) = 5
       ) AS complete_rules) <> 3
       OR EXISTS (SELECT 1 FROM @Checks WHERE observed IS NULL OR expected IS NULL)
    BEGIN
        SET @Reason = 'Missing or incomplete R1, R2 or P1 audit results for the current Full Load run.';
    END;
    ELSE
    BEGIN
        SELECT @Reason = STRING_AGG(CONVERT(VARCHAR(MAX), CONCAT(rule_code, '/', check_name,
            ' (observed=', observed, ', expected=', expected, ')')), ', ')
            WITHIN GROUP (ORDER BY rule_code, check_name)
        FROM @Checks
        WHERE observed <> expected;
    END;

    SELECT CONVERT(VARCHAR(1800), COALESCE(@Reason, '')) AS block_reason;
END;
GO
