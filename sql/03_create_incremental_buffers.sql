-- Idempotent setup: creates empty technical buffers; never clears existing data.
USE NYCFlightsBI;
GO
IF OBJECT_ID(N'staging.weather_batch',N'U') IS NULL
    SELECT TOP(0) * INTO staging.weather_batch FROM staging.weather;
IF OBJECT_ID(N'staging.flights_batch',N'U') IS NULL
    SELECT TOP(0) * INTO staging.flights_batch FROM staging.flights;
GO
