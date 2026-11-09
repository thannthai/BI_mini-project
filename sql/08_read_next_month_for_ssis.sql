/* Paste this query into SSIS Execute SQL Task "Read Next Month".
   Connection = CM_NYCFlightsBI; ResultSet = Single row; no parameters.
   Result Name 0 -> User::BatchMonth (Int32).
   Do not include USE or GO inside the SSIS task.
   This query does not modify any checkpoint or staging table.
*/
SET NOCOUNT ON;

DECLARE @WeatherLset DATE=(
    SELECT lset FROM meta.data_flow WHERE flow_name='inc_weather'
);
DECLARE @FlightsLset DATE=(
    SELECT lset FROM meta.data_flow WHERE flow_name='inc_flights'
);

IF @WeatherLset IS NULL OR @FlightsLset IS NULL OR @WeatherLset<>@FlightsLset
    THROW 50310, 'Incremental checkpoints are missing or inconsistent', 1;
IF @WeatherLset<CONVERT(DATE,'20130101',112)
   OR @WeatherLset>CONVERT(DATE,'20140101',112)
   OR DAY(@WeatherLset)<>1
    THROW 50311, 'Checkpoint is outside the configured monthly range', 1;

SELECT CASE WHEN @WeatherLset=CONVERT(DATE,'20140101',112)
            THEN 13 ELSE MONTH(@WeatherLset) END AS next_month;
