/* EXPLICIT ONE-TIME DEMO RESET. Run manually ONLY AFTER script 05 succeeds.
   Clears staging.weather/flights and their batch buffers, then resets only
   inc_weather/inc_flights checkpoints. The three small staging tables,
   dw, source CSVs, existing audit history and demo snapshots are preserved.
   Do not run any SSIS/dbt job concurrently. Do not run Full Load afterward
   while collecting evidence of new monthly inserts.
*/
USE NYCFlightsBI;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF OBJECT_ID(N'demo_backup.demo_control',N'U') IS NULL
   OR OBJECT_ID(N'demo_backup.weather_full',N'U') IS NULL
   OR OBJECT_ID(N'demo_backup.flights_full',N'U') IS NULL
   OR OBJECT_ID(N'demo_backup.incremental_checkpoint',N'U') IS NULL
    THROW 50210, 'Run the snapshot script 05 first; no data was cleared', 1;

DECLARE @PackageKey INT=(SELECT package_key FROM meta.package
                        WHERE package_name='02_IncrementalLoad.dtsx');
IF @PackageKey IS NULL
    THROW 50211, 'Incremental package metadata is missing', 1;

BEGIN TRY
    BEGIN TRANSACTION;
    IF NOT EXISTS (SELECT 1 FROM demo_backup.demo_control WITH (UPDLOCK,HOLDLOCK)
                   WHERE snapshot_key=1 AND reset_at_utc IS NULL)
        THROW 50212, 'This demo has already been reset; repeated reset was blocked', 1;
    IF (SELECT COUNT_BIG(*) FROM demo_backup.weather_full)<>26115
       OR (SELECT COUNT_BIG(*) FROM demo_backup.flights_full)<>336776
        THROW 50213, 'The saved snapshot is incomplete; reset was blocked', 1;
    IF (SELECT COUNT(*) FROM meta.data_flow
        WHERE flow_name IN ('inc_weather','inc_flights') AND package_key=@PackageKey)<>2
        THROW 50214, 'The two incremental metadata rows are missing', 1;

    TRUNCATE TABLE staging.flights_batch;
    TRUNCATE TABLE staging.weather_batch;
    TRUNCATE TABLE staging.flights;
    TRUNCATE TABLE staging.weather;

    UPDATE meta.data_flow
    SET lset=CONVERT(DATE,'20130101',112),cet=NULL,last_status_key=NULL,
        last_started_at_utc=NULL,last_finished_at_utc=NULL,last_rows_inserted=NULL
    WHERE flow_name IN ('inc_weather','inc_flights') AND package_key=@PackageKey;

    UPDATE demo_backup.demo_control SET reset_at_utc=SYSUTCDATETIME()
    WHERE snapshot_key=1;
    INSERT INTO meta.event_log
      (run_id,package_key,event_type_key,status_key,message)
    VALUES (NEWID(),@PackageKey,4,2,
      N'DEMO_RESET: cleared weather/flights and buffers after saving demo_backup; checkpoints reset to 2013-01-01');
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT 'staging.weather' AS table_name,COUNT_BIG(*) AS actual_rows FROM staging.weather
UNION ALL SELECT 'staging.flights',COUNT_BIG(*) FROM staging.flights
UNION ALL SELECT 'demo_backup.weather_full',COUNT_BIG(*) FROM demo_backup.weather_full
UNION ALL SELECT 'demo_backup.flights_full',COUNT_BIG(*) FROM demo_backup.flights_full;
SELECT flow_name,lset,cet,last_status_key FROM meta.data_flow
WHERE flow_name IN ('inc_weather','inc_flights');
