/* TV1 starter script. Run manually in SSMS; no source files are modified.
   Database name NYCFlightsBI is proposed for this workspace.
   Existing tables are left unchanged. This is not a migration script.
   Metadata is the TV1 implementation contract created before the outline was available locally.
   See docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md for differences from the GitHub outline.
   Share this contract with TV2 and TV4 before extending it.
*/
USE master;
GO
IF DB_ID(N'NYCFlightsBI') IS NULL
    EXEC(N'CREATE DATABASE [NYCFlightsBI]');
GO
USE NYCFlightsBI;
GO
IF SCHEMA_ID(N'staging') IS NULL EXEC(N'CREATE SCHEMA staging AUTHORIZATION dbo');
IF SCHEMA_ID(N'dw') IS NULL EXEC(N'CREATE SCHEMA dw AUTHORIZATION dbo');
IF SCHEMA_ID(N'meta') IS NULL EXEC(N'CREATE SCHEMA meta AUTHORIZATION dbo');
GO
-- Source columns retained, except planes.year -> manufacture_year (PDF section 2.4).
-- No business CHECK/FK constraints in staging: log anomalies, let dbt handle them.
IF OBJECT_ID(N'staging.airlines', N'U') IS NULL
CREATE TABLE staging.airlines (
    carrier VARCHAR(2) NOT NULL,
    name VARCHAR(100) NOT NULL
);
IF OBJECT_ID(N'staging.airports', N'U') IS NULL
CREATE TABLE staging.airports (
    faa VARCHAR(3) NOT NULL,
    name VARCHAR(150) NOT NULL,
    lat FLOAT NOT NULL,
    lon FLOAT NOT NULL,
    alt INT NOT NULL,
    tz SMALLINT NOT NULL,
    dst VARCHAR(1) NOT NULL,
    tzone VARCHAR(100) NOT NULL
);
IF OBJECT_ID(N'staging.planes', N'U') IS NULL
CREATE TABLE staging.planes (
    tailnum VARCHAR(10) NOT NULL,
    manufacture_year SMALLINT NULL,
    type VARCHAR(100) NOT NULL,
    manufacturer VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    engines SMALLINT NOT NULL,
    seats SMALLINT NOT NULL,
    speed SMALLINT NULL,
    engine VARCHAR(100) NOT NULL
);
IF OBJECT_ID(N'staging.weather', N'U') IS NULL
CREATE TABLE staging.weather (
    origin VARCHAR(3) NOT NULL,
    year SMALLINT NOT NULL,
    month TINYINT NOT NULL,
    day TINYINT NOT NULL,
    hour TINYINT NOT NULL,
    temp FLOAT NULL,
    dewp FLOAT NULL,
    humid FLOAT NULL,
    wind_dir SMALLINT NULL,
    wind_speed FLOAT NULL,
    wind_gust FLOAT NULL,
    precip FLOAT NOT NULL,
    pressure FLOAT NULL,
    visib FLOAT NOT NULL,
    time_hour DATETIME2(0) NOT NULL -- UTC. Keep the name agreed for source joins.
);
IF OBJECT_ID(N'staging.flights', N'U') IS NULL
CREATE TABLE staging.flights (
    year SMALLINT NOT NULL,
    month TINYINT NOT NULL,
    day TINYINT NOT NULL,
    dep_time SMALLINT NULL,
    sched_dep_time SMALLINT NOT NULL,
    dep_delay SMALLINT NULL,
    arr_time SMALLINT NULL,
    sched_arr_time SMALLINT NOT NULL,
    arr_delay SMALLINT NULL,
    carrier VARCHAR(2) NOT NULL,
    flight SMALLINT NOT NULL,
    tailnum VARCHAR(10) NULL,
    origin VARCHAR(3) NOT NULL,
    dest VARCHAR(3) NOT NULL,
    air_time SMALLINT NULL,
    distance SMALLINT NOT NULL,
    hour TINYINT NOT NULL,
    minute TINYINT NOT NULL,
    time_hour DATETIME2(0) NOT NULL -- UTC; not the local date used for monthly batches.
);
GO
IF OBJECT_ID(N'meta.package', N'U') IS NULL
CREATE TABLE meta.package (
    package_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_package PRIMARY KEY,
    package_name VARCHAR(150) NOT NULL CONSTRAINT UQ_meta_package_name UNIQUE,
    description NVARCHAR(500) NULL
);
IF OBJECT_ID(N'meta.status', N'U') IS NULL
CREATE TABLE meta.status (
    status_key INT NOT NULL CONSTRAINT PK_meta_status PRIMARY KEY,
    status_code VARCHAR(30) NOT NULL CONSTRAINT UQ_meta_status_code UNIQUE
);
IF OBJECT_ID(N'meta.event_type', N'U') IS NULL
CREATE TABLE meta.event_type (
    event_type_key INT NOT NULL CONSTRAINT PK_meta_event_type PRIMARY KEY,
    event_code VARCHAR(30) NOT NULL CONSTRAINT UQ_meta_event_code UNIQUE
);
IF OBJECT_ID(N'meta.data_flow', N'U') IS NULL
CREATE TABLE meta.data_flow (
    data_flow_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_data_flow PRIMARY KEY,
    package_key INT NOT NULL REFERENCES meta.package(package_key),
    flow_name VARCHAR(150) NOT NULL CONSTRAINT UQ_meta_flow_name UNIQUE,
    source_name VARCHAR(260) NOT NULL,
    target_table VARCHAR(150) NOT NULL,
    load_mode VARCHAR(20) NOT NULL,
    lset DATE NULL, -- Exclusive upper boundary successfully processed; New York local date.
    cet DATE NULL,  -- Proposed exclusive upper boundary for the current batch.
    last_status_key INT NULL REFERENCES meta.status(status_key),
    last_started_at_utc DATETIME2(0) NULL,
    last_finished_at_utc DATETIME2(0) NULL,
    last_rows_inserted BIGINT NULL
);
IF OBJECT_ID(N'meta.event_log', N'U') IS NULL
CREATE TABLE meta.event_log (
    event_log_key BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_event_log PRIMARY KEY,
    run_id UNIQUEIDENTIFIER NOT NULL,
    package_key INT NOT NULL REFERENCES meta.package(package_key),
    data_flow_key INT NULL REFERENCES meta.data_flow(data_flow_key),
    event_type_key INT NOT NULL REFERENCES meta.event_type(event_type_key),
    status_key INT NOT NULL REFERENCES meta.status(status_key),
    event_at_utc DATETIME2(0) NOT NULL CONSTRAINT DF_meta_event_at DEFAULT SYSUTCDATETIME(),
    batch_start DATE NULL,
    batch_end_exclusive DATE NULL,
    rows_read BIGINT NULL,
    rows_inserted BIGINT NULL,
    rows_rejected BIGINT NULL,
    message NVARCHAR(MAX) NULL
);
-- Operational conversion errors only; this is NOT TV4's business-rule dq_reject.
IF OBJECT_ID(N'meta.ingest_error', N'U') IS NULL
CREATE TABLE meta.ingest_error (
    ingest_error_key BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ingest_error PRIMARY KEY,
    run_id UNIQUEIDENTIFIER NOT NULL,
    source_file VARCHAR(260) NOT NULL,
    error_code INT NULL,
    error_column INT NULL,
    raw_payload NVARCHAR(MAX) NULL,
    error_at_utc DATETIME2(0) NOT NULL CONSTRAINT DF_meta_error_at DEFAULT SYSUTCDATETIME()
);
GO
INSERT INTO meta.status(status_key,status_code)
SELECT v.k,v.c FROM (VALUES (1,'RUNNING'),(2,'SUCCEEDED'),(3,'FAILED')) v(k,c)
WHERE NOT EXISTS (SELECT 1 FROM meta.status t WHERE t.status_key=v.k);
INSERT INTO meta.event_type(event_type_key,event_code)
SELECT v.k,v.c FROM (VALUES (1,'START'),(2,'END'),(3,'ERROR'),(4,'VALIDATION')) v(k,c)
WHERE NOT EXISTS (SELECT 1 FROM meta.event_type t WHERE t.event_type_key=v.k);
INSERT INTO meta.package(package_name,description)
SELECT v.n,v.d FROM (VALUES
 ('01_FullLoad.dtsx',N'Full Load five CSV files into staging'),
 ('02_IncrementalLoad.dtsx',N'Monthly New York local-date batches; weather before flights')
) v(n,d)
WHERE NOT EXISTS (SELECT 1 FROM meta.package p WHERE p.package_name=v.n);
GO
INSERT INTO meta.data_flow(package_key,flow_name,source_name,target_table,load_mode,lset)
SELECT p.package_key,v.flow_name,v.source_name,v.target_table,v.load_mode,
       CASE WHEN v.load_mode='INCREMENTAL' THEN CONVERT(DATE,'20130101',112) END
FROM (VALUES
 ('01_FullLoad.dtsx','full_airlines','nyc_airlines.csv','staging.airlines','FULL'),
 ('01_FullLoad.dtsx','full_airports','nyc_airports.csv','staging.airports','FULL'),
 ('01_FullLoad.dtsx','full_planes','nyc_planes.csv','staging.planes','FULL'),
 ('01_FullLoad.dtsx','full_weather','nyc_weather.csv','staging.weather','FULL'),
 ('01_FullLoad.dtsx','full_flights','nyc_flights.csv','staging.flights','FULL'),
 ('02_IncrementalLoad.dtsx','inc_weather','nyc_weather.csv','staging.weather','INCREMENTAL'),
 ('02_IncrementalLoad.dtsx','inc_flights','nyc_flights.csv','staging.flights','INCREMENTAL')
) v(package_name,flow_name,source_name,target_table,load_mode)
JOIN meta.package p ON p.package_name=v.package_name
WHERE NOT EXISTS (SELECT 1 FROM meta.data_flow d WHERE d.flow_name=v.flow_name);
GO
SELECT DB_NAME() AS database_name;
SELECT s.name AS schema_name,t.name AS table_name
FROM sys.tables t JOIN sys.schemas s ON s.schema_id=t.schema_id
WHERE s.name IN ('staging','meta') ORDER BY s.name,t.name;
SELECT * FROM meta.data_flow ORDER BY data_flow_key;
