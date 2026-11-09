/* Install in SSMS. No staging data or checkpoint is changed by installation.
   SSIS OnError task SQL:
       EXEC meta.usp_log_incremental_error ?, ?, ?, ?;
   Input parameters (in order):
     0 User::RunId                 VARCHAR(36)
     1 System::ExecutionInstanceGUID VARCHAR(64)
     2 System::SourceName          NVARCHAR(256)
     3 System::ErrorDescription    NVARCHAR(4000)
   The logger records the first error per run. Commit errors already logged
   by usp_commit_incremental are not duplicated. Set DisableEventHandlers=True
   and TransactionOption=NotSupported on the SSIS logger task.
*/
USE NYCFlightsBI;
GO
CREATE OR ALTER PROCEDURE meta.usp_log_incremental_error
    @RunIdText VARCHAR(36),
    @ExecutionIdText VARCHAR(64),
    @SourceName NVARCHAR(256),
    @ErrorDescription NVARCHAR(4000)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @PackageKey INT=(SELECT package_key FROM meta.package
                            WHERE package_name='02_IncrementalLoad.dtsx');
    IF @PackageKey IS NULL
        THROW 50401, 'Incremental package metadata is missing; check SSIS execution output', 1;

    DECLARE @RunId UNIQUEIDENTIFIER=TRY_CONVERT(UNIQUEIDENTIFIER,@RunIdText),
            @ExecutionId UNIQUEIDENTIFIER=TRY_CONVERT(UNIQUEIDENTIFIER,
                REPLACE(REPLACE(@ExecutionIdText,'{',''),'}','')),
            @ActiveBatch BIT=0,@BatchStart DATE,@BatchEnd DATE;

    -- RunId can still belong to a completed earlier loop iteration. Do not
    -- attribute a new initialization failure to that successful monthly run.
    IF @RunId IS NOT NULL
       AND EXISTS (SELECT 1 FROM meta.event_log
                   WHERE run_id=@RunId AND package_key=@PackageKey AND event_type_key=1)
       AND NOT EXISTS (SELECT 1 FROM meta.event_log
                       WHERE run_id=@RunId AND package_key=@PackageKey AND event_type_key=2)
    BEGIN
        SET @ActiveBatch=1;
        SELECT TOP (1) @BatchStart=batch_start,@BatchEnd=batch_end_exclusive
        FROM meta.event_log
        WHERE run_id=@RunId AND package_key=@PackageKey AND event_type_key=1
        ORDER BY event_log_key DESC;
    END
    ELSE
    BEGIN
        -- A package-level failure before a monthly START uses the execution GUID.
        -- No fake monthly START is generated, and completed flow states are preserved.
        SET @RunId=COALESCE(@ExecutionId,NEWID());
    END;

    BEGIN TRY
        BEGIN TRANSACTION;
        IF EXISTS (SELECT 1 FROM meta.event_log WITH (UPDLOCK,HOLDLOCK)
                   WHERE run_id=@RunId AND package_key=@PackageKey AND event_type_key=3)
        BEGIN
            COMMIT TRANSACTION;
            RETURN;
        END;

        INSERT INTO meta.event_log
          (run_id,package_key,event_type_key,status_key,batch_start,batch_end_exclusive,message)
        VALUES
          (@RunId,@PackageKey,3,3,@BatchStart,@BatchEnd,
           CONCAT(N'Task: ',@SourceName,N' | Error: ',@ErrorDescription));

        IF @ActiveBatch=1
            UPDATE meta.data_flow
            SET last_status_key=3,last_finished_at_utc=SYSUTCDATETIME()
            WHERE package_key=@PackageKey
              AND flow_name IN ('inc_weather','inc_flights');
        -- Deliberately leave LSET unchanged, including on pre-commit data-flow failure.
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO
SELECT SCHEMA_NAME(schema_id) AS schema_name,name AS procedure_name
FROM sys.procedures
WHERE schema_id=SCHEMA_ID(N'meta') AND name=N'usp_log_incremental_error';
