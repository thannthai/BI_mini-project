/* LEGACY: chỉ dùng để đọc/đối chiếu lịch sử, không cài lại sau audit v2.
   Setup mới dùng sql/12_quality_audit_v2.sql.
   TV1 legacy implementation baseline, retained to preserve existing audit meaning.
   R1-R5 below differ from the official codes/threshold in the GitHub outline.
   See docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md before integrating rule_key or changing codes.
   Business anomalies are logged and retained at staging, not rejected.
   The audit expects the complete fixed 2013 snapshot (run after Full Load
   or after the 12-month demo completes).
*/
USE NYCFlightsBI;
GO
CREATE OR ALTER PROCEDURE meta.usp_quality_audit
    @PackageName VARCHAR(150)='01_FullLoad.dtsx',
    @RunIdText VARCHAR(36)=NULL,
    @EmitJson BIT=0
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @RunId UNIQUEIDENTIFIER=CASE WHEN @RunIdText IS NULL THEN NEWID()
                                       ELSE TRY_CONVERT(UNIQUEIDENTIFIER,@RunIdText) END;
    DECLARE @PackageKey INT=(SELECT package_key FROM meta.package WHERE package_name=@PackageName);
    IF @RunId IS NULL OR @PackageKey IS NULL
        THROW 50501,'Quality audit requires a valid RunId and registered package',1;

    DECLARE @Q TABLE(rule_code VARCHAR(2),check_name VARCHAR(100),observed BIGINT,
                     expected BIGINT NULL,result VARCHAR(10),detail NVARCHAR(1000));

    INSERT INTO @Q(rule_code,check_name,observed,expected,result,detail)
    SELECT 'R1',v.n,v.actual,v.expected,
           CASE WHEN v.actual=v.expected THEN 'PASS' ELSE 'WARN' END,
           N'Doi chieu so dong voi snapshot CSV 2013'
    FROM (VALUES
      ('rowcount_airlines',(SELECT COUNT_BIG(*) FROM staging.airlines),16),
      ('rowcount_airports',(SELECT COUNT_BIG(*) FROM staging.airports),1458),
      ('rowcount_planes',(SELECT COUNT_BIG(*) FROM staging.planes),3322),
      ('rowcount_weather',(SELECT COUNT_BIG(*) FROM staging.weather),26115),
      ('rowcount_flights',(SELECT COUNT_BIG(*) FROM staging.flights),336776)
    )v(n,actual,expected);
    INSERT INTO @Q
    SELECT 'R1','duplicate_weather_keys',COUNT_BIG(*),0,'PASS',N'Khoa origin + time_hour UTC'
    FROM (SELECT origin,time_hour FROM staging.weather GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1)q
    UNION ALL
    SELECT 'R1','duplicate_flight_keys',COUNT_BIG(*),0,'PASS',N'Khoa tu nhien 7 cot'
    FROM (SELECT year,month,day,carrier,flight,origin,sched_dep_time FROM staging.flights
          GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1)q;

    INSERT INTO @Q
    SELECT 'R2','invalid_flight_calendar_fields',COUNT_BIG(*),0,'PASS',N'Nam, thang, ngay, gio, phut'
    FROM staging.flights WHERE year<>2013 OR month NOT BETWEEN 1 AND 12
       OR day NOT BETWEEN 1 AND 31 OR hour>23 OR minute>59
    UNION ALL
    SELECT 'R2','schedule_hour_minute_mismatch',COUNT_BIG(*),0,'PASS',N'Gio/phut phai khop sched_dep_time'
    FROM staging.flights WHERE hour<>sched_dep_time/100 OR minute<>sched_dep_time%100
    UNION ALL
    SELECT 'R2','invalid_hhmm',COUNT_BIG(*),0,'PASS',N'2400 la gia tri hop le duoc giu nguyen'
    FROM staging.flights f
    CROSS APPLY(VALUES(f.dep_time),(f.sched_dep_time),(f.arr_time),(f.sched_arr_time))t(v)
    WHERE t.v IS NOT NULL AND (t.v<0 OR t.v>2400 OR(t.v/100>23 AND t.v<>2400) OR t.v%100>59);

    INSERT INTO @Q(rule_code,check_name,observed,expected,result,detail)
    SELECT 'R3',v.n,v.actual,v.expected,
           CASE WHEN v.actual=v.expected THEN 'PASS' ELSE 'WARN' END,
           N'NA doi thanh NULL; khong dien 0; doi chieu voi nguon co dinh'
    FROM (VALUES
      ('missing_dep_delay',(SELECT COUNT_BIG(*) FROM staging.flights WHERE dep_delay IS NULL),8255),
      ('missing_arr_delay',(SELECT COUNT_BIG(*) FROM staging.flights WHERE arr_delay IS NULL),9430),
      ('missing_tailnum',(SELECT COUNT_BIG(*) FROM staging.flights WHERE tailnum IS NULL),2512),
      ('literal_NA_tailnum',(SELECT COUNT_BIG(*) FROM staging.flights WHERE tailnum='NA'),0),
      ('missing_manufacture_year',(SELECT COUNT_BIG(*) FROM staging.planes WHERE manufacture_year IS NULL),70),
      ('missing_plane_speed',(SELECT COUNT_BIG(*) FROM staging.planes WHERE speed IS NULL),3299),
      ('missing_wind_gust',(SELECT COUNT_BIG(*) FROM staging.weather WHERE wind_gust IS NULL),20778),
      ('missing_pressure',(SELECT COUNT_BIG(*) FROM staging.weather WHERE pressure IS NULL),2729)
    )v(n,actual,expected);

    INSERT INTO @Q
    SELECT 'R4','known_extreme_wind_speed',COUNT_BIG(*),0,'PASS',
      N'Chan doan gia tri >1000 mph da biet; giu tai staging, TV2 xu ly o dbt; khong phai nguong khi tuong tong quat'
    FROM staging.weather WHERE wind_speed>1000
    UNION ALL
    SELECT 'R4','humidity_out_of_range',COUNT_BIG(*),0,'PASS',N'Do am trong khoang 0..100'
    FROM staging.weather WHERE humid<0 OR humid>100
    UNION ALL
    SELECT 'R4','wind_direction_out_of_range',COUNT_BIG(*),0,'PASS',N'Huong gio trong khoang 0..360'
    FROM staging.weather WHERE wind_dir<0 OR wind_dir>360;

    INSERT INTO @Q
    SELECT 'R5','missing_weather_reference',COUNT_BIG(*),0,'PASS',N'Ghi nhan; khong xoa chuyen bay'
    FROM staging.flights f WHERE NOT EXISTS(
      SELECT 1 FROM staging.weather w WHERE w.origin=f.origin AND w.time_hour=f.time_hour)
    UNION ALL
    SELECT 'R5','unmatched_nonnull_tailnum',COUNT_BIG(*),0,'PASS',N'Ma may bay co gia tri nhung khong tra duoc'
    FROM staging.flights f WHERE f.tailnum IS NOT NULL AND NOT EXISTS(
      SELECT 1 FROM staging.planes p WHERE p.tailnum=f.tailnum)
    UNION ALL
    SELECT 'R5','unmatched_destination',COUNT_BIG(*),0,'PASS',N'4 ma diem den thieu; TV2 dung Unknown va giu ma goc'
    FROM staging.flights f WHERE NOT EXISTS(SELECT 1 FROM staging.airports a WHERE a.faa=f.dest)
    UNION ALL
    SELECT 'R5','unmatched_carrier',COUNT_BIG(*),0,'PASS',N'Tra cuu hang bay'
    FROM staging.flights f WHERE NOT EXISTS(SELECT 1 FROM staging.airlines a WHERE a.carrier=f.carrier)
    UNION ALL
    SELECT 'R5','unmatched_origin',COUNT_BIG(*),0,'PASS',N'Tra cuu san bay di'
    FROM staging.flights f WHERE NOT EXISTS(SELECT 1 FROM staging.airports a WHERE a.faa=f.origin);

    UPDATE @Q SET result='WARN' WHERE expected IS NOT NULL AND observed<>expected;
    -- VALIDATION/SUCCEEDED means the audit ran successfully. Rule warnings are
    -- represented inside the JSON message, not falsely marked as runtime errors.
    BEGIN TRY
        BEGIN TRANSACTION;
        INSERT INTO meta.event_log(run_id,package_key,event_type_key,status_key,message)
        SELECT @RunId,@PackageKey,4,2,
          (SELECT q.rule_code,q.check_name,q.observed,q.expected,q.result,q.detail
           FROM @Q q WHERE q.rule_code=r.rule_code FOR JSON PATH)
        FROM (SELECT DISTINCT rule_code FROM @Q)r;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;

    IF @EmitJson=1
      SELECT CONVERT(VARCHAR(36),@RunId) AS audit_run_id,@PackageName AS package_name,
             CONVERT(VARCHAR(33),SYSUTCDATETIME(),126) AS checked_at_utc,
             JSON_QUERY((SELECT rule_code,check_name,observed,expected,result,detail
                         FROM @Q ORDER BY rule_code,check_name FOR JSON PATH)) AS checks
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
END;
GO
