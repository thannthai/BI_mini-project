/* Install in the chosen target database after 01, 03, 09, 17, 18 and 12, before 04 and 22.
   No data reset. One retained OLE DB session owns the shared buffers per package. */
IF OBJECT_ID('meta.file_registry','U') IS NULL
CREATE TABLE meta.file_registry (
    source_key varchar(32) NOT NULL PRIMARY KEY,
    sha256 char(64) NOT NULL,
    run_id uniqueidentifier NOT NULL,
    applied_at_utc datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO
CREATE OR ALTER PROCEDURE meta.usp_lock_etl
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @result int;
    EXEC @result = sys.sp_getapplock @Resource='NYCFlightsBI.SSIS',
        @LockMode='Exclusive', @LockOwner='Session', @LockTimeout=0;
    IF @result<0 THROW 50701,'Another SSIS load owns the staging buffers.',1;
    SELECT LEFT(CONVERT(varchar(64),HASHBYTES('SHA2_256',
           CONCAT(CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')),N'/',DB_NAME())),2),32) AS cache_key;
END;
GO
CREATE OR ALTER PROCEDURE meta.usp_plan_sources
    @manifest nvarchar(4000), @through int, @full int
AS
BEGIN
    SET NOCOUNT ON;
    IF ISNULL(APPLOCK_MODE('public','NYCFlightsBI.SSIS','Session'),'') <> 'Exclusive'
        THROW 50702,'ETL session lost. Check RetainSameConnection.',1;
    IF ISNULL(ISJSON(@manifest),0)<>1 THROW 50703,'Missing CSV manifest from Execute Process Task.',1;
    DECLARE @error nvarchar(1500)=JSON_VALUE(@manifest,'$.error');
    IF @error IS NOT NULL THROW 50704,@error,1;
    IF @through NOT BETWEEN 1 AND 12 THROW 50705,'ThroughMonth must be 1 to 12.',1;

    DECLARE @sources TABLE (source_key varchar(32) PRIMARY KEY, digest varchar(64));
    IF EXISTS (SELECT 1 FROM OPENJSON(@manifest)
               WHERE type<>1 OR DATALENGTH(value)<>128 OR value COLLATE Latin1_General_100_BIN2 LIKE '%[^A-F0-9]%')
        THROW 50706,'Invalid SHA-256 digest.',1;
    INSERT @sources SELECT [key],value FROM OPENJSON(@manifest);
    IF (SELECT COUNT(*) FROM @sources)<>29 OR EXISTS (
        SELECT name FROM (VALUES ('airlines'),('airports'),('planes'),('flights'),('weather')) v(name)
        EXCEPT SELECT source_key FROM @sources
    ) OR EXISTS (
        SELECT CONCAT(v.name,'_',b.batch_month) FROM meta.batch_control b
        CROSS JOIN (VALUES ('flights'),('weather')) v(name)
        EXCEPT SELECT source_key FROM @sources
    ) THROW 50707,'Incomplete CSV manifest.',1;
    EXEC sys.sp_set_session_context @key=N'tv1_manifest',@value=@manifest;
    IF @full=1 RETURN;

    DECLARE @lset date=(SELECT lset FROM meta.data_flow WHERE flow_name='inc_weather'),
            @other date=(SELECT lset FROM meta.data_flow WHERE flow_name='inc_flights');
    IF @lset IS NULL OR @other IS NULL OR @lset<>@other OR DAY(@lset)<>1
       OR @lset NOT BETWEEN '20130101' AND '20140101'
        THROW 50310,'Invalid or inconsistent monthly checkpoints.',1;
    -- A monthly digest is trusted only after the corresponding two-table commit.
    DECLARE @mask varchar(13);
    ;WITH plan_rows AS (
    SELECT b.batch_month, CASE WHEN b.batch_month<=@through AND
       (b.batch_start>=@lset OR EXISTS (
         SELECT 1 FROM @sources s LEFT JOIN meta.file_registry r ON r.source_key=s.source_key
         WHERE s.source_key IN (CONCAT('weather_',b.batch_month),CONCAT('flights_',b.batch_month))
           AND (r.sha256 IS NULL OR r.sha256<>s.digest))
        OR ISNULL(f.n,0)<>b.expected_flights OR ISNULL(w.n,0)<>b.expected_weather)
        THEN '1' ELSE '0' END AS selected
    FROM meta.batch_control b
    LEFT JOIN (SELECT month,COUNT_BIG(*) n FROM staging.flights WHERE year=2013 GROUP BY month) f ON f.month=b.batch_month
    LEFT JOIN (SELECT month,COUNT_BIG(*) n FROM staging.weather WHERE year=2013 GROUP BY month) w ON w.month=b.batch_month
    )
    SELECT @mask=STRING_AGG(selected,'') WITHIN GROUP (ORDER BY batch_month) FROM plan_rows;
    IF ISNULL(LEN(@mask),0)<>12 THROW 50708,'Incomplete 2013 batch controls.',1;
    INSERT meta.event_log(run_id,package_key,event_type_key,status_key,event_category,message)
    SELECT NEWID(),package_key,4,2,'ETL',
           CONCAT(IIF(@mask='000000000000','SKIP monthly data','PLAN monthly data'),
                  ' | Jan-Dec=',@mask,' | through=',@through,' | watermark=',CONVERT(char(10),@lset,23))
    FROM meta.package WHERE package_name='02_IncrementalLoad.dtsx';
    SELECT CHARINDEX('1',@mask+'1') AS first_month, @mask+'0' AS month_mask;
END;
GO
CREATE OR ALTER PROCEDURE meta.usp_publish_full @run_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT=0 OR ISNULL(APPLOCK_MODE('public','NYCFlightsBI.SSIS','Session'),'')<>'Exclusive'
        THROW 50709,'Publish requires the ETL lock and an open transaction.',1;
    DECLARE @manifest nvarchar(4000)=CONVERT(nvarchar(4000),SESSION_CONTEXT(N'tv1_manifest'));
    IF @manifest IS NULL THROW 50710,'Missing source digests.',1;

    -- The caller commits the five replacements, registry and success events together.
    TRUNCATE TABLE staging.airlines;
    TRUNCATE TABLE staging.airports;
    TRUNCATE TABLE staging.planes;
    TRUNCATE TABLE staging.weather;
    TRUNCATE TABLE staging.flights;
    INSERT staging.airlines SELECT * FROM staging.airlines_full;
    INSERT staging.airports SELECT * FROM staging.airports_full;
    INSERT staging.planes SELECT * FROM staging.planes_full;
    INSERT staging.weather SELECT * FROM staging.weather_full;
    INSERT staging.flights SELECT * FROM staging.flights_full;
    DELETE r FROM meta.file_registry r JOIN OPENJSON(@manifest) s ON s.[key] COLLATE DATABASE_DEFAULT=r.source_key;
    INSERT meta.file_registry(source_key,sha256,run_id)
    SELECT [key],value,@run_id FROM OPENJSON(@manifest) WHERE [key] NOT IN ('weather','flights');
END;
GO
