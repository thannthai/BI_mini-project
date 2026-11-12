USE NYCFlightsBI;
GO

-- Đăng ký pipeline dbt, không thay đổi các package SSIS
IF NOT EXISTS (
    SELECT 1
    FROM meta.package
    WHERE package_name = 'dbt_nyc_flights'
)
BEGIN
    INSERT INTO meta.package (
        package_name,
        description
    )
    VALUES (
        'dbt_nyc_flights',
        N'dbt transforms staging into Data Warehouse; models, tests and audit'
    );
END;
GO

-- Kiểm tra kết quả
SELECT
    package_key,
    package_name,
    description
FROM meta.package
ORDER BY package_key;