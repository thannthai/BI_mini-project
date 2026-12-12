/* TV1: run this file ONCE in SSMS to install the monthly-load helpers.
   It does NOT load, truncate or delete staging data, and never resets LSET.
   Existing Full Load data can be used to test duplicate prevention first.
   Install sql/25 first. SSIS keeps an exclusive session lock across both data flows.
   Expected counts refer to the supplied 2013 CSV snapshot, local year/month.
*/
USE NYCFlightsBI;
GO
IF OBJECT_ID(N'meta.batch_control', N'U') IS NULL
CREATE TABLE meta.batch_control (
    batch_month TINYINT NOT NULL CONSTRAINT PK_meta_batch_control PRIMARY KEY,
    batch_start DATE NOT NULL,
    batch_end_exclusive DATE NOT NULL,
    expected_weather INT NOT NULL,
    expected_flights INT NOT NULL
);
GO
INSERT INTO meta.batch_control
    (batch_month,batch_start,batch_end_exclusive,expected_weather,expected_flights)
SELECT v.m,DATEFROMPARTS(2013,v.m,1),DATEADD(MONTH,1,DATEFROMPARTS(2013,v.m,1)),v.w,v.f
FROM (VALUES
 (1,2226,27004),(2,2010,24951),(3,2227,28834),(4,2159,28330),
 (5,2232,28796),(6,2160,28243),(7,2228,29425),(8,2217,29327),
 (9,2159,27574),(10,2212,28889),(11,2141,27268),(12,2144,28135)
) v(m,w,f)
WHERE NOT EXISTS (SELECT 1 FROM meta.batch_control b WHERE b.batch_month=v.m);
GO
-- Nonunique lookup indexes improve anti-join performance without rejecting
-- source duplicates at staging. Duplicate checks remain explicit below.
IF NOT EXISTS (SELECT 1 FROM sys.indexes
               WHERE object_id=OBJECT_ID(N'staging.weather') AND name=N'IX_weather_natural_key')
CREATE INDEX IX_weather_natural_key ON staging.weather(origin,time_hour);
IF NOT EXISTS (SELECT 1 FROM sys.indexes
               WHERE object_id=OBJECT_ID(N'staging.flights') AND name=N'IX_flights_natural_key')
CREATE INDEX IX_flights_natural_key
ON staging.flights(year,month,day,carrier,flight,origin,sched_dep_time);
GO
CREATE OR ALTER PROCEDURE meta.usp_begin_incremental
    @BatchMonth INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @BatchStart DATE,@BatchEnd DATE,@PackageKey INT,
            @WeatherFlow INT,@FlightsFlow INT,@WeatherLset DATE,@FlightsLset DATE;
    SELECT @BatchStart=batch_start,@BatchEnd=batch_end_exclusive
    FROM meta.batch_control WHERE batch_month=@BatchMonth;
    IF @BatchStart IS NULL
        THROW 50101, 'BatchMonth must identify a configured month (1-12)', 1;

    SELECT @PackageKey=package_key FROM meta.package
    WHERE package_name='02_IncrementalLoad.dtsx';
    SELECT @WeatherFlow=data_flow_key,@WeatherLset=lset FROM meta.data_flow
    WHERE flow_name='inc_weather' AND package_key=@PackageKey AND load_mode='INCREMENTAL';
    SELECT @FlightsFlow=data_flow_key,@FlightsLset=lset FROM meta.data_flow
    WHERE flow_name='inc_flights' AND package_key=@PackageKey AND load_mode='INCREMENTAL';
    IF @PackageKey IS NULL OR @WeatherFlow IS NULL OR @FlightsFlow IS NULL
        THROW 50102, 'Incremental metadata configuration is missing', 1;
    IF @WeatherLset IS NULL OR @FlightsLset IS NULL OR @WeatherLset<>@FlightsLset
        THROW 50103, 'Weather and flights checkpoints are missing or inconsistent', 1;
    IF @BatchStart>@WeatherLset
        THROW 50104, 'Cannot skip a month ahead of the checkpoint', 1;
    IF @BatchStart<@WeatherLset AND @BatchEnd>@WeatherLset
        THROW 50105, 'Checkpoint is not aligned with a complete monthly batch', 1;

    DECLARE @RunId UNIQUEIDENTIFIER=NEWID();
    BEGIN TRY
        BEGIN TRANSACTION;
        INSERT INTO meta.event_log
          (run_id,package_key,event_type_key,status_key,batch_start,batch_end_exclusive,message)
        VALUES
          (@RunId,@PackageKey,1,1,@BatchStart,@BatchEnd,N'Bat dau Incremental Load theo thang');
        UPDATE meta.data_flow
        SET cet=IIF(lset>@BatchEnd,lset,@BatchEnd),last_status_key=1,last_started_at_utc=SYSUTCDATETIME(),
            last_finished_at_utc=NULL,last_rows_inserted=NULL
        WHERE data_flow_key IN (@WeatherFlow,@FlightsFlow);
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
    SELECT CONVERT(VARCHAR(36),@RunId) AS run_id;
END;
GO
CREATE OR ALTER PROCEDURE meta.usp_commit_incremental
    @RunIdText VARCHAR(36),
    @BatchMonth INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @RunId UNIQUEIDENTIFIER=TRY_CONVERT(UNIQUEIDENTIFIER,@RunIdText),
            @PackageKey INT,@WeatherFlow INT,@FlightsFlow INT,
            @BatchStart DATE,@BatchEnd DATE,@ExpectedWeather INT,@ExpectedFlights INT,
            @ReadWeather BIGINT,@ReadFlights BIGINT,
            @UpdatedWeather BIGINT=0,@UpdatedFlights BIGINT=0,
            @InsertedWeather BIGINT=0,@InsertedFlights BIGINT=0,
            @WeatherLset DATE,@FlightsLset DATE;
    SELECT @BatchStart=batch_start,@BatchEnd=batch_end_exclusive,
           @ExpectedWeather=expected_weather,@ExpectedFlights=expected_flights
    FROM meta.batch_control WHERE batch_month=@BatchMonth;
    SELECT @PackageKey=package_key FROM meta.package
    WHERE package_name='02_IncrementalLoad.dtsx';
    SELECT @WeatherFlow=data_flow_key FROM meta.data_flow
    WHERE flow_name='inc_weather' AND package_key=@PackageKey;
    SELECT @FlightsFlow=data_flow_key FROM meta.data_flow
    WHERE flow_name='inc_flights' AND package_key=@PackageKey;
    IF @RunId IS NULL OR @BatchStart IS NULL OR @PackageKey IS NULL
       OR @WeatherFlow IS NULL OR @FlightsFlow IS NULL
        THROW 50110, 'Missing RunId, batch or incremental metadata', 1;
    IF NOT EXISTS (
        SELECT 1 FROM meta.event_log WHERE run_id=@RunId AND package_key=@PackageKey
        AND event_type_key=1 AND batch_start=@BatchStart AND batch_end_exclusive=@BatchEnd
    )
        THROW 50111, 'RunId does not match this monthly START event', 1;
    IF EXISTS (SELECT 1 FROM meta.event_log WHERE run_id=@RunId
               AND package_key=@PackageKey AND event_type_key IN (2,3))
        THROW 50112, 'This run already finished; rerun the whole package with a new RunId', 1;

    BEGIN TRY
        BEGIN TRANSACTION;
        SELECT @WeatherLset=lset FROM meta.data_flow WITH (UPDLOCK,HOLDLOCK)
        WHERE data_flow_key=@WeatherFlow;
        SELECT @FlightsLset=lset FROM meta.data_flow WITH (UPDLOCK,HOLDLOCK)
        WHERE data_flow_key=@FlightsFlow;
        IF @WeatherLset IS NULL OR @FlightsLset IS NULL OR @WeatherLset<>@FlightsLset
            THROW 50113, 'Checkpoints changed or became inconsistent', 1;
        IF @BatchStart>@WeatherLset OR (@BatchStart<@WeatherLset AND @BatchEnd>@WeatherLset)
            THROW 50114, 'Batch is not the next month or an already completed month', 1;

        SELECT @ReadWeather=COUNT_BIG(*) FROM staging.weather_batch;
        SELECT @ReadFlights=COUNT_BIG(*) FROM staging.flights_batch;
        IF @ReadWeather<>@ExpectedWeather OR @ReadFlights<>@ExpectedFlights
            THROW 50115, 'Batch counts differ from CSV controls; nothing was committed', 1;
        IF EXISTS (SELECT 1 FROM staging.weather_batch WHERE year<>2013 OR month<>@BatchMonth)
           OR EXISTS (SELECT 1 FROM staging.flights_batch WHERE year<>2013 OR month<>@BatchMonth)
            THROW 50116, 'Batch buffers contain data from another month', 1;
        IF EXISTS (SELECT 1 FROM staging.weather_batch GROUP BY origin,time_hour HAVING COUNT(*)>1)
           OR EXISTS (SELECT 1 FROM staging.flights_batch
                      GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT(*)>1)
            THROW 50117, 'Batch buffers contain duplicate natural keys', 1;

        -- EXCEPT compares nullable fields without treating two NULLs as different.
        IF EXISTS (SELECT 1 FROM staging.weather_batch b JOIN staging.weather t
                   ON t.origin=b.origin AND t.time_hour=b.time_hour
                   WHERE t.year<>b.year OR t.month<>b.month)
            THROW 50119, 'Weather key moved to another month. Review the source snapshot.', 1;
        UPDATE t SET day=b.day,hour=b.hour,temp=b.temp,dewp=b.dewp,humid=b.humid,
            wind_dir=b.wind_dir,wind_speed=b.wind_speed,wind_gust=b.wind_gust,
            precip=b.precip,pressure=b.pressure,visib=b.visib
        FROM staging.weather t JOIN staging.weather_batch b
            ON t.origin=b.origin AND t.time_hour=b.time_hour
        WHERE EXISTS (
            SELECT b.day,b.hour,b.temp,b.dewp,b.humid,b.wind_dir,b.wind_speed,b.wind_gust,b.precip,b.pressure,b.visib
            EXCEPT
            SELECT t.day,t.hour,t.temp,t.dewp,t.humid,t.wind_dir,t.wind_speed,t.wind_gust,t.precip,t.pressure,t.visib
        );
        SET @UpdatedWeather=@@ROWCOUNT;
        INSERT INTO staging.weather
          (origin,year,month,day,hour,temp,dewp,humid,wind_dir,wind_speed,
           wind_gust,precip,pressure,visib,time_hour)
        SELECT b.origin,b.year,b.month,b.day,b.hour,b.temp,b.dewp,b.humid,b.wind_dir,
               b.wind_speed,b.wind_gust,b.precip,b.pressure,b.visib,b.time_hour
        FROM staging.weather_batch b
        WHERE NOT EXISTS (SELECT 1 FROM staging.weather t WITH (UPDLOCK,HOLDLOCK)
                          WHERE t.origin=b.origin AND t.time_hour=b.time_hour);
        SET @InsertedWeather=@@ROWCOUNT;

        UPDATE t SET dep_time=b.dep_time,dep_delay=b.dep_delay,arr_time=b.arr_time,
            sched_arr_time=b.sched_arr_time,arr_delay=b.arr_delay,tailnum=b.tailnum,dest=b.dest,
            air_time=b.air_time,distance=b.distance,hour=b.hour,minute=b.minute,time_hour=b.time_hour
        FROM staging.flights t JOIN staging.flights_batch b
          ON t.year=b.year AND t.month=b.month AND t.day=b.day AND t.carrier=b.carrier
         AND t.flight=b.flight AND t.origin=b.origin AND t.sched_dep_time=b.sched_dep_time
        WHERE EXISTS (
            SELECT b.dep_time,b.dep_delay,b.arr_time,b.sched_arr_time,b.arr_delay,b.tailnum,b.dest,
                   b.air_time,b.distance,b.hour,b.minute,b.time_hour
            EXCEPT
            SELECT t.dep_time,t.dep_delay,t.arr_time,t.sched_arr_time,t.arr_delay,t.tailnum,t.dest,
                   t.air_time,t.distance,t.hour,t.minute,t.time_hour
        );
        SET @UpdatedFlights=@@ROWCOUNT;

        INSERT INTO staging.flights
          (year,month,day,dep_time,sched_dep_time,dep_delay,arr_time,sched_arr_time,
           arr_delay,carrier,flight,tailnum,origin,dest,air_time,distance,hour,minute,time_hour)
        SELECT b.year,b.month,b.day,b.dep_time,b.sched_dep_time,b.dep_delay,b.arr_time,
               b.sched_arr_time,b.arr_delay,b.carrier,b.flight,b.tailnum,b.origin,b.dest,
               b.air_time,b.distance,b.hour,b.minute,b.time_hour
        FROM staging.flights_batch b
        WHERE NOT EXISTS (SELECT 1 FROM staging.flights t WITH (UPDLOCK,HOLDLOCK)
                          WHERE t.year=b.year AND t.month=b.month AND t.day=b.day
                          AND t.carrier=b.carrier AND t.flight=b.flight
                          AND t.origin=b.origin AND t.sched_dep_time=b.sched_dep_time);
        SET @InsertedFlights=@@ROWCOUNT;

        IF (SELECT COUNT_BIG(*) FROM staging.weather WHERE year=2013 AND month=@BatchMonth)<>@ExpectedWeather
           OR (SELECT COUNT_BIG(*) FROM staging.flights WHERE year=2013 AND month=@BatchMonth)<>@ExpectedFlights
            THROW 50118, 'Target month counts are inconsistent; rolling back', 1;

        -- Manual commits without a manifest invalidate the cache for this month.
        DECLARE @manifest nvarchar(4000)=CONVERT(nvarchar(4000),SESSION_CONTEXT(N'tv1_manifest'));
        DELETE FROM meta.file_registry WHERE source_key IN
            (CONCAT('flights_',@BatchMonth),CONCAT('weather_',@BatchMonth));
        IF @manifest IS NOT NULL
            INSERT meta.file_registry(source_key,sha256,run_id)
            SELECT [key],value,@RunId FROM OPENJSON(@manifest)
            WHERE [key] IN (CONCAT('flights_',@BatchMonth),CONCAT('weather_',@BatchMonth));

        UPDATE meta.data_flow
        SET lset=CASE WHEN lset<@BatchEnd THEN @BatchEnd ELSE lset END,
            cet=IIF(lset>@BatchEnd,lset,@BatchEnd),last_status_key=2,last_finished_at_utc=SYSUTCDATETIME(),
            last_rows_inserted=CASE WHEN data_flow_key=@WeatherFlow
                                   THEN @InsertedWeather ELSE @InsertedFlights END
        WHERE data_flow_key IN (@WeatherFlow,@FlightsFlow);

        INSERT INTO meta.event_log
          (run_id,package_key,data_flow_key,event_type_key,status_key,batch_start,
           batch_end_exclusive,rows_read,rows_inserted,rows_rejected,message)
        VALUES
          (@RunId,@PackageKey,@WeatherFlow,2,2,@BatchStart,@BatchEnd,
           @ReadWeather,@InsertedWeather,0,
           (SELECT @UpdatedWeather AS rows_updated,
                   @ReadWeather-@InsertedWeather-@UpdatedWeather AS rows_unchanged FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)),
          (@RunId,@PackageKey,@FlightsFlow,2,2,@BatchStart,@BatchEnd,
           @ReadFlights,@InsertedFlights,0,
           (SELECT @UpdatedFlights AS rows_updated,
                   @ReadFlights-@InsertedFlights-@UpdatedFlights AS rows_unchanged FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)),
          (@RunId,@PackageKey,NULL,2,2,@BatchStart,@BatchEnd,
           @ReadWeather+@ReadFlights,@InsertedWeather+@InsertedFlights,0,
           CONCAT('Committed both tables | updated=',@UpdatedWeather+@UpdatedFlights));
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        DECLARE @ErrorText NVARCHAR(4000)=ERROR_MESSAGE();
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        INSERT INTO meta.event_log
          (run_id,package_key,event_type_key,status_key,batch_start,batch_end_exclusive,message)
        VALUES (@RunId,@PackageKey,3,3,@BatchStart,@BatchEnd,@ErrorText);
        UPDATE meta.data_flow
        SET last_status_key=3,last_finished_at_utc=SYSUTCDATETIME()
        WHERE data_flow_key IN (@WeatherFlow,@FlightsFlow);
        THROW;
    END CATCH;
END;
GO
SELECT name FROM sys.procedures
WHERE schema_id=SCHEMA_ID(N'meta')
  AND name IN ('usp_begin_incremental','usp_commit_incremental');
SELECT * FROM meta.batch_control ORDER BY batch_month;
