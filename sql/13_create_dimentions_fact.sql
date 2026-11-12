/*
  NYC FLIGHTS 2013 - TV2 / DATA WAREHOUSE DDL (SQL Server)
  -------------------------------------------------------
  Basis: Bao_cao_Mini_Project_BI_TV1_snapshot.pdf, Chapter 4,
         especially Sections 4.3, 4.4.1 and 4.4.4.

  PURPOSE: Define 7 dimension tables + 1 fact table in schema dw,
           plus 2 role-playing airport views.

  IMPORTANT:
  * This script only CREATES STRUCTURES. It does not load data.
  * The team's agreed production architecture uses dbt to CREATE and LOAD
    dw tables. Do not execute this DDL against the production NYCFlightsBI
    before dbt models; use it as SQL/SSDT design reference or run in an
    isolated test database instead.
  * No DROP / TRUNCATE / DELETE / data changes are performed.
  * All tables use explicit keys; FK constraints are left to dbt tests
    because dbt may rebuild/recreate tables during materialization.
  * Expected after dbt loading: 365,24,16,104,3323,26115,4 dimensions;
    336776 fact rows. These are not populated by this DDL.
*/

USE [NYCFlightsBI];
GO

IF SCHEMA_ID(N'dw') IS NULL
    EXEC(N'CREATE SCHEMA [dw] AUTHORIZATION [dbo]');
GO

-- 1. DIM_DATE: one day in 2013 (local New York scheduled departure date)
IF OBJECT_ID(N'dw.dim_date', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_date] (
        [date_key] INT NOT NULL CONSTRAINT [PK_dw_dim_date] PRIMARY KEY,
        [full_date] DATE NOT NULL,
        [year] SMALLINT NOT NULL,
        [quarter] TINYINT NOT NULL,
        [month] TINYINT NOT NULL,
        [month_name] NVARCHAR(20) NOT NULL,
        [day_of_month] TINYINT NOT NULL,
        [day_of_week] TINYINT NOT NULL,
        [day_name] NVARCHAR(20) NOT NULL,
        [is_weekend] BIT NOT NULL,
        [week_of_year] TINYINT NOT NULL
    );
END;
GO

-- 2. DIM_TIME_OF_DAY: 24 hours, 0..23
IF OBJECT_ID(N'dw.dim_time_of_day', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_time_of_day] (
        [sched_dep_hour_key] TINYINT NOT NULL CONSTRAINT [PK_dw_dim_time_of_day] PRIMARY KEY,
        [hour] TINYINT NOT NULL,
        [day_part] NVARCHAR(20) NOT NULL
    );
END;
GO

-- 3. DIM_AIRLINE: carrier natural key
IF OBJECT_ID(N'dw.dim_airline', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_airline] (
        [airline_key] INT NOT NULL CONSTRAINT [PK_dw_dim_airline] PRIMARY KEY,
        [carrier] VARCHAR(2) NOT NULL,
        [airline_name] VARCHAR(100) NOT NULL,
        CONSTRAINT [UQ_dw_dim_airline_carrier] UNIQUE ([carrier])
    );
END;
GO

-- 4. DIM_AIRPORT: 103 used FAA codes plus Unknown (-1)
IF OBJECT_ID(N'dw.dim_airport', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_airport] (
        [airport_key] INT NOT NULL CONSTRAINT [PK_dw_dim_airport] PRIMARY KEY,
        [faa] VARCHAR(3) NULL,
        [airport_name] VARCHAR(150) NOT NULL,
        [latitude] FLOAT NULL,
        [longitude] FLOAT NULL,
        [altitude] INT NULL,
        [tz] SMALLINT NULL,
        [dst] VARCHAR(1) NULL,
        [tzone] VARCHAR(100) NULL,
        [is_nyc_origin] BIT NOT NULL
    );
END;
GO

-- 5. DIM_PLANE: 3322 aircraft plus Unknown (-1)
IF OBJECT_ID(N'dw.dim_plane', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_plane] (
        [plane_key] INT NOT NULL CONSTRAINT [PK_dw_dim_plane] PRIMARY KEY,
        [tailnum] VARCHAR(10) NULL,
        [manufacture_year] SMALLINT NULL,
        [age_in_2013] SMALLINT NULL,
        [age_group] NVARCHAR(30) NULL,
        [type] VARCHAR(100) NULL,
        [manufacturer] VARCHAR(100) NULL,
        [model] VARCHAR(100) NULL,
        [engines] SMALLINT NULL,
        [engine] VARCHAR(100) NULL,
        [seats] SMALLINT NULL
    );
END;
GO

-- 6. DIM_WEATHER: 26114 valid records plus Unknown (-1)
-- Natural match key: (origin, time_hour_utc), NOT New York local hour.
IF OBJECT_ID(N'dw.dim_weather', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_weather] (
        [weather_key] INT NOT NULL CONSTRAINT [PK_dw_dim_weather] PRIMARY KEY,
        [origin] VARCHAR(3) NULL,
        [time_hour_utc] DATETIME2(0) NULL,
        [obs_year] SMALLINT NULL,
        [obs_month] TINYINT NULL,
        [obs_day] TINYINT NULL,
        [obs_hour] TINYINT NULL,
        [temp_f] FLOAT NULL,
        [dewp_f] FLOAT NULL,
        [humid_pct] FLOAT NULL,
        [wind_dir_deg] SMALLINT NULL,
        [wind_speed_mph] FLOAT NULL,
        [precip_in] FLOAT NULL,
        [pressure_mb] FLOAT NULL,
        [visib_mi] FLOAT NULL,
        [is_raining] BIT NULL,
        [is_low_visibility] BIT NULL,
        [is_strong_wind] BIT NULL
    );
END;
GO

-- 7. DIM_FLIGHT_STATUS: 1 on_time, 2 late, 3 departed_no_arrival, 4 cancelled
IF OBJECT_ID(N'dw.dim_flight_status', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[dim_flight_status] (
        [flight_status_key] TINYINT NOT NULL CONSTRAINT [PK_dw_dim_flight_status] PRIMARY KEY,
        [status_code] VARCHAR(30) NOT NULL,
        [status_name] NVARCHAR(100) NOT NULL,
        [has_departed] BIT NOT NULL,
        [has_arrival_data] BIT NOT NULL,
        CONSTRAINT [UQ_dw_dim_flight_status_code] UNIQUE ([status_code])
    );
END;
GO

-- 8. FACT_FLIGHT: one scheduled flight per row (grain: date, carrier,
-- flight number, origin, scheduled departure HHMM). Keep cancelled flights.
IF OBJECT_ID(N'dw.fact_flight', N'U') IS NULL
BEGIN
    CREATE TABLE [dw].[fact_flight] (
        [flight_key] BINARY(16) NOT NULL CONSTRAINT [PK_dw_fact_flight] PRIMARY KEY,
        [date_key] INT NOT NULL,
        [sched_dep_hour_key] TINYINT NOT NULL,
        [airline_key] INT NOT NULL,
        [origin_airport_key] INT NOT NULL,
        [dest_airport_key] INT NOT NULL,
        [plane_key] INT NOT NULL,
        [weather_key] INT NOT NULL,
        [flight_status_key] TINYINT NOT NULL,
        [flight_number] SMALLINT NOT NULL,
        [tailnum] VARCHAR(10) NULL,
        [dest_code] CHAR(3) NOT NULL,
        [sched_dep_time] SMALLINT NOT NULL,
        [dep_time] SMALLINT NULL,
        [arr_time] SMALLINT NULL,
        [sched_arr_time] SMALLINT NOT NULL,
        [dep_delay_min] SMALLINT NULL,
        [arr_delay_min] SMALLINT NULL,
        [air_time_min] SMALLINT NULL,
        [distance_miles] SMALLINT NOT NULL,
        [flight_count] TINYINT NOT NULL,
        [is_cancelled] BIT NOT NULL,
        [has_arrival_data] BIT NOT NULL,
        [is_late] BIT NOT NULL,
        [is_on_time] BIT NOT NULL
    );
END;
GO

-- Role-playing views for Power BI. These are not new dimensions.
-- CREATE OR ALTER requires SQL Server 2016 SP1 or later.
CREATE OR ALTER VIEW [dw].[dim_origin_airport]
AS SELECT * FROM [dw].[dim_airport];
GO
CREATE OR ALTER VIEW [dw].[dim_dest_airport]
AS SELECT * FROM [dw].[dim_airport];
GO

-- Read-only verification: list all DW tables and their current row counts.
SELECT s.[name] AS schema_name,
       t.[name] AS table_name,
       SUM(p.[rows]) AS row_count
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
JOIN sys.partitions AS p ON p.object_id = t.object_id AND p.index_id IN (0,1)
WHERE s.[name] = N'dw'
GROUP BY s.[name], t.[name]
ORDER BY t.[name];
GO
