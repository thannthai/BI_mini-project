/* SSMS: mở một cửa sổ query mới, kết nối BI_LAB, nhấn F5 cho toàn bộ file. */
USE [NYCFlightsBI_MetaTest2];
GO
IF DB_NAME() <> N'NYCFlightsBI_MetaTest2' OR @@TRANCOUNT <> 0
    THROW 50510,'Open a fresh query on NYCFlightsBI_MetaTest2 for this demo',1;
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @BaselineRun VARCHAR(36)=CONVERT(VARCHAR(36),NEWID()),
        @TrialRun VARCHAR(36)=CONVERT(VARCHAR(36),NEWID()),
        @RuleKey INT, @OriginalThreshold VARCHAR(50);
BEGIN TRY
    BEGIN TRANSACTION;
    SELECT TOP (1) @RuleKey=rule_key, @OriginalThreshold=threshold
    FROM meta.dq_rule WITH (UPDLOCK, HOLDLOCK)
    WHERE rule_code='R4' AND [status]='A' AND valid_to IS NULL
      AND valid_from<=CONVERT(DATE,SYSUTCDATETIME())
    ORDER BY valid_from DESC, rule_key DESC;
    IF @OriginalThreshold IS NULL OR TRY_CONVERT(FLOAT,@OriginalThreshold) IS NULL
       OR TRY_CONVERT(FLOAT,@OriginalThreshold)<>200
        THROW 50511,'This demo expects an active R4 with a starting threshold of 200 mph',1;

    -- Cả hai lượt gọi cùng procedure và đọc cùng bảng staging.weather.
    EXEC meta.usp_quality_audit @RunIdText=@BaselineRun;
    UPDATE meta.dq_rule SET threshold='40' WHERE rule_key=@RuleKey;
    EXEC meta.usp_quality_audit @RunIdText=@TrialRun;

    -- Đọc ngưỡng, số dòng và kết quả từ log của đúng hai lượt audit.
    SELECT l.rule_key,
           TRY_CONVERT(FLOAT,JSON_VALUE(l.message,'$.checks[0].threshold_mph')) AS threshold_mph,
           TRY_CONVERT(BIGINT,JSON_VALUE(l.message,'$.checks[0].observed')) AS flagged_rows,
           JSON_VALUE(l.message,'$.checks[0].result') AS audit_result
    FROM meta.event_log AS l
    WHERE l.run_id IN (CONVERT(UNIQUEIDENTIFIER,@BaselineRun),CONVERT(UNIQUEIDENTIFIER,@TrialRun))
      AND l.rule_key=@RuleKey
    ORDER BY CASE WHEN l.run_id=CONVERT(UNIQUEIDENTIFIER,@BaselineRun) THEN 1 ELSE 2 END;

    ROLLBACK TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT threshold AS restored_threshold_mph,
       (SELECT COUNT(*) FROM meta.event_log
        WHERE run_id IN (CONVERT(UNIQUEIDENTIFIER,@BaselineRun),CONVERT(UNIQUEIDENTIFIER,@TrialRun))) AS remaining_demo_events
FROM meta.dq_rule WHERE rule_key=@RuleKey;
