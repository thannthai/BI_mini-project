/* Run manually in SSMS BEFORE resetting the Incremental demo.
   Saves a database-local snapshot, not a .bak backup.
   Does not clear staging and never overwrites an existing snapshot.
   Run while no SSIS/dbt load is using these tables.
*/
USE NYCFlightsBI;
GO
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF SCHEMA_ID(N'demo_backup') IS NULL
    EXEC(N'CREATE SCHEMA demo_backup AUTHORIZATION dbo');

IF OBJECT_ID(N'demo_backup.weather_full',N'U') IS NOT NULL
   OR OBJECT_ID(N'demo_backup.flights_full',N'U') IS NOT NULL
   OR OBJECT_ID(N'demo_backup.incremental_checkpoint',N'U') IS NOT NULL
   OR OBJECT_ID(N'demo_backup.demo_control',N'U') IS NOT NULL
    THROW 50201, 'A demo snapshot already exists; it was not overwritten', 1;

BEGIN TRY
    BEGIN TRANSACTION;
    IF (SELECT COUNT_BIG(*) FROM staging.weather WITH (TABLOCK,HOLDLOCK))<>26115
       OR (SELECT COUNT_BIG(*) FROM staging.flights WITH (TABLOCK,HOLDLOCK))<>336776
        THROW 50202, 'Expected a complete Full Load before taking the demo snapshot', 1;
    IF (SELECT COUNT(*) FROM meta.data_flow
        WHERE flow_name IN ('inc_weather','inc_flights'))<>2
        THROW 50203, 'The two incremental metadata rows are missing', 1;

    SELECT * INTO demo_backup.weather_full FROM staging.weather;
    SELECT * INTO demo_backup.flights_full FROM staging.flights;
    SELECT data_flow_key,flow_name,lset,cet,last_status_key,
           last_started_at_utc,last_finished_at_utc,last_rows_inserted
    INTO demo_backup.incremental_checkpoint
    FROM meta.data_flow WHERE flow_name IN ('inc_weather','inc_flights');

    CREATE TABLE demo_backup.demo_control (
        snapshot_key INT NOT NULL PRIMARY KEY CHECK(snapshot_key=1),
        snapshot_at_utc DATETIME2(0) NOT NULL,
        reset_at_utc DATETIME2(0) NULL
    );
    INSERT INTO demo_backup.demo_control(snapshot_key,snapshot_at_utc,reset_at_utc)
    VALUES (1,SYSUTCDATETIME(),NULL);

    IF (SELECT COUNT_BIG(*) FROM demo_backup.weather_full)<>26115
       OR (SELECT COUNT_BIG(*) FROM demo_backup.flights_full)<>336776
        THROW 50204, 'Snapshot count check failed', 1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT 'demo_backup.weather_full' AS table_name,COUNT_BIG(*) AS rows_saved
FROM demo_backup.weather_full
UNION ALL
SELECT 'demo_backup.flights_full',COUNT_BIG(*) FROM demo_backup.flights_full;
SELECT * FROM demo_backup.incremental_checkpoint;
SELECT * FROM demo_backup.demo_control;
