/* Incremental synchronization of the three reference CSV snapshots.
   Omitted source keys are retained. The server needs read access to the CSV folder. */
CREATE OR ALTER PROCEDURE meta.usp_sync_reference_data
    @DataRoot NVARCHAR(2048),
    @Target VARCHAR(10) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @Target IS NOT NULL AND @Target NOT IN ('airlines', 'airports', 'planes')
        THROW 50608, 'Invalid reference data target', 1;
    IF NULLIF(TRIM(@DataRoot), N'') IS NULL
        THROW 50601, 'Reference data folder is required', 1;
    IF RIGHT(@DataRoot, 1) <> N'\' SET @DataRoot += N'\';

    DECLARE @RunId UNIQUEIDENTIFIER = NEWID(),
            @PackageKey INT = (SELECT package_key FROM meta.package
                               WHERE package_name = '02_IncrementalLoad.dtsx'),
            @Statement NVARCHAR(MAX), @LockResult INT;

    DECLARE @Counts TABLE (
        flow_name VARCHAR(150) PRIMARY KEY,
        rows_read INT NOT NULL,
        rows_inserted INT NOT NULL,
        rows_updated INT NOT NULL
    );

    BEGIN TRY
        INSERT INTO meta.event_log(run_id, package_key, event_type_key, status_key, event_category, message)
        VALUES (@RunId, @PackageKey, 1, 1, 'ETL', CONCAT(N'Start reference load: ', COALESCE(@Target, 'all')));

        BEGIN TRANSACTION;
        EXEC @LockResult = sys.sp_getapplock @Resource = 'NYCFlightsBI.ReferenceSync',
            @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 0;
        IF @LockResult < 0 THROW 50605, 'Another reference synchronization is running', 1;

        DECLARE @manifest nvarchar(4000)=CONVERT(nvarchar(4000),SESSION_CONTEXT(N'tv1_manifest'));
        DECLARE @digest varchar(64)=(SELECT value FROM OPENJSON(@manifest) WHERE [key]=@Target);
        IF @digest IS NOT NULL AND EXISTS (
            SELECT 1 FROM meta.file_registry WHERE source_key=@Target AND sha256=@digest
        ) AND CASE @Target
            WHEN 'airlines' THEN (SELECT COUNT_BIG(*) FROM staging.airlines)
            WHEN 'airports' THEN (SELECT COUNT_BIG(*) FROM staging.airports)
            WHEN 'planes' THEN (SELECT COUNT_BIG(*) FROM staging.planes)
        END = CASE @Target WHEN 'airlines' THEN 16 WHEN 'airports' THEN 1458 WHEN 'planes' THEN 3322 END
        BEGIN
            INSERT meta.event_log(run_id,package_key,event_type_key,status_key,event_category,rows_read,rows_inserted,message)
            VALUES (@RunId,@PackageKey,2,2,'ETL',0,0,CONCAT('SKIP ',@Target,': identical SHA-256'));
            COMMIT TRANSACTION;
            RETURN;
        END;

        -- Each task requests one table. A standalone call without @Target loads all three.
        DECLARE @Updated INT, @Inserted INT;

        IF @Target IS NULL OR @Target = 'airlines'
        BEGIN
            SELECT TOP (0) * INTO #airlines FROM staging.airlines;

            SET @Statement = N'BULK INSERT #airlines FROM '''
                + REPLACE(@DataRoot + N'nyc_airlines.csv', N'''', N'''''')
                + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'',
                             ROWTERMINATOR = ''0x0a'', MAXERRORS = 0, KEEPNULLS);';
            EXEC sys.sp_executesql @Statement;

            UPDATE #airlines SET name = RTRIM(REPLACE(name, CHAR(13), ''));

            IF NOT EXISTS (SELECT 1 FROM #airlines)
               OR EXISTS (SELECT 1 FROM #airlines WHERE NULLIF(TRIM(carrier), '') IS NULL)
               OR EXISTS (SELECT carrier FROM #airlines GROUP BY carrier HAVING COUNT(*) > 1)
                THROW 50602, 'Missing or invalid keys in nyc_airlines.csv', 1;

            IF EXISTS (SELECT carrier FROM staging.airlines GROUP BY carrier HAVING COUNT(*) > 1)
                THROW 50606, 'Staging airlines contains duplicate keys', 1;

            UPDATE t
            SET name = s.name
            FROM staging.airlines AS t
            JOIN #airlines AS s ON s.carrier = t.carrier
            WHERE EXISTS (
                SELECT s.name
                EXCEPT
                SELECT t.name
            );
            SET @Updated = @@ROWCOUNT;

            INSERT INTO staging.airlines (carrier, name)
            SELECT s.carrier, s.name
            FROM #airlines AS s
            WHERE NOT EXISTS (SELECT 1 FROM staging.airlines AS t WITH (UPDLOCK, HOLDLOCK)
                              WHERE t.carrier = s.carrier);
            SET @Inserted = @@ROWCOUNT;

            INSERT INTO @Counts SELECT 'inc_airlines', COUNT(*), @Inserted, @Updated FROM #airlines;
        END;

        IF @Target IS NULL OR @Target = 'airports'
        BEGIN
            SELECT TOP (0) * INTO #airports FROM staging.airports;
            ALTER TABLE #airports ALTER COLUMN tzone VARCHAR(101) NOT NULL;

            SET @Statement = N'BULK INSERT #airports FROM '''
                + REPLACE(@DataRoot + N'nyc_airports.csv', N'''', N'''''')
                + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'',
                             ROWTERMINATOR = ''0x0a'', MAXERRORS = 0, KEEPNULLS);';
            EXEC sys.sp_executesql @Statement;

            UPDATE #airports SET tzone = RTRIM(REPLACE(tzone, CHAR(13), ''));

            IF NOT EXISTS (SELECT 1 FROM #airports)
               OR EXISTS (SELECT 1 FROM #airports WHERE NULLIF(TRIM(faa), '') IS NULL)
               OR EXISTS (SELECT faa FROM #airports GROUP BY faa HAVING COUNT(*) > 1)
                THROW 50603, 'Missing or invalid keys in nyc_airports.csv', 1;

            IF EXISTS (SELECT faa FROM staging.airports GROUP BY faa HAVING COUNT(*) > 1)
                THROW 50606, 'Staging airports contains duplicate keys', 1;

            UPDATE t
            SET name = s.name, lat = s.lat, lon = s.lon, alt = s.alt, tz = s.tz, dst = s.dst, tzone = s.tzone
            FROM staging.airports AS t
            JOIN #airports AS s ON s.faa = t.faa
            WHERE EXISTS (
                SELECT s.name, s.lat, s.lon, s.alt, s.tz, s.dst, s.tzone
                EXCEPT
                SELECT t.name, t.lat, t.lon, t.alt, t.tz, t.dst, t.tzone
            );
            SET @Updated = @@ROWCOUNT;

            INSERT INTO staging.airports (faa, name, lat, lon, alt, tz, dst, tzone)
            SELECT s.faa, s.name, s.lat, s.lon, s.alt, s.tz, s.dst, s.tzone
            FROM #airports AS s
            WHERE NOT EXISTS (SELECT 1 FROM staging.airports AS t WITH (UPDLOCK, HOLDLOCK)
                              WHERE t.faa = s.faa);
            SET @Inserted = @@ROWCOUNT;

            INSERT INTO @Counts SELECT 'inc_airports', COUNT(*), @Inserted, @Updated FROM #airports;
        END;

        IF @Target IS NULL OR @Target = 'planes'
        BEGIN
            SELECT TOP (0) * INTO #planes FROM staging.planes;
            -- The two nullable plane fields use NA in the CSV.
            ALTER TABLE #planes ALTER COLUMN manufacture_year VARCHAR(20) NULL;
            ALTER TABLE #planes ALTER COLUMN speed VARCHAR(20) NULL;

            SET @Statement = N'BULK INSERT #planes FROM '''
                + REPLACE(@DataRoot + N'nyc_planes.csv', N'''', N'''''')
                + N''' WITH (FORMAT = ''CSV'', FIRSTROW = 2, CODEPAGE = ''65001'',
                             ROWTERMINATOR = ''0x0a'', MAXERRORS = 0, KEEPNULLS);';
            EXEC sys.sp_executesql @Statement;

            UPDATE #planes SET engine = RTRIM(REPLACE(engine, CHAR(13), '')),
                manufacture_year = NULLIF(NULLIF(TRIM(manufacture_year), 'NA'), ''),
                speed = NULLIF(NULLIF(TRIM(speed), 'NA'), '');
            ALTER TABLE #planes ALTER COLUMN manufacture_year SMALLINT NULL;
            ALTER TABLE #planes ALTER COLUMN speed SMALLINT NULL;

            IF NOT EXISTS (SELECT 1 FROM #planes)
               OR EXISTS (SELECT 1 FROM #planes WHERE NULLIF(TRIM(tailnum), '') IS NULL)
               OR EXISTS (SELECT tailnum FROM #planes GROUP BY tailnum HAVING COUNT(*) > 1)
                THROW 50604, 'Missing or invalid keys in nyc_planes.csv', 1;

            IF EXISTS (SELECT tailnum FROM staging.planes GROUP BY tailnum HAVING COUNT(*) > 1)
                THROW 50606, 'Staging planes contains duplicate keys', 1;

            UPDATE t
            SET manufacture_year = s.manufacture_year, type = s.type, manufacturer = s.manufacturer, model = s.model, engines = s.engines, seats = s.seats, speed = s.speed, engine = s.engine
            FROM staging.planes AS t
            JOIN #planes AS s ON s.tailnum = t.tailnum
            WHERE EXISTS (
                SELECT s.manufacture_year, s.type, s.manufacturer, s.model, s.engines, s.seats, s.speed, s.engine
                EXCEPT
                SELECT t.manufacture_year, t.type, t.manufacturer, t.model, t.engines, t.seats, t.speed, t.engine
            );
            SET @Updated = @@ROWCOUNT;

            INSERT INTO staging.planes (tailnum, manufacture_year, type, manufacturer, model, engines, seats, speed, engine)
            SELECT s.tailnum, s.manufacture_year, s.type, s.manufacturer, s.model, s.engines, s.seats, s.speed, s.engine
            FROM #planes AS s
            WHERE NOT EXISTS (SELECT 1 FROM staging.planes AS t WITH (UPDLOCK, HOLDLOCK)
                              WHERE t.tailnum = s.tailnum);
            SET @Inserted = @@ROWCOUNT;

            INSERT INTO @Counts SELECT 'inc_planes', COUNT(*), @Inserted, @Updated FROM #planes;
        END;

        DELETE r FROM meta.file_registry r
        JOIN @Counts c ON c.flow_name=CONCAT('inc_',r.source_key);
        IF @digest IS NOT NULL
            INSERT meta.file_registry(source_key,sha256,run_id) VALUES(@Target,@digest,@RunId);

        UPDATE d
        SET last_status_key = 2, last_finished_at_utc = SYSUTCDATETIME(),
            last_rows_inserted = c.rows_inserted
        FROM meta.data_flow AS d
        JOIN @Counts AS c ON c.flow_name = d.flow_name;

        INSERT INTO meta.event_log(run_id, package_key, data_flow_key, event_type_key, status_key,
                                   event_category, rows_read, rows_inserted, rows_rejected, message)
        SELECT @RunId, @PackageKey, d.data_flow_key, 2, 2, 'ETL', c.rows_read, c.rows_inserted, 0,
               (SELECT c.rows_updated, c.rows_read-c.rows_inserted-c.rows_updated AS rows_unchanged
                FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM @Counts AS c
        JOIN meta.data_flow AS d ON d.flow_name = c.flow_name;

        INSERT INTO meta.event_log(run_id, package_key, event_type_key, status_key, event_category, message)
        VALUES (@RunId, @PackageKey, 2, 2, 'ETL', CONCAT(N'Reference load completed: ', COALESCE(@Target, 'all')));
        COMMIT TRANSACTION;

        SELECT @RunId AS run_id, flow_name, rows_read, rows_inserted, rows_updated
        FROM @Counts ORDER BY flow_name;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
        INSERT INTO meta.event_log(run_id, package_key, event_type_key, status_key, event_category, message)
        VALUES (@RunId, @PackageKey, 3, 3, 'ETL', ERROR_MESSAGE());
        THROW;
    END CATCH;
END;
GO

INSERT INTO meta.data_flow (package_key, flow_name, source_name, target_table, load_mode)
SELECT p.package_key, v.flow_name, v.source_name, v.target_table, 'INCREMENTAL'
FROM meta.package AS p
CROSS JOIN (VALUES
    ('inc_airlines', 'nyc_airlines.csv', 'staging.airlines'),
    ('inc_airports', 'nyc_airports.csv', 'staging.airports'),
    ('inc_planes', 'nyc_planes.csv', 'staging.planes')
) AS v(flow_name, source_name, target_table)
WHERE p.package_name = '02_IncrementalLoad.dtsx'
  AND NOT EXISTS (SELECT 1 FROM meta.data_flow AS d WHERE d.flow_name = v.flow_name);
GO
