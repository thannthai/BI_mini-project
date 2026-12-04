# Hướng dẫn chạy dbt cho NYC Flights 2013

dbt đọc năm bảng trong `staging` và dựng các model trong `dw`. SSIS tiếp tục quản lý nạp vào staging. Kết quả nghiệm thu và thay đổi cần bàn giao cho TV3/TV4 nằm trong [tổng hợp TV2](TV2_Tong_hop_tien_do_dbt_Data_Warehouse_Audit.md).

## 1. PowerShell và profile SQL Server

Từ thư mục gốc repo, tạo và kích hoạt môi trường Python. Nếu đã dùng `.venv` của repo, bắt đầu từ lệnh kích hoạt.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = '1'
python -m pip install "dbt-core==1.12.6" "dbt-sqlserver==1.12.2" pyodbc
dbt --version
```

Thêm một target sandbox trong `%USERPROFILE%\.dbt\profiles.yml`. Ví dụ dùng Windows Authentication và ODBC Driver 18. Điền server, port và thiết lập chứng chỉ theo máy. Với SQL Authentication, lấy thông tin đăng nhập từ biến môi trường qua `env_var()`. Giữ profile bên ngoài repo.

```yaml
nyc_flights_dbt:
  target: sandbox
  outputs:
    sandbox:
      type: sqlserver
      driver: "ODBC Driver 18 for SQL Server"
      host: "{{ env_var('NYC_DBT_HOST') }}"
      port: "{{ env_var('NYC_DBT_PORT') | int }}"
      database: NYCFlightsBI_DEV
      schema: dw
      windows_login: true
      encrypt: true
      trust_cert: true
      threads: 1
```

`trust_cert: true` phù hợp với instance DEV cục bộ dùng chứng chỉ tự ký. Kiểm tra tên database thực trong profile trước mọi lệnh ghi. Tên target như `dev` hoặc `sandbox` chỉ là bí danh. Cấu hình `sources.yml` lấy database từ `target.database`, nên bản sao đủ năm hoặc staging lũy kế theo tháng phải có sẵn trong database DEV cùng với schema `dw`.

Đặt `NYC_DBT_HOST` và `NYC_DBT_PORT` trong PowerShell theo thông tin kết nối DEV của máy trước khi dùng profile mẫu.

Trong SSMS, mở query trên DEV và kiểm tra nguồn:

```sql
SELECT DB_NAME() AS target_database;

SELECT 'flights' AS source_table, COUNT_BIG(*) AS rows_count FROM staging.flights
UNION ALL SELECT 'weather', COUNT_BIG(*) FROM staging.weather
UNION ALL SELECT 'planes', COUNT_BIG(*) FROM staging.planes
UNION ALL SELECT 'airports', COUNT_BIG(*) FROM staging.airports
UNION ALL SELECT 'airlines', COUNT_BIG(*) FROM staging.airlines;
```

Full Load 2013 lần lượt có 336.776, 26.115, 3.322, 1.458 và 16 dòng. Với kiểm thử tháng, dùng bản sao riêng có `flights` và `weather` đã nạp lũy kế đến tháng đang thử. Chỉ thử quy trình thay bảng `dw` trên DEV đã xác minh, sao lưu DEV trước khi dựng lại bảng đã có.

## 2. Full Refresh

Từ thư mục `nyc_flights_dbt`:

```powershell
Set-Location .\nyc_flights_dbt
dbt debug --target sandbox
dbt parse --target sandbox --vars '{full_2013: true}'
dbt ls --target sandbox --vars '{full_2013: true}'
dbt compile --target sandbox --vars '{full_2013: true}'

# DEV riêng, staging đã nạp đủ năm, đã sao lưu nếu DW đang tồn tại.
dbt build --target sandbox --full-refresh --vars '{full_2013: true}'
dbt test --target sandbox --vars '{full_2013: true}'
dbt docs generate --target sandbox --vars '{full_2013: true}'
dbt docs serve --target sandbox
```

`full_2013: true` bật kiểm tra các số cố định của cả năm. Bỏ biến này khi khởi tạo kho từ staging mới chỉ có vài tháng. Lần dựng đầu và Full Refresh xử lý toàn bộ staging hiện có, nên bỏ cả hai biến batch. Khi nâng cấp từ schema và ánh xạ khóa cũ, chạy Full Refresh cho toàn project với `{full_2013: true, allow_dimension_rekey: true}` sau khi sao lưu và cô lập DW khỏi người đọc.

Để đối chiếu kết quả, chạy [analysis đã biên dịch](nyc_flights_dbt/target/compiled/nyc_flights_dbt/analyses/report_full_2013_metrics.sql) trong SSMS trên DEV. File có Actual và Expected cho từng số dòng, trạng thái, độ phủ và KPI. Kiểm tra 15 cột vật lý qua `INFORMATION_SCHEMA.COLUMNS`:

```sql
SELECT ORDINAL_POSITION, COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dw' AND TABLE_NAME = 'fact_flight'
ORDER BY ORDINAL_POSITION;
```

## 3. Incremental theo tháng New York

Sau khi khởi tạo từ staging tháng 1, nạp staging tháng 2 vào DEV, weather trước flights. Batch là khoảng nửa mở `[batch_start, batch_end)` theo `flight_date` New York. Truyền đầu tháng đang nạp và đầu tháng kế tiếp. Chạy tuần tự từng batch.

```powershell
$Batch = "{batch_start: '2013-02-01', batch_end: '2013-03-01'}"
dbt build --target sandbox --vars $Batch

# Chạy lại khi staging và dimensions của batch này đã được xử lý.
dbt run --target sandbox --select fact_flight --vars $Batch
dbt test --target sandbox
```

`MERGE` dùng `flight_key`; thiếu biến, khoảng sai hoặc biến batch đi cùng Full Refresh đều báo lỗi. `dbt build` dựng lại dimension, cập nhật Fact và làm mới `mart_day_features`. Chỉ dùng lệnh Fact riêng khi các khóa tham chiếu đã sẵn sàng. Test số dòng so Fact với staging lũy kế. Dùng `full_2013: true` ở bước test cuối khi tháng 12 đã nạp xong.

Nếu staging nhận bổ sung thời tiết cho tháng đã nạp, chạy lại Fact của tháng bị ảnh hưởng và làm mới mart. Dùng quy trình rekey bên dưới nếu việc bổ sung làm đổi khóa thời tiết đã cấp.

Khi build báo SQL Server **51010**, một ánh xạ `ROW_NUMBER()` hiện có sẽ đổi hoặc mất. Hook hoàn tác thay đổi trên dimension đó và dbt bỏ qua Fact phụ thuộc. Sau khi sao lưu DEV, giữ database ngoài luồng đọc và dựng đồng bộ các dimensions, Fact và mart. Giữ staging lũy kế đầy đủ khi chạy lệnh sau:

```powershell
dbt build --target sandbox --full-refresh --vars '{allow_dimension_rekey: true}'
```

Tham số mở khóa yêu cầu Fact và các dimension có thể đổi khóa nằm trong cùng lượt Full Refresh. SQL Server **51011** báo lượt rekey bị gián đoạn khi Fact cũ vẫn còn. dbt commit từng model, nên giữ database ngoài luồng đọc cho đến khi full build/test lại thành công hoặc khôi phục backup. Khi bàn giao, refresh lại semantic model dùng các khóa dimension.

## 4. Audit SQL Server và R4

Lệnh dbt chuẩn sinh artifact. Dùng wrapper để ghi audit vào cùng database của target, với schema `meta` và dữ liệu tra cứu `status`/`event_type` TV1 đã có. Wrapper tự đăng ký package `dbt_nyc_flights` trong database đã xác minh. Với R4, cài metadata TV4 theo `sql/17_meta_extension_ddl.sql` rồi `sql/18_meta_seed.sql` trên bản sao, điều chỉnh dòng `USE` trong bản lệnh dùng cho DEV và kiểm tra kết nối trước khi chạy.

```powershell
# Từ repo root, hoặc dùng ..\scripts\run_dbt_audit.py khi đang ở nyc_flights_dbt.
python .\scripts\run_dbt_audit.py test --target sandbox --expect-database NYCFlightsBI_DEV --vars '{full_2013: true}'
python .\scripts\run_dbt_audit.py build --target sandbox --expect-database NYCFlightsBI_DEV --vars $Batch

# Wrapper in đường dẫn run_results.json riêng của từng lượt chạy.
python .\scripts\read_dbt_audit.py '<đường dẫn run_results.json>'
```

Wrapper ghi `START`, kết quả từng node và `END` hoặc `ERROR` theo UTC. Log giữ `run_id` của wrapper và `invocation_id` từ dbt. `adapter_rows_affected` chỉ nằm trong chi tiết audit. Khi có hợp đồng TV4, một lần chạy `stg_weather` thành công ghi R4 vào `meta.dq_reject` theo khóa UTC và sự kiện `DQ_REJECT`. Chạy lại cùng một dòng trả về `R4 new rows_rejected=0`. Nếu thiếu metadata hoặc rule R4 khác ngưỡng 200 mph, đọc lý do trong log. Lọc R4 vẫn áp dụng khi dựng warehouse bằng CLI dbt thuần.

```sql
SELECT TOP (30) l.run_id, t.event_code, s.status_code, l.event_at_utc, l.message
FROM meta.event_log AS l
JOIN meta.package AS p ON p.package_key = l.package_key
JOIN meta.event_type AS t ON t.event_type_key = l.event_type_key
JOIN meta.status AS s ON s.status_key = l.status_key
WHERE p.package_name = 'dbt_nyc_flights'
ORDER BY l.event_log_key DESC;
```

## 5. Tra dòng Fact vi phạm và nạp lại tháng

Trên database đã xác minh bằng `SELECT DB_NAME()`, chạy migration [24_dbt_fact_test_failure.sql](sql/24_dbt_fact_test_failure.sql) một lần sau khi có metadata gốc. Script có thể chạy lại. Từ đó, wrapper tự bật lưu lịch sử cho `assert_fact_dimension_mapping` và `assert_flight_consistency` khi các test này được chọn trong `test` hoặc `build`. Test đếm dòng, kiểm tra schema và KPI vẫn báo kết quả ở cấp test.

```powershell
# Từ repo root
python .\scripts\run_dbt_audit.py test --target sandbox --expect-database NYCFlightsBI_DEV --select assert_fact_dimension_mapping assert_flight_consistency
```

Chép giá trị `run_id` wrapper in ra để tra trong SSMS. `flight_date` là ngày New York dùng để xác định tháng cần chạy lại. Nếu chuyến còn thiếu trong Fact, phép kiểm tra ánh xạ lưu khóa tính từ dòng staging.

```sql
DECLARE @run_id UNIQUEIDENTIFIER = '<run_id từ wrapper>';

SELECT e.run_id, e.event_at_utc, f.rule_name,
       CONVERT(VARCHAR(34), f.flight_key, 1) AS flight_key_hex,
       f.flight_date
FROM meta.dbt_fact_test_failure AS f
JOIN meta.event_log AS e ON e.event_log_key = f.event_log_key
WHERE e.run_id = @run_id
ORDER BY f.flight_date, f.rule_name, f.flight_key;
```

Sau khi sửa nguyên nhân và xác nhận các khóa dimension vẫn tương thích, chạy lại tháng bị ảnh hưởng. Ví dụ với tháng 2 và các dimension đã sẵn sàng:

```powershell
$Batch = "{batch_start: '2013-02-01', batch_end: '2013-03-01'}"
python .\scripts\run_dbt_audit.py build --target sandbox --expect-database NYCFlightsBI_DEV --vars $Batch --select fact_flight assert_fact_dimension_mapping assert_flight_consistency
```

Lệnh trên dùng `MERGE` cho cả tháng và chạy các test đã chọn. Lượt đạt có `fact_failure_rows=0` và lịch sử của lượt lỗi vẫn tra cứu được theo mã chạy cũ. Có thể chạy thêm bộ test đầy đủ và làm mới `mart_day_features` trước khi dùng số liệu cho báo cáo. Áp dụng quy trình Full Refresh đồng bộ ở mục 3 nếu khóa dimension đã cấp thay đổi.

Wrapper dùng bảng kết quả riêng cho mỗi lần kiểm tra trong schema audit của dbt. Khi sao chép thành công vào metadata, wrapper dọn bảng trung gian trong cùng giao dịch audit. Nếu bước ghi audit bị gián đoạn, bảng còn lại có tên gồm tên test và mã chạy dạng hex để hỗ trợ chẩn đoán.
