# Chương 5. Nạp dữ liệu staging bằng SSIS — bản nháp TV1

Ngày kiểm chứng: 09/11/2026. Nội dung chỉ mô tả phần đã triển khai; xem các mục còn mở cuối chương trước khi ghép báo cáo chính thức.

## 5.1. Tổ chức package và môi trường

Hệ thống nạp dữ liệu gồm `01_FullLoad.dtsx` và `02_IncrementalLoad.dtsx`, lưu trong project `ssis/NYCFlights_ETL/NYCFlights_ETL`. Nguồn là năm CSV NYC Flights 2013; đích là database SQL Server `NYCFlightsBI`. Môi trường kiểm chứng dùng SQL Server 17.0.1000.7, SSIS runtime 64 bit và Microsoft OLE DB Driver for SQL Server.

Schema `staging` lưu dữ liệu đã ép kiểu, schema `meta` lưu trạng thái vận hành và watermark. Schema `dw` dành cho giai đoạn của TV2. Kiến trúc triển khai phía TV1 phù hợp chuỗi CSV → SSIS → staging/meta; phần staging → dbt → DW → Power BI/AI chưa được kiểm chứng trong lượt bàn giao này.

## 5.2. Full Load

Package Full Load chuẩn bị bảng đích, lần lượt nạp airlines, airports, planes, weather và flights, rồi đối chiếu số dòng và ghi kết quả. Các Data Flow gồm Flat File Source, xử lý NULL bằng Derived Column, Data Conversion, Row Count và OLE DB Destination. Nhánh lỗi chuyển kiểu được thiết kế để lưu dữ liệu lỗi vào `meta.ingest_error`.

| Nguồn | Đích | Số dòng kiểm chứng |
|---|---|---:|
| nyc_airlines.csv | staging.airlines | 16 |
| nyc_airports.csv | staging.airports | 1.458 |
| nyc_planes.csv | staging.planes | 3.322 |
| nyc_weather.csv | staging.weather | 26.115 |
| nyc_flights.csv | staging.flights | 336.776 |

Tổng cộng 367.687 dòng. Kết quả lấy từ truy vấn database thật tại `evidence/sql_handoff.json`; không suy ra chỉ từ số dòng CSV.

Chuỗi `NA` được đổi thành SQL NULL. Độ trễ thiếu không được điền bằng 0 vì sẽ thay đổi ý nghĩa thống kê. Cột năm chế tạo máy bay được đổi tên từ `year` sang `manufacture_year`. HHMM 2400 và giá trị gió bất thường được giữ ở staging để xử lý có truy vết ở bước sau. `time_hour` biểu diễn UTC, còn các trường lịch nguồn giữ giờ địa phương New York; không áp dụng phép cộng/trừ giờ cố định thay cho xử lý timezone/DST.

Lượt chạy kiểm chứng cuối của Full Load trả `DTSER_SUCCESS (0)`. Mapping year_num/month_num/day_num đã sửa; lượt kiểm chứng mới nhất không có warning.

## 5.3. Incremental Load theo tháng

Incremental xử lý weather và flights theo tháng của năm 2013. `Read Next Month` đọc checkpoint; vòng lặp chuẩn bị tháng, nạp weather trước flights vào hai bảng đệm, sau đó gọi Commit Batch. Khoảng batch dùng dạng nửa mở `[batch_start, batch_end_exclusive)` để tránh trùng biên tháng.

`meta.usp_begin_incremental` tạo run_id và ghi START. `meta.usp_commit_incremental` so sánh buffer với `meta.batch_control`, kiểm tra tháng và khóa trùng, chèn các khóa chưa tồn tại rồi cập nhật cả hai watermark trong một transaction. Khi lỗi, transaction rollback và ghi ERROR; không tiến LSET. Chạy lại batch đã có không chèn thêm và không làm giảm checkpoint.

| Tháng | Weather | Flights |
|---|---:|---:|
| 1 | 2.226 | 27.004 |
| 2 | 2.010 | 24.951 |
| 3 | 2.227 | 28.834 |
| 4 | 2.159 | 28.330 |
| 5 | 2.232 | 28.796 |
| 6 | 2.160 | 28.243 |
| 7 | 2.228 | 29.425 |
| 8 | 2.217 | 29.327 |
| 9 | 2.159 | 27.574 |
| 10 | 2.212 | 28.889 |
| 11 | 2.141 | 27.268 |
| 12 | 2.144 | 28.135 |
| Tổng | 26.115 | 336.776 |

Đủ 12 tháng có số dòng thực tế bằng kỳ vọng. Hai checkpoint kết thúc ở `2014-01-01`; khi đã hoàn tất năm, package trả tháng 13 và không thực hiện thêm batch. Lượt kiểm chứng cuối thành công là no-op tại checkpoint này, không được mô tả là vừa nạp mới 12 tháng. Bằng chứng nạp mới 12 tháng nằm trong ledger sau DEMO_RESET và truy vấn `07_validate_incremental_demo.sql`.

## 5.4. Kiểm tra trước, trong và sau nạp

Trước nạp, kiểm tra tồn tại nguồn, cấu trúc CSV và cấu hình connection; số dòng và SHA-256 được lưu trong `evidence/config_audit.json`. Trong nạp, Data Conversion kiểm tra kiểu, Row Count theo dõi số dòng, batch controls kiểm tra số dòng từng tháng. Sau nạp, đối chiếu tổng, khóa trùng, snapshot và quy tắc chất lượng.

Baseline dưới đây được xây dựng trước khi nhận outline GitHub và khác mã R1–R5 chính thức trong outline đó; xem `docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md`. Không coi đây là xác nhận đã đáp ứng đầy đủ bộ quy tắc trong outline. Full Load đã có task Quality Audit tự gọi `meta.usp_quality_audit` trước Log Success.

| Nhóm | Nội dung | Kết quả kiểm chứng |
|---|---|---|
| R1 | Tổng dòng 5 bảng và khóa tự nhiên trùng | 7 PASS |
| R2 | Calendar, HHMM, giờ/phút khớp lịch bay | 3 PASS |
| R3 | NA/NULL khớp snapshot nguồn | 8 PASS |
| R4 | Gió cực đoan, miền độ ẩm và hướng gió | 2 PASS, 1 WARN |
| R5 | Carrier, origin, weather, tailnum và destination | 2 PASS, 3 WARN |

Tổng: 26 phép kiểm tra, 22 PASS, 4 WARN, 0 FAIL. Audit ghi năm event VALIDATION, mỗi event chứa JSON các phép kiểm tra của một nhóm. Trạng thái SUCCEEDED của audit biểu thị việc thực thi kiểm tra thành công; chất lượng từng phép kiểm tra đọc trong payload.

| Ngoại lệ/thiếu liên kết | Số dòng | Quyết định tại staging |
|---|---:|---|
| wind_speed > 1000 mph | 1 | Giữ và cảnh báo; đây là chẩn đoán outlier đã biết của nguồn, không phải ngưỡng khí tượng tổng quát |
| Chuyến bay không ghép được weather theo origin + time_hour | 1.556 | Giữ chuyến bay; TV2/TV3 công bố độ phủ khi phân tích thời tiết |
| tailnum có giá trị nhưng không tra được planes | 50.094 | Giữ mã gốc; dùng Unknown ở DW theo thiết kế TV2 |
| Destination không tra được airports | 7.602 | Giữ chuyến bay và mã gốc; xử lý dimension thiếu ở DW |

NULL tiêu biểu được kiểm chứng: manufacture_year 70; plane speed 3.299; dep_delay 8.255; arr_delay 9.430; tailnum 2.512; pressure 2.729; wind_gust 20.778. Đây là thiếu dữ liệu nguồn được giữ lại, không phải dòng bị reject do lỗi ép kiểu.

## 5.5. Logging, lỗi và khả năng chạy lại

`meta.package`, `meta.data_flow`, `meta.status`, `meta.event_type`, `meta.event_log` lưu package/flow, START/END/ERROR/VALIDATION, số dòng và run_id. `meta.ingest_error` lưu source_file, raw_payload, mã lỗi và ErrorColumn; ErrorColumn là lineage ID của SSIS, không tự diễn giải thành số thứ tự cột CSV. `error_at_utc` dùng default của SQL nên Destination có thể để unmapped nếu default còn tồn tại.

Trong kiểm thử trước đó, Commit Batch đã từ chối buffer flights chứa cả năm thay vì đúng tháng; sau khi sửa nhánh Conditional Split, số dòng tháng khớp và commit thành công. Bảng đích sau Incremental có 0 nhóm khóa trùng. Bốn phép so sánh `EXCEPT` hai chiều giữa weather/flights đích và snapshot Full Load đều có 0 dòng khác biệt.

Package Incremental có OnError gọi `meta.usp_log_incremental_error`; hiện chưa có bằng chứng một bài tiêm lỗi riêng xác nhận handler mới này hoạt động từ SSIS. Không dùng sự tồn tại của procedure để khẳng định đã kiểm thử nhánh lỗi đó.

Data Conversion của Incremental weather đã đặt RedirectRow cho lỗi và truncation của 14 output. Weather Error Details dùng FailComponent cho lỗi nội bộ; nhánh ghi lỗi đã nối. Lượt dữ liệu sạch không còn warning, nhưng vẫn cần kiểm thử bằng nguồn lỗi thử tách riêng và xác nhận không tiến watermark trước nghiệm thu cuối.

## 5.6. Audit phía SSIS và hợp đồng metadata

SQL setup tạo metadata tối thiểu; audit chất lượng dùng bảng `meta.event_log` hiện có để tránh tự đặt schema mở rộng của TV4. Kết quả chi tiết và schema contract xuất tại `evidence/sql_handoff.json`, `evidence/quality_audit.json`. Không coi các bảng `ds_*`, `data_mapping`, `dq_rule`, `dq_reject` hoặc audit dbt là đã được hoàn thành khi chưa có triển khai tương ứng.

TV4 cần chốt schema metadata mở rộng và ánh xạ baseline R1–R5 sang rule_key chính thức. TV2 thực hiện kiểm thử/chấp thuận staging, biến đổi DW và các audit dbt. Audit baseline đã được gọi tự động từ Full Load và vẫn có thể chạy độc lập bằng SQL.

## Bằng chứng và điều kiện nghiệm thu

- `evidence/runs/latest_run.json` và các log được tham chiếu: exit code cả hai package.
- `evidence/sql_handoff.json`: row counts, checkpoint, 12 tháng, snapshot, schema và lịch sử log.
- `evidence/incremental_validation.txt`: kết quả truy vấn đối chiếu demo.
- `evidence/quality_audit.json`: 26 phép kiểm tra, các WARN có số dòng.
- `evidence/config_audit.json`: kiểm kê CSV, SHA-256 và cấu hình package đọc từ file đã lưu.
- Ảnh `evidence/06_incremental_noop_success.png`: lần chạy Incremental đã hoàn tất năm; không thay thế ảnh 12 batch.

Cần bổ sung ảnh Control Flow/Data Flow rõ toàn bộ, bài kiểm thử OnError Incremental riêng, đối chiếu bộ quy tắc/schema theo outline GitHub, chạy lại từ setup trên máy thành viên và review của TV2. Chưa đánh dấu mảng TV1 nghiệm thu hoàn toàn.
