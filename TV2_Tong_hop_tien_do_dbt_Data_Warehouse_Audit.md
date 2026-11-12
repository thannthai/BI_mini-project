# TỔNG HỢP TIẾN ĐỘ THÀNH VIÊN 2 — DBT, DATA WAREHOUSE VÀ AUDIT

**Dự án:** Hệ thống Business Intelligence tích hợp AI — NYC Flights 2013  
**Vai trò:** Thành viên 2 (TV2) — dbt và Data Warehouse  
**Ngày tổng hợp:** 12/11/2026  
**Cơ sở:** Báo cáo nhóm, `phan_cong.md`, tài liệu & script TV1 đã cung cấp, cấu trúc project và nhật ký lệnh do TV2 chia sẻ trong hội thoại.

> **Quy ước trạng thái:** **Đã xác nhận** = có log, ảnh SSMS hoặc file được chia sẻ; **Đã tạo/đã cấu hình (người dùng cho biết)** = có xác nhận của TV2 nhưng chưa xem toàn bộ file nguồn; **Đã hướng dẫn/chưa xác nhận** = có mã hoặc hướng dẫn trong hội thoại, nhưng chưa có bằng chứng đã chạy. Không được đưa mục cuối vào báo cáo như kết quả thực nghiệm đã hoàn tất.

## 1. Phạm vi và kiến trúc nhóm

Luồng dữ liệu của dự án:

```text
5 CSV NYC Flights 2013
    ↓
TV1: Visual Studio + SSDT/SSIS (Full/Incremental Load)
    ↓
SQL Server database: NYCFlightsBI
    ├── staging: airlines, airports, planes, weather, flights
    ├── meta: metadata, logging & audit
    └── dw: Data Warehouse
             ↑
      TV2: dbt (models, tests, docs, audit)
             ↓
      TV3: Power BI; TV4: Generative AI
```

TV2 phụ trách rà soát thiết kế DW Chương 4; thực hiện Chương 6 (biến đổi và nạp DW), Chương 7 (kiểm thử chất lượng), audit phía dbt ở mục 5.6; hướng dẫn chạy phần dbt; bàn giao DW/KPI cho TV3–TV4. Theo phân công có hai mốc: **M2a** (DW bản đầu) và **M2** (DW hoàn chỉnh, tests, docs, backup). TV2 không cần dựng lại package SSIS của TV1.

## 2. Các tài nguyên đã nhận và kiểm tra

### 2.1. Dữ liệu và tài liệu

- Năm tệp nguồn: `nyc_flights.csv`, `nyc_weather.csv`, `nyc_planes.csv`, `nyc_airports.csv`, `nyc_airlines.csv`.
- Tài liệu: `Bao_cao_Mini_Project_BI_TV1_snapshot.pdf`, `phan_cong.md`, `data_profiling.md`, `HUONG_DAN_SETUP_VA_CHAY.md`, `HUONG_DAN_TV1.md`.
- Script khởi tạo TV1: `01_create_staging_meta.sql` và các script SSIS/incremental/audit khác (bao gồm `12_quality_audit_v2.sql`).
- Project SSIS từ TV1: `NYCFlights_ETL.zip`, gồm `NYCFlights_ETL.slnx`, `.dtproj`, `01_FullLoad.dtsx`, `02_IncrementalLoad.dtsx`, `Project.params`.
- Hai tài liệu SQL thiết kế/kiểm tra DW đã được tạo trong quá trình trao đổi: `TV2_Create_Dimensions_Fact_NYCFlightsBI_v2.sql` (DDL tham khảo) và `TV2_02_validate_dw.sql` (kiểm tra). **Chưa có xác nhận TV2 đã chạy các file SQL này.**

### 2.2. Database và schema

- **Đã xác nhận bằng ảnh SSMS:** SQL instance `DESKTOP-EF4Q034\SQLEXPRESS`; database `NYCFlightsBI`; người dùng database `dbo` trong phiên kiểm tra.
- Ba schema **đều tồn tại**: `staging`, `dw`, `meta`.
- Kiểm tra quyền bằng `HAS_PERMS_BY_NAME` trả về `1` cho các quyền đã thử: đọc `staging`, ALTER schema `dw`, CREATE TABLE.
- TV2 báo đã thấy các bảng staging trong SSMS. **Chưa có ảnh/bảng kết quả đếm từng bảng staging ở thời điểm tổng hợp**; không khẳng định số lượng hàng đã được TV2 đối chiếu.

Số dòng nguồn **theo profiling/báo cáo**, dùng làm mốc đối chiếu, không phải kết quả đo mới trên máy TV2:

| Bảng nguồn | Số dòng chuẩn tham chiếu |
|---|---:|
| `staging.flights` | 336.776 |
| `staging.weather` | 26.115 |
| `staging.planes` | 3.322 |
| `staging.airports` | 1.458 |
| `staging.airlines` | 16 |

### 2.3. Metadata TV1 đã thiết kế

Script TV1 định nghĩa các bảng:

| Bảng | Mục đích |
|---|---|
| `meta.package` | Danh mục package/pipeline |
| `meta.status` | RUNNING / SUCCEEDED / FAILED |
| `meta.event_type` | START / END / ERROR / VALIDATION |
| `meta.data_flow` | Luồng xử lý, trạng thái, watermark LSET/CET, đếm dòng |
| `meta.event_log` | Nhật ký event theo `run_id` và khóa ngoại |
| `meta.ingest_error` | Lỗi kỹ thuật khi nạp nguồn bởi SSIS (không phải business reject của dbt) |

Theo DDL TV1, `meta.event_log` dùng `run_id UNIQUEIDENTIFIER`, liên kết `package_key`, `data_flow_key`, `event_type_key`, `status_key` và có `event_at_utc`, `rows_read`, `rows_inserted`, `rows_rejected`, `message`. Các khóa ngoại yêu cầu đăng ký package/flow/status/event type hợp lệ trước khi INSERT. Các trường `lset`, `cet` là watermark theo ngày của SSIS; không dùng chúng làm timestamp audit dbt.

## 3. Project dbt TV2 đã thiết lập

**TV2 đã cho biết tự tạo cấu trúc sau:**

```text
nyc_flights_dbt/
├── dbt_project.yml
├── models/
│   ├── staging/
│   │   ├── sources.yml
│   │   ├── stg_airlines.sql
│   │   ├── stg_airports.sql
│   │   ├── stg_planes.sql
│   │   ├── stg_weather.sql
│   │   └── stg_flights.sql
│   └── marts/
│       ├── dimensions/
│       │   ├── dim_date.sql
│       │   ├── dim_time_of_day.sql
│       │   ├── dim_airline.sql
│       │   ├── dim_airport.sql
│       │   ├── dim_plane.sql
│       │   ├── dim_weather.sql
│       │   └── dim_flight_status.sql
│       ├── facts/
│       │   └── fact_flight.sql
│       └── schema.yml
├── macros/
└── tests/
```

Năm `stg_*` được tạo ở dạng **view**; 7 Dimension và một Fact được materialize thành **table**. Tất cả nằm ở schema `dw`, phù hợp log thực thi. Trong cấu trúc/log được chia sẻ có **13 model**, chưa thấy hai model view role-playing `dim_origin_airport`/`dim_dest_airport` (đã được gợi ý, nhưng chưa có bằng chứng triển khai).

Các quy tắc xử lý đã được hướng dẫn cho các model:

- Giữ nguyên NULL và độ trễ âm; không thay độ trễ NULL bằng 0; giữ giờ HHMM kể cả 2400.
- `staging.planes.manufacture_year` là năm sản xuất do TV1 đổi tên từ `planes.year`.
- Nối weather theo `(origin, time_hour)` UTC, không theo giờ địa phương; loại outlier gió `wind_speed > 200 mph` ở lớp biến đổi, nhưng cần ghi reject chính thức vào `meta.dq_reject`.
- Thành viên Unknown key `-1` để giữ chuyến không khớp thông tin máy bay/sân bay/thời tiết.
- `fact_flight` có grain một chuyến theo lịch, định danh bằng bảy trường `(year, month, day, carrier, flight, origin, sched_dep_time)`.
- Bốn trạng thái theo `dep_time`, `arr_delay` và ngưỡng 15 phút: on_time, late, departed_no_arrival, cancelled.

**Giới hạn kiểm chứng:** Các quy tắc trên được mô tả/hướng dẫn trong hội thoại và nguồn thiết kế, **không phải toàn bộ SQL model thực tế đã được TV2 upload để kiểm tra từng dòng**.

## 4. Bằng chứng `dbt run` toàn bộ project — ĐÃ XÁC NHẬN

TV2 đã cung cấp log terminal:

```text
Running with dbt=1.12.6
Registered adapter: sqlserver=1.12.2
Found 13 models, 43 data tests, 5 sources, 578 macros
Concurrency: 4 threads (target='dev')
Finished running 8 table models, 5 view models in 9.29 seconds.
Completed successfully
PASS=13 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=13
```

13 model được log tạo thành công:

| Nhóm | Model | Materialization |
|---|---|---|
| Staging | `stg_airlines` | view |
| Staging | `stg_airports` | view |
| Staging | `stg_flights` | view |
| Staging | `stg_planes` | view |
| Staging | `stg_weather` | view |
| Dimension | `dim_date` | table |
| Dimension | `dim_time_of_day` | table |
| Dimension | `dim_airline` | table |
| Dimension | `dim_airport` | table |
| Dimension | `dim_plane` | table |
| Dimension | `dim_weather` | table |
| Dimension | `dim_flight_status` | table |
| Fact | `fact_flight` | table |

**Kết luận được phép rút ra:** dbt đã chạy hết 13 model thành công và tạo quan hệ tương ứng trong schema `dw`. **Chưa thể từ log này kết luận** số dòng Fact đúng 336.776, mọi quan hệ khóa đúng, các KPI khớp báo cáo hay 43 tests đều PASS: `dbt run` không thực hiện toàn bộ các data test.

## 5. Thí nghiệm audit từ `run_results.json` — ĐÃ XÁC NHẬN

TV2 đã chạy riêng:

```powershell
dbt run --select dim_airline
```

Và gửi nội dung `target/run_results.json` cho lượt chạy đó. Các trường quan trọng:

| Thuộc tính | Giá trị ghi nhận |
|---|---|
| `dbt_version` | `1.12.6` |
| `invocation_id` | `34727464-e0d8-441d-a6b8-73d1577bff8f` |
| `unique_id` | `model.nyc_flights_dbt.dim_airline` |
| `status` | `success` |
| `relation_name` | `"NYCFlightsBI"."dw"."dim_airline"` |
| `execution_time` | `0.313999...` giây |
| `adapter_response._message` | `OK` |
| `adapter_response.rows_affected` | `16` |
| `elapsed_time` | `0.513995...` giây |
| `generated_at` | `2026-11-12T08:19:31.922014Z` (UTC) |

`rows_affected` là phản hồi của adapter, **không tự động tương đương số dòng mới nạp**; để xác minh số dòng thực trong DW cần `SELECT COUNT(*)` bằng SSMS.

### 5.1. Script đọc audit dễ hiểu

Một script `scripts/read_dbt_audit.py` đã được hướng dẫn để tóm tắt JSON thành bảng. Lần đầu TV2 chạy từ thư mục gốc `BI_mini-project` và gặp lỗi:

```text
FileNotFoundError: [Errno 2] No such file or directory:
 'target\\run_results.json'
```

Nguyên nhân đã xác định: đường dẫn tương đối trỏ vào `BI_mini-project/target` thay vì `BI_mini-project/nyc_flights_dbt/target`.

Đã hướng dẫn chỉnh thành đường dẫn dựa trên vị trí file script:

```python
ROOT_DIR = Path(__file__).resolve().parent.parent
path = ROOT_DIR / "nyc_flights_dbt" / "target" / "run_results.json"
```

**Trạng thái:** có code hướng dẫn sửa; TV2 chưa gửi log xác nhận việc chạy lại script thành công sau khi sửa.

## 6. Audit ghi vào SQL Server — ĐÃ THIẾT KẾ

Sau khi TV2 cung cấp toàn bộ DDL `meta` của TV1, đã thống nhất hướng triển khai:

1. Đăng ký package `dbt_nyc_flights` vào `meta.package` (INSERT có `NOT EXISTS`).
2. Tạo wrapper `scripts/run_dbt_audit.py` sử dụng `pyodbc` và Windows Authentication.
3. Khi gọi wrapper: ghi START vào `meta.event_log`; chạy `dbt run`/`test`/`build`; đọc `target/run_results.json`; đăng ký từng model/test vào `meta.data_flow`; ghi event của node; ghi END hoặc ERROR cho cả run.
4. Dùng một `run_id` cho các event trong cùng lượt; lưu `unique_id`, `invocation_id`, `duration`, `rows_affected` và lỗi trong message.
5. Không gán `adapter_response.rows_affected` vào `rows_inserted` nếu chưa xác định đúng ngữ nghĩa.

Các lệnh dự kiến:

```powershell
python -m pip install pyodbc
python scripts/run_dbt_audit.py run --select dim_airline
python scripts/run_dbt_audit.py run
python scripts/run_dbt_audit.py test
python scripts/run_dbt_audit.py build
```

**Chưa có bằng chứng TV2 đã tạo/chạy wrapper, đăng ký package dbt trong `meta.package`, hoặc thấy event dbt trong SSMS.** Vì vậy **không ghi rằng audit dbt trong SQL Server đã hoàn tất**.

Cũng chưa có bằng chứng thử `on-run-end` khi model lỗi, hay cơ chế tránh ghi trùng giữa hook và wrapper. `run_results.json` chỉ là artifact tại project dbt và có thể được thay thế ở các lần chạy sau.

## 7. Những việc còn phải thực hiện và lưu bằng chứng

| Ưu tiên | Công việc | Bằng chứng cần thu |
|---|---|---|
| P0 | Chạy `dbt test` hoặc `dbt build` | Log PASS/WARN/ERROR của **43 data tests** |
| P0 | Đối chiếu DW bằng SSMS | Row count tám bảng, count fact, các trạng thái, Unknown, khóa trùng |
| P0 | Đối chiếu KPI với nguồn/báo cáo | Đúng giờ 75,53%; trễ 24,47%; hủy 2,45%; trung bình arr_delay 6,90 phút, nếu đúng nguồn |
| P1 | Xác nhận `read_dbt_audit.py` sau khi sửa path | Console audit report đã chạy thực tế |
| P1 | Chạy audit wrapper thành công | `meta.event_log` có START, event model, END với cùng run_id |
| P1 | Thử audit model lỗi | `ERROR/FAILED`, lỗi được ghi, DW hiện có không bị ảnh hưởng |
| P1 | Thử `on-run-end` riêng và ghi rõ giới hạn | Log hook chạy/không chạy ở các kiểu lỗi; tránh log kép |
| P1 | Tích hợp `meta.dq_reject` và tham số `meta.business_rule` | DDL đã thống nhất với TV4, bản ghi reject gió outlier và rule_key |
| P1 | `dbt docs generate`, `dbt docs serve` | Ảnh documentation và lineage |
| P2 | Kiểm chứng sau incremental 12 tháng của TV1 | So sánh staging ↔ Fact, re-run/no duplicate |
| P2 | Bàn giao M2 cho TV3/TV4 | Backup `.bak`, cấu trúc bảng, truy vấn KPI, hướng dẫn chạy, ảnh bằng chứng |

Các mốc tham chiếu (từ profiling/báo cáo, **không phải số đo hiện tại của TV2**):

| Nội dung | Giá trị tham chiếu |
|---|---:|
| Tổng Fact | 336.776 chuyến |
| on_time | 247.246 |
| late | 80.100 |
| departed_no_arrival | 1.175 |
| cancelled | 8.255 |
| dim_date / time / airline / airport / plane / weather / status | 365 / 24 / 16 / 104 / 3.323 / 26.115 / 4 |
| Plane Unknown / Weather Unknown / Destination Unknown | 52.606 / 1.556 / 7.602 |

## 8. Câu lệnh kiểm tra và tiếp tục thực hành

### 8.1. Chạy tests từ thư mục dbt

```powershell
cd nyc_flights_dbt
dbt test
# Hoặc:
dbt build
```

### 8.2. Kiểm tra DW trong SSMS

```sql
USE NYCFlightsBI;
GO
SELECT 'dim_date' AS model, COUNT(*) AS rows_count FROM dw.dim_date
UNION ALL SELECT 'dim_time_of_day', COUNT(*) FROM dw.dim_time_of_day
UNION ALL SELECT 'dim_airline', COUNT(*) FROM dw.dim_airline
UNION ALL SELECT 'dim_airport', COUNT(*) FROM dw.dim_airport
UNION ALL SELECT 'dim_plane', COUNT(*) FROM dw.dim_plane
UNION ALL SELECT 'dim_weather', COUNT(*) FROM dw.dim_weather
UNION ALL SELECT 'dim_flight_status', COUNT(*) FROM dw.dim_flight_status
UNION ALL SELECT 'fact_flight', COUNT(*) FROM dw.fact_flight;

SELECT s.status_code, COUNT(*) AS total_flights
FROM dw.fact_flight AS f
JOIN dw.dim_flight_status AS s
    ON f.flight_status_key = s.flight_status_key
GROUP BY s.status_code;

SELECT COUNT(*) AS total_flights,
       SUM(CASE WHEN plane_key = -1 THEN 1 ELSE 0 END) AS unknown_plane,
       SUM(CASE WHEN weather_key = -1 THEN 1 ELSE 0 END) AS unknown_weather,
       SUM(CASE WHEN dest_airport_key = -1 THEN 1 ELSE 0 END) AS unknown_dest
FROM dw.fact_flight;
```

### 8.3. Khi đã chạy audit wrapper: xem `meta` trong SSMS

```sql
USE NYCFlightsBI;
GO
SELECT TOP (100)
    e.event_log_key, e.run_id, p.package_name,
    d.flow_name, et.event_code, s.status_code,
    e.event_at_utc, e.rows_inserted, e.message
FROM meta.event_log AS e
JOIN meta.package AS p ON p.package_key = e.package_key
LEFT JOIN meta.data_flow AS d ON d.data_flow_key = e.data_flow_key
JOIN meta.event_type AS et ON et.event_type_key = e.event_type_key
JOIN meta.status AS s ON s.status_key = e.status_key
WHERE p.package_name = 'dbt_nyc_flights'
ORDER BY e.event_log_key DESC;
```

### 8.4. Tạo dbt docs

```powershell
cd nyc_flights_dbt
dbt docs generate
dbt docs serve
```

## 9. Tóm tắt để đưa vào báo cáo/trao đổi nhóm

> TV2 đã tiếp nhận SQL Server staging và hợp đồng metadata do TV1 bàn giao; đã dựng project dbt gồm năm staging views, bảy dimensions và một fact. Lần chạy `dbt run` ngày 12/11/2026 hoàn thành 13/13 models, không lỗi, thời gian 9,29 giây. TV2 cũng đã kiểm tra artifact audit của lượt chạy `dim_airline`: trạng thái `success`, adapter phản hồi `rows_affected = 16`, thời gian chạy model khoảng 0,314 giây. Các bước đối chiếu số dòng/KPI, chạy 43 dbt tests, docs, thử lỗi và ghi audit vào `meta.event_log` đã được xác định/hướng dẫn nhưng **chưa có log xác nhận hoàn tất** trong cuộc trao đổi.

---

**Nguyên tắc làm báo cáo:** chỉ chụp ảnh và nêu kết quả từ lần chạy thật trên máy. Không mô tả mã mẫu/đề xuất là phần đã triển khai hoặc đã kiểm chứng. Không chạy script reset Incremental của TV1 trên database dùng chung nếu chưa có phương án demo tách biệt và thống nhất với nhóm.
