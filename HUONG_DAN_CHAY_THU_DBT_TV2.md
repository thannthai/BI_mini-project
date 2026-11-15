# HƯỚNG DẪN CÀI ĐẶT VÀ CHẠY THỬ DBT — THÀNH VIÊN 2

**Dự án:** NYC Flights 2013 — BI Mini Project  
**Phần phụ trách:** TV2 — dbt, Data Warehouse (`dw`) và audit (`meta`)  
**Hệ điều hành minh họa:** Windows 10/11, PowerShell, SQL Server + SSMS  
**Cập nhật:** 15/11/2026

> **Đọc trước:** Hướng dẫn dựa trên cấu trúc project, log chạy và các script đã được nhóm chia sẻ. Tôi chưa đọc được phiên bản mới nhất đã push lên GitHub, vì vậy **hãy đối chiếu tên file thực tế sau khi clone**. Các lệnh audit wrapper chỉ hoạt động nếu repo đã có `scripts/run_dbt_audit.py` và đã đăng ký pipeline dbt trong bảng `meta.package`. Không chạy script reset dữ liệu trên database đang dùng chung.

## 1. Mục tiêu và kiến trúc

```text
5 CSV (airlines, airports, planes, weather, flights)
     |
     v
TV1: SSDT / SSIS --> SQL Server [NYCFlightsBI].[staging]
                                     |
                                     v
TV2: dbt (5 staging views -> 7 dimension tables -> 1 fact table)
                                     |
                                     v
                           [NYCFlightsBI].[dw]
                                     |
                             Power BI / AI (TV3/TV4)

Audit: SSIS/dbt --> [NYCFlightsBI].[meta]
```

**Lưu ý:** `staging`, `dw`, `meta` là **schema trong cùng một database** `NYCFlightsBI`, không phải ba database. `dbt run` tự tạo view/table theo materialization của model; không cần chạy riêng DDL tạo 8 bảng trên database đích trước đó.

## 2. Điều kiện cần trước khi chạy

Máy thành viên cần có:

1. **Git**, **Python 3.12** (được dùng cho môi trường tham chiếu), **VS Code** hoặc editor bất kỳ.
2. **SQL Server Database Engine**, **SQL Server Management Studio (SSMS)** và **Microsoft ODBC Driver 18 for SQL Server**.
3. SQL Server có database `NYCFlightsBI`, các schema `staging`, `dw`, `meta` và năm bảng staging đã được TV1 nạp dữ liệu. Nếu chưa có, làm theo `HUONG_DAN_SETUP_VA_CHAY.md` / `HUONG_DAN_TV1.md` của TV1 trước; cài Visual Studio + SQL Server Integration Services Projects nếu cần tự chạy SSIS.
4. Tài khoản đăng nhập SQL Server có quyền **SELECT** trên `staging`, và đủ quyền tạo/cập nhật objects trong `dw`. Nếu chạy audit wrapper, cần thêm quyền đọc/ghi vào các bảng metadata phù hợp.
5. **Không chia sẻ file `.venv` hoặc cấu hình kết nối cá nhân** qua Git. Mỗi máy tạo `.venv` và `profiles.yml` riêng.

Dữ liệu toàn bộ năm 2013 để đối chiếu với báo cáo:

| Bảng | Dòng tham chiếu |
|---|---:|
| `staging.airlines` | 16 |
| `staging.airports` | 1.458 |
| `staging.planes` | 3.322 |
| `staging.weather` | 26.115 |
| `staging.flights` | 336.776 |

Nếu TV1 đang chạy **incremental từng tháng** thì dữ liệu có thể chưa đủ năm; không dùng mốc `336.776` như điều kiện bắt buộc trong giai đoạn này.

## 3. Clone repository và mở PowerShell

Repo nhóm (theo tài liệu bàn giao): <https://github.com/thannthai/BI_mini-project>

```powershell
# Chọn thư mục làm việc (có thể thay bằng ổ/thư mục của bạn)
cd "D:\Year 4\HTTT phục vụ trí tuệ doanh nghiệp\Theory project"

git clone https://github.com/thannthai/BI_mini-project.git
cd .\BI_mini-project
```

Nếu đã clone trước đó, chỉ cần vào thư mục repo và lấy bản mới:

```powershell
cd "D:\Year 4\HTTT phục vụ trí tuệ doanh nghiệp\Theory project\BI_mini-project"
git pull
```

Kiểm tra những đường dẫn quan trọng:

```powershell
Test-Path .\nyc_flights_dbt\dbt_project.yml
Test-Path .\scripts\run_dbt_audit.py
Get-ChildItem .\nyc_flights_dbt\models -Recurse -File
```

Nếu các lệnh `Test-Path` trả `False`, hãy kiểm tra cấu trúc GitHub thực tế bằng `Get-ChildItem`; **không tự suy ra đường dẫn**. Script audit chỉ cần thiết cho bước audit, không bắt buộc để chạy dbt thuần.

## 4. Tạo / kích hoạt môi trường ảo `.venv`

**Quy ước trong hướng dẫn:** Tạo `.venv` tại thư mục gốc `BI_mini-project`, tức thư mục **cha** của `nyc_flights_dbt`.

```powershell
# Đang đứng tại BI_mini-project
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install "dbt-sqlserver==1.12.2" pyodbc

dbt --version
```

Môi trường đã chạy tham chiếu trước đây: **dbt-core 1.12.6**, **dbt-sqlserver 1.12.2**. Sau khi cài, ghi nhận version thực tế từ `dbt --version`; nếu repo có `requirements.txt` đã khóa dependency thì **ưu tiên cài đúng requirements của repo**, tránh cài đè hai bộ phiên bản.

Khi kích hoạt thành công, prompt xuất hiện `(.venv)` ở đầu. Nếu PowerShell chặn `Activate.ps1`, thực hiện trong cửa sổ PowerShell của chính bạn:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

`-Scope Process` chỉ có hiệu lực trong phiên PowerShell hiện tại. Không cần thay đổi chính sách toàn máy.

**Thoát môi trường ảo**:

```powershell
deactivate
```

**Kích hoạt lại ở lần mở terminal sau** (khi đứng tại `BI_mini-project`):

```powershell
.\.venv\Scripts\Activate.ps1
```

Nếu đã `cd nyc_flights_dbt`, dùng:

```powershell
..\.venv\Scripts\Activate.ps1
```

Nếu không nhớ vị trí `.venv`:

```powershell
Test-Path .\.venv\Scripts\Activate.ps1
Test-Path ..\.venv\Scripts\Activate.ps1
```

## 5. Cấu hình kết nối SQL Server — `profiles.yml`

**Quan trọng:** Đây là file cấu hình dbt theo **máy từng thành viên**, KHÔNG nằm trong `dbt_project.yml` và không nên commit thông tin kết nối cá nhân vào repo.

Vị trí mặc định trên Windows:

```text
C:\Users\<WINDOWS_USER>\.dbt\profiles.yml
```

Mở thư mục bằng PowerShell:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.dbt" | Out-Null
notepad "$env:USERPROFILE\.dbt\profiles.yml"
```

Mẫu nội dung (thay `YOUR_SQL_SERVER` và **cổng TCP thực tế** nếu sử dụng port):

```yaml
nyc_flights_dbt:
  target: dev
  outputs:
    dev:
      type: sqlserver
      driver: "ODBC Driver 18 for SQL Server"
      server: "YOUR_SQL_SERVER"
      port: 1433
      database: NYCFlightsBI
      schema: dw
      windows_login: true
      encrypt: true
      trust_cert: true
      threads: 4
```

- `nyc_flights_dbt` phải **trùng** giá trị `profile:` trong `nyc_flights_dbt/dbt_project.yml`.
- `server`: mỗi máy khác nhau. Ví dụ máy TV2 đã từng dùng instance `DESKTOP-EF4Q034\SQLEXPRESS`; **không copy nguyên giá trị này sang máy khác**.
- `port: 1433` **chỉ là ví dụ**. SQL Server Express named instance thường không dùng 1433. Xem TCP/IP port của instance trong **SQL Server Configuration Manager**; nếu dùng connection theo named instance, kiểm tra cách khai báo tương ứng với adapter/ODBC driver đang cài. Có thể cần bật TCP/IP và SQL Server Browser hoặc cấu hình port cố định.
- `windows_login: true`: Windows Authentication; nếu bạn dùng SQL Authentication phải cấu hình theo phương thức đó và không commit mật khẩu.
- `trust_cert: true`: phù hợp thực hành local/lab, không phải khuyến nghị cấu hình production.
- `schema: dw`: các model trong ví dụ được tạo tại `dw` nếu `dbt_project.yml` không cộng thêm custom schema.

**Xác định server** bằng SSMS:

```sql
SELECT @@SERVERNAME AS server_name, DB_NAME() AS database_name;
```

**Kiểm tra port của kết nối hiện tại** (có thể NULL nếu SSMS sử dụng Shared Memory):

```sql
SELECT local_net_address, local_tcp_port
FROM sys.dm_exec_connections
WHERE session_id = @@SPID;
```

Sau khi lưu profile:

```powershell
cd .\nyc_flights_dbt

dbt debug
```

**Điều kiện đạt:** phần connection test thành công (`All checks passed!`). Nếu không, sửa server/port/driver/quyền đăng nhập trước khi chạy model.

## 6. Kiểm tra SQL Server đã có staging

Mở SSMS, kết nối **đúng SQL Server instance trên máy**, chọn `NYCFlightsBI`, chạy:

```sql
USE NYCFlightsBI;
GO
SELECT 'airlines' AS table_name, COUNT(*) AS total_rows FROM staging.airlines
UNION ALL SELECT 'airports', COUNT(*) FROM staging.airports
UNION ALL SELECT 'planes', COUNT(*) FROM staging.planes
UNION ALL SELECT 'weather', COUNT(*) FROM staging.weather
UNION ALL SELECT 'flights', COUNT(*) FROM staging.flights;
```

Nếu chưa có `staging.*`: quay lại hướng dẫn TV1. **Không chạy dbt khi source chưa được khởi tạo hoặc chưa có dữ liệu mà bạn đang muốn kiểm thử.**

Nếu đang dùng SQL Server chung của nhóm, cần phối hợp lịch chạy: không chạy SSIS Full Load/Reset cùng lúc dbt đang đọc staging và xây DW.

## 7. Kiểm tra cấu trúc project và compile

Trong thư mục `BI_mini-project\nyc_flights_dbt` (đã activate `.venv`):

```powershell
dbt --version
dbt debug
dbt parse
dbt ls --resource-type model
```

Bản đã được TV2 ghi log trước đây tìm thấy:

```text
Found 13 models, 43 data tests, 5 sources
```

Đó là **mốc tham chiếu**, không phải số lượng bắt buộc nếu repo vừa được bổ sung model/test. 13 model ban đầu gồm:

- 5 staging views: `stg_airlines`, `stg_airports`, `stg_planes`, `stg_weather`, `stg_flights`.
- 7 tables: `dim_date`, `dim_time_of_day`, `dim_airline`, `dim_airport`, `dim_plane`, `dim_weather`, `dim_flight_status`.
- 1 table: `fact_flight`.

## 8. Chạy thử dbt (không ghi audit SQL Server theo mặc định)

Vẫn ở `BI_mini-project\nyc_flights_dbt`:

```powershell
# A. Chạy lớp staging
 dbt run --select path:models/staging

# B. Chạy toàn bộ models để tạo/refresh tables và views trong dw
 dbt run

# C. Chạy các data tests đã khai báo
 dbt test

# D. Hoặc thay B + C bằng một lệnh
 dbt build
```

**Phân biệt:** `dbt run` tạo/refresh models; `dbt test` kiểm thử model đang có; `dbt build` chạy các resource được hỗ trợ cùng tests theo dependency order. **Không cần chạy cả `dbt run`, `dbt test` rồi thêm `dbt build`** cho một lần kiểm tra nếu không có mục đích cụ thể.

Lần chạy tham chiếu đã ghi log `dbt run`: `PASS=13 WARN=0 ERROR=0`, khoảng 9,29 giây. Điều đó xác nhận model chạy, **không chứng minh 43 tests đã pass**.

Kết quả gần nhất nằm ở:

```text
nyc_flights_dbt/target/run_results.json
nyc_flights_dbt/target/manifest.json
nyc_flights_dbt/logs/dbt.log
```

> File `run_results.json` có thể bị ghi đè sau mỗi lần `dbt run/test/build`. Không xem đây là lịch sử audit lâu dài. Lệnh dbt thuần **không tự ghi `meta.event_log`**, trừ khi project thực tế đã cấu hình hook hoặc cơ chế audit khác.

### Chạy riêng một model / test

```powershell
dbt run --select dim_airline
dbt test --select dim_airline
# Chạy model và các tests liên quan theo dependency selection của dbt
dbt build --select dim_airline
```

## 9. Kiểm tra kết quả DW bằng SSMS

**Mở Object Explorer → Databases → NYCFlightsBI → Tables / Views → Refresh**. Staging models dạng view được xem trong `Views`; Dimension/Fact ở `Tables`.

```sql
USE NYCFlightsBI;
GO
SELECT 'dim_date' AS model, COUNT(*) AS n FROM dw.dim_date
UNION ALL SELECT 'dim_time_of_day', COUNT(*) FROM dw.dim_time_of_day
UNION ALL SELECT 'dim_airline', COUNT(*) FROM dw.dim_airline
UNION ALL SELECT 'dim_airport', COUNT(*) FROM dw.dim_airport
UNION ALL SELECT 'dim_plane', COUNT(*) FROM dw.dim_plane
UNION ALL SELECT 'dim_weather', COUNT(*) FROM dw.dim_weather
UNION ALL SELECT 'dim_flight_status', COUNT(*) FROM dw.dim_flight_status
UNION ALL SELECT 'fact_flight', COUNT(*) FROM dw.fact_flight;
```

Theo bản mô hình đã được hướng dẫn và dữ liệu full năm 2013, kỳ vọng:

| Model | Số dòng kỳ vọng |
|---|---:|
| dim_date | 365 |
| dim_time_of_day | 24 |
| dim_airline | 16 |
| dim_airport | 104 |
| dim_plane | 3.323 |
| dim_weather | 26.115 |
| dim_flight_status | 4 |
| fact_flight | 336.776 |

**Các giá trị trên là mốc đối chiếu, không phải số đo từ máy người đọc.** Nếu staging chưa full hoặc logic model thay đổi, cần giải thích sự khác biệt thay vì xóa/sửa dữ liệu theo số mốc.

Kiểm tra phân loại trạng thái:

```sql
SELECT s.status_code, COUNT(*) AS n
FROM dw.fact_flight f
JOIN dw.dim_flight_status s ON f.flight_status_key = s.flight_status_key
GROUP BY s.status_code
ORDER BY s.status_code;
```

Mốc tham chiếu: `on_time=247246`, `late=80100`, `departed_no_arrival=1175`, `cancelled=8255`.

Kiểm tra tính duy nhất của fact key (truy vấn thành công khi không trả dòng):

```sql
SELECT flight_key, COUNT(*) AS n
FROM dw.fact_flight
GROUP BY flight_key
HAVING COUNT(*) > 1;
```

## 10. Kiểm thử audit vào SQL Server `meta` (nếu wrapper đã được commit)

**Có hai cách chạy; chỉ cách B mới yêu cầu wrapper:**

| Cách chạy | File dbt artifact | Ghi `meta.event_log` |
|---|---|---|
| A. `dbt run`, `dbt test`, `dbt build` | Có | **Không mặc định** |
| B. `python scripts/run_dbt_audit.py ...` | Có | **Có, khi wrapper và metadata đã setup đúng** |

**Cách B:** quay về `BI_mini-project` trước khi gọi script:

```powershell
# Từ thư mục nyc_flights_dbt
cd ..

# Nếu mới mở terminal và chưa bật venv
.\.venv\Scripts\Activate.ps1

# Kiểm tra file wrapper có trong repo
Test-Path .\scripts\run_dbt_audit.py

# Chạy test + audit, hoặc model + audit
python .\scripts\run_dbt_audit.py test
python .\scripts\run_dbt_audit.py run --select dim_airline

# Chạy toàn bộ mô hình + tests + audit (chỉ chạy khi muốn refresh DW)
python .\scripts\run_dbt_audit.py build
```

**Chỉ cần chọn một lệnh cho mỗi mục đích**, không chạy cả ba lệnh liên tiếp nếu không cần. Wrapper **tự gọi dbt**, không chạy `dbt build` riêng thêm lần nữa.

### 10.1. Điều kiện để wrapper lưu được audit

- Có `scripts/run_dbt_audit.py` trong repo; Python environment có `pyodbc` và dbt.
- Wrapper trỏ đến đúng `nyc_flights_dbt` và **server/database trên máy người chạy**. Bản hướng dẫn trước từng đặt `SERVER = r"DESKTOP-EF4Q034\SQLEXPRESS"` trong code: **phải thay theo máy**, hoặc tốt hơn sửa wrapper để đọc cấu hình từ biến môi trường.
- Trong `meta.package` đã có `dbt_nyc_flights`; status/event types của TV1 (`RUNNING`, `SUCCEEDED`, `FAILED`; `START`, `END`, `ERROR`, `VALIDATION`) tồn tại.
- Tài khoản Windows chạy Python có quyền INSERT/SELECT/UPDATE cần thiết trên `meta.package`, `meta.data_flow`, `meta.event_log`.

**Đăng ký package dbt một lần trong SSMS** (chỉ chạy nếu chưa có; không sửa/xóa package SSIS):

```sql
USE NYCFlightsBI;
GO
IF NOT EXISTS (
  SELECT 1 FROM meta.package WHERE package_name = 'dbt_nyc_flights'
)
BEGIN
  INSERT INTO meta.package(package_name, description)
  VALUES ('dbt_nyc_flights', N'dbt models and tests for NYC Flights DW');
END;
GO
```

**Lưu ý:** Nếu chưa có `meta.package`, `meta.event_log` hoặc các bảng liên quan thì phải triển khai phần metadata của TV1 trước. Không tự tạo bảng thứ hai trùng tên hay xóa lịch sử của TV1.

### 10.2. Xem lịch sử audit trong SSMS

```sql
USE NYCFlightsBI;
GO
SELECT TOP (50)
  e.event_log_key, e.run_id, p.package_name,
  d.flow_name, et.event_code, s.status_code,
  e.event_at_utc, e.rows_inserted, e.message
FROM meta.event_log e
JOIN meta.package p ON p.package_key = e.package_key
LEFT JOIN meta.data_flow d ON d.data_flow_key = e.data_flow_key
JOIN meta.event_type et ON et.event_type_key = e.event_type_key
JOIN meta.status s ON s.status_key = e.status_key
WHERE p.package_name = 'dbt_nyc_flights'
ORDER BY e.event_log_key DESC;
```

Kết quả cần có event `START` và `END`/`ERROR`, cùng các event node tương ứng. Nếu không có dòng mới, **chưa thể khẳng định audit SQL Server đã hoạt động**. Lệnh wrapper đã từng được hướng dẫn, nhưng chưa có log xác minh từ database của mọi thành viên.

> **Quan trọng:** trường `adapter_response.rows_affected` trong JSON không nhất thiết là số dòng *INSERT mới* vào DW. Nếu code wrapper không đo được số dòng thực, để `rows_inserted` là NULL; không tự coi nó là `rows_inserted`.

## 11. Sinh docs và xem lineage

Trong `nyc_flights_dbt`:

```powershell
dbt docs generate
dbt docs serve
```

Mở URL được in ra terminal (thường là `http://localhost:8080`). Kiểm tra phụ thuộc: `staging source → stg_* → dim_* → fact_flight`. Dừng server docs bằng `Ctrl+C`.

## 12. Lỗi thường gặp

| Hiện tượng | Nguyên nhân khả dĩ | Cách xử lý |
|---|---|---|
| `dbt: The term 'dbt' is not recognized` | Chưa activate venv / cài sai môi trường | `..\.venv\Scripts\Activate.ps1`, `dbt --version` |
| `Test-Path .\.venv\Scripts\Activate.ps1` → False | `.venv` ở thư mục cha hoặc chưa tạo | `Test-Path ..\.venv\Scripts\Activate.ps1`; nếu chưa có thì tạo ở root |
| `Could not find profile` | Thiếu `profiles.yml` hoặc tên `profile:` khác | Kiểm tra `$env:USERPROFILE\.dbt\profiles.yml` |
| `ODBC Driver ... not found` | Chưa cài driver hoặc sai tên | Cài ODBC Driver 18; kiểm tra `Get-OdbcDriver` |
| `dbt debug` kết nối thất bại | Sai instance/port/quyền/TCP/IP/cert | Kiểm tra SSMS, Configuration Manager và profile |
| `Invalid object name staging.*` | Chưa chạy TV1 hoặc sai database | Kiểm tra 5 bảng staging trong SSMS |
| `Invalid object name dw.*` | Chưa chạy model hoặc chưa refresh | `dbt run`, refresh Object Explorer |
| `run_results.json` not found | Đọc sai relative path hoặc chưa chạy dbt | Dùng đường dẫn `nyc_flights_dbt\target\run_results.json` |
| Wrapper audit báo lỗi metadata | Chưa đăng ký package, thiếu quyền hoặc sai server | Kiểm tra mục 10 |
| Tests FAIL | Có dữ liệu/ràng buộc không khớp | Đọc tên test, SQL failure; **không xóa tùy tiện staging** |
| `dbt build` chạy lâu/refresh tables | Materialization dạng table | Thực hiện vào lúc không có SSIS/Power BI đang sử dụng chung nếu ảnh hưởng |

## 13. Quy tắc an toàn khi làm việc nhóm

- **Không chạy** `06_reset_incremental_demo_once.sql` hay script có `DELETE/TRUNCATE/DROP` trên database dùng chung. Các file 05–07 của TV1 dành cho kiểm thử demo có điều kiện, không phải setup thường ngày.
- Không chạy SSIS Full Load đồng thời với `dbt run/build`.
- Không đưa thông tin mật, mật khẩu, `.venv`, `target/`, `logs/`, `profiles.yml` cá nhân lên Git. Kiểm tra `.gitignore`.
- `dbt run` trên table materialization có thể xây dựng lại bảng DW; cân nhắc khi TV3 đang dùng Power BI kết nối trực tiếp.
- Nếu nhiều người dùng **chung một SQL Server/database**, hãy thống nhất người chạy chính. Nếu mỗi người tạo `NYCFlightsBI` ở local, dữ liệu và audit **không đồng bộ tự động giữa các máy**.
- Audit của TV1 (SSIS) và audit của TV2 (dbt) có thể cùng nằm trong `meta`; không thay đổi/xóa log của TV1.

## 14. Checklist nghiệm thu cho người chạy thử

- [ ] Clone/pull repo và tìm thấy `nyc_flights_dbt/dbt_project.yml`.
- [ ] `.venv` được tạo/kích hoạt, `dbt --version` hoạt động.
- [ ] `profiles.yml` dùng đúng SQL Server instance của máy; `dbt debug` pass.
- [ ] SSMS có `NYCFlightsBI.staging` và các bảng CSV đã được nạp.
- [ ] `dbt parse` và `dbt ls` nhận diện models/sources/tests.
- [ ] `dbt build` hoặc `dbt run` + `dbt test` hoàn thành theo kết quả thực tế.
- [ ] SSMS hiển thị 7 dimension tables, 1 fact table và 5 staging views trong `dw`.
- [ ] Đếm dòng Fact, kiểm tra khóa trùng và trạng thái chuyến bay.
- [ ] `dbt docs generate` tạo tài liệu, xem được lineage.
- [ ] **Nếu thử audit:** wrapper chạy được và truy vấn `meta.event_log` có dòng mới tương ứng với lần chạy.
- [ ] Lưu ảnh terminal, SSMS, test result và audit SQL Server làm bằng chứng bàn giao.

## 15. Bộ lệnh nhanh (cheat sheet)

**Khi mở PowerShell ở thư mục `Theory project`**:

```powershell
cd .\BI_mini-project
.\.venv\Scripts\Activate.ps1
cd .\nyc_flights_dbt

dbt debug
dbt parse
dbt build
```

**Nếu chỉ kiểm thử dữ liệu đã xây và không cần refresh DW**:

```powershell
dbt test
```

**Nếu muốn ghi audit qua wrapper đã cài (đứng tại `nyc_flights_dbt`)**:

```powershell
cd ..
python .\scripts\run_dbt_audit.py test
```

**Kết thúc**:

```powershell
deactivate
```

---

### Tài liệu đối chiếu trong repo

- `HUONG_DAN_SETUP_VA_CHAY.md` — setup TV1, nạp dữ liệu bằng SSIS và audit nguồn.
- `HUONG_DAN_TV1.md` — hướng dẫn vận hành TV1.
- `sql/01_create_staging_meta.sql` — cấu trúc staging và metadata gốc.
- `nyc_flights_dbt/dbt_project.yml` và `nyc_flights_dbt/models/` — cấu hình và logic thực tế của TV2; **ưu tiên code đã commit nếu khác ví dụ trong tài liệu này**.

**Gợi ý lưu tài liệu này tại:** `docs/HUONG_DAN_CHAY_THU_DBT_TV2.md`.
