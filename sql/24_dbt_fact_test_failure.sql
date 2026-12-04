-- Chạy trong database đã chọn và xác minh bằng SELECT DB_NAME().
IF OBJECT_ID(N'meta.event_log', N'U') IS NULL
BEGIN
    THROW 51012, 'Install the base ETL metadata before adding dbt Fact test history.', 1;
END;

IF OBJECT_ID(N'meta.dbt_fact_test_failure', N'U') IS NULL
BEGIN
    CREATE TABLE meta.dbt_fact_test_failure (
        event_log_key BIGINT NOT NULL,
        rule_name SYSNAME NOT NULL,
        flight_key BINARY(16) NOT NULL,
        flight_date DATE NULL,
        CONSTRAINT PK_dbt_fact_test_failure PRIMARY KEY (event_log_key, flight_key),
        CONSTRAINT FK_dbt_fact_test_failure_event FOREIGN KEY (event_log_key)
            REFERENCES meta.event_log (event_log_key)
    );
END;
