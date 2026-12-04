# Tổng hợp tiến độ TV2 — dbt, Data Warehouse và audit

**Dự án** · NYC Flights 2013

**Cập nhật** · 04/12/2026

**Thiết kế đối chiếu** · Báo cáo BI hoàn thiện, mục 1.5, 2.4, 3.2 và 4.2–4.6

Kết quả dưới đây dùng SQL Server cục bộ, dbt Core **1.12.6** và adapter SQL Server **1.12.2**. Các database kiểm thử được tạo từ năm CSV, với staging theo DDL TV1. Baseline trước cập nhật là 15 model và 42/43 test theo log lịch sử. Hướng dẫn thao tác nằm trong [hướng dẫn chạy TV2](HUONG_DAN_CHAY_THU_DBT_TV2.md).

## Thiết kế và thay đổi trong repo

| Hiện trạng trước cập nhật | Yêu cầu báo cáo | File đã cập nhật |
|---|---|---|
| Fact 25 cột, có bản sao cờ trạng thái và `flight_count`. | Mục 4.2 và 4.4. Một dòng mỗi chuyến xếp lịch. MD5 `BINARY(16)` của `year, month, day, carrier, flight, origin, sched_dep_time`. 15 cột, giữ nguyên HHMM và các độ trễ NULL. | `fact_flight.sql`, `flight_key.sql`, `schema.yml` |
| Airport chỉ dùng mã khớp bảng tra và một dòng Unknown. Hai view đổi tên cột theo vai. | Mục 4.3.5. 107 mã đang sử dụng, gồm BQN, PSE, SJU và STT suy ra. Hai view dùng tên cột gốc và có `is_inferred`. | `dim_airport.sql`, `dim_origin_airport.sql`, `dim_dest_airport.sql` |
| Tailnum không khớp bảng tra cùng rơi vào Unknown. | Mục 4.3.6. Thêm 721 thành viên suy ra. Unknown dành cho tailnum NULL. | `dim_plane.sql` |
| Tên cờ `has_departed`. | Mục 1.5 và 4.3.8. Bốn trạng thái với `is_departed` và `has_arrival_data`. | `dim_flight_status.sql` |
| Weather đã nối (origin, UTC) và lọc gió trên 200 mph. | Mục 2.4 và 4.3.7. Giữ join UTC, xác minh duy nhất và ghi từ chối R4 theo hợp đồng TV4. Sắp khóa thời tiết theo UTC rồi sân bay để tháng đến sau có thể nối tiếp. | `stg_weather.sql`, `dim_weather.sql`, `assert_weather_natural_key.sql`, `run_dbt_audit.py` |
| Fact materialized table. Nguồn trỏ cứng database nhóm. | Mục 3.2 và 4.3.1. Nguồn theo target, MERGE theo tháng New York và Full Refresh đồng bộ khi đổi ánh xạ dimension. | `sources.yml`, `fact_flight.sql`, `monthly_flight_batch.sql`, `guard_dimension_keys.sql`, `dbt_project.yml`, các hook trong `dim_airline.sql`, `dim_airport.sql`, `dim_plane.sql`, `dim_weather.sql` |
| Test cũ tham chiếu cờ đã bỏ và chỉ kiểm tra ít trường hợp. | Mục 4.4.4 và 4.6. Kiểm tra hợp đồng kiểu/NULL, ánh xạ khóa tự nhiên, vai sân bay, inferred, trạng thái và KPI. | `schema.yml`, `assert_flight_consistency.sql`, `assert_fact_shape.sql`, `assert_fact_dimension_mapping.sql`, `assert_inferred_dimensions.sql`, `assert_full_2013_metrics.sql`, `flight_report_metrics.sql`, `report_full_2013_metrics.sql` |
| Audit mở kết nối riêng trỏ cứng database nhóm và đọc artifact dùng chung. | Mục 3.2. Audit cùng target, artifact theo lần chạy, liên kết mã invocation, ghi cả lỗi trước khi có artifact. | `run_dbt_audit.py`, `read_dbt_audit.py` |
| Đặc trưng Q9 ở bản nháp TV4 ngoài project. | Theo phân công N3 và mục 4.6. Dựng bảng theo ngày và kiểm tra tổng chuyến, tỷ lệ cùng ngày thiếu thời tiết. | `mart_day_features.sql`, `assert_mart_day_features.sql`, `schema.yml` |
| Hướng dẫn dùng lệnh cũ. | PowerShell, cấu hình DEV, Full Refresh, batch, SSMS và wrapper theo phiên bản hiện tại. | `README.md` trong project dbt, `HUONG_DAN_CHAY_THU_DBT_TV2.md`, tài liệu này |

`dim_date.sql`, `dim_time_of_day.sql` và các model staging ngoài weather đã phù hợp. `assert_fact_row_count.sql` tiếp tục so Fact với dữ liệu staging hiện có và dùng được cho cả nạp đủ năm lẫn nạp lũy kế. `unique` kiểm tra MD5 trùng. Fact có unique index trên `flight_key`; các quan hệ khóa ngoại được nghiệm thu bằng dbt tests. Contract giữ kiểu gốc SQL Server bằng `alias_types: false` để adapter giữ hai cột `TINYINT`.

## Kết quả Full Load 2013

| Kiểm tra | Kỳ vọng | Thực tế DEV |
|---|---:|---:|
| Fact | 336.776 | 336.776 |
| Dòng trùng hoặc NULL `flight_key` | 0 | 0 |
| `dim_date` / `dim_time_of_day` / `dim_airline` | 365 / 24 / 16 | 365 / 24 / 16 |
| `dim_airport` / `dim_origin_airport` / `dim_dest_airport` | 107 / 107 / 107 | 107 / 107 / 107 |
| `dim_plane` / `dim_weather` / `dim_flight_status` | 4.044 / 26.115 / 4 | 4.044 / 26.115 / 4 |
| Airport inferred / Plane inferred | 4 / 721 | 4 / 721 |
| Thành viên Unknown trong plane / weather | 1 / 1 | 1 / 1 |
| Chuyến Unknown plane / suy ra plane | 2.512 / 50.094 | 2.512 / 50.094 |
| Chuyến đến sân bay suy ra / Unknown weather | 7.602 / 1.556 | 7.602 / 1.556 |
| Chuyến có nhóm tuổi máy bay | 278.864 | 278.864 |
| `on_time` / `late` | 247.246 / 80.100 | 247.246 / 80.100 |
| `departed_no_arrival` / `cancelled` | 1.175 / 8.255 | 1.175 / 8.255 |
| Chuyến có dữ liệu đến / đã cất cánh | 327.346 / 328.521 | 327.346 / 328.521 |
| Tỷ lệ đúng giờ / trễ / hủy | 75,53% / 24,47% / 2,45% | 75,53% / 24,47% / 2,45% |
| Tỷ lệ trễ cất cánh | 22,19% | 22,19% |
| Trung bình / trung vị / P95 trễ đến (phút) | 6,90 / −5 / 91 | 6,90 / −5 / 91 |

Bộ kiểm tra đầy đủ dùng `full_2013: true`. Mẫu số đúng giờ và trễ khi đến là 327.346 chuyến có dữ liệu đến. Mẫu số hủy là toàn bộ chuyến và mẫu số trễ cất cánh là 328.521 chuyến đã cất cánh. Test lũy kế dùng số dòng staging đang có.

## Kiểm thử và bằng chứng cục bộ

| Kịch bản | Kết quả SQL Server DEV | Bằng chứng cục bộ |
|---|---|---|
| Phase A, Fact dạng table | Dựng 15 model, 56 test đạt trong build đầu. Sau khi thêm kiểm tra nghiệm thu, 58 test dữ liệu và test KPI năm 2013 đều đạt. | `tmp/dbt-phase-a-build.txt`, `tmp/dbt-phase-a-test.txt`, `tmp/dbt-phase-a-metrics.txt` |
| Full Refresh cuối cùng | 16 model và 65 test đạt. `parse`, `ls`, `compile`, `test` và `docs generate` thành công. | `tmp/dbt-full/final-full-build.txt`, `tmp/dbt-full/test.txt`, `tmp/dbt-full/target/catalog.json` |
| Schema và quan hệ Fact | 15 cột vật lý đúng tên, kiểu, độ dài và nullability. Ba measure cho phép NULL. Các kiểm tra uniqueness và FK logic đều đạt. | `tmp/dbt-full/fact-shape.csv`, `tmp/dbt-full/actual-vs-expected.csv` |
| Chèn mới bằng MERGE | Bản DEV riêng khởi tạo với 27.004 chuyến tháng 1. MERGE thêm 24.279 chuyến tháng 2 có khóa dimension ổn định. Tổng 51.283 khóa duy nhất sau lần chạy đầu và lần chạy lại. | `tmp/dbt-merge-summary.txt`, `tmp/dbt-merge/insert.txt`, `tmp/dbt-merge/rerun.txt` |
| Audit và R4 | Build ghi START, 16 DBT_MODEL, 65 DBT_TEST, DQ_REJECT và END. R4 ghi một dòng `EWR\|2013-02-12T08:00:00Z`, gió 1.048,36 mph, lần chạy lại thêm 0. Lệnh sai trước khi có artifact ghi START và ERROR. Wrapper từ chối target khác database dự kiến trước khi chạy. | `tmp/dbt-full/audit-runs.csv`, `tmp/dbt-full/dq-reject.csv`, `tmp/dbt-full/audit-reject-target.txt`, `tmp/dbt-full/audit-pre-artifact-error.txt` |
| `mart_day_features` | 365 ngày, 336.776 chuyến và 364 ngày có thời tiết. Ngày thiếu thời tiết là 31/12/2013. | `tmp/dbt-full/day-features.csv` và test `assert_mart_day_features` |

### Kết quả theo batch

Bản `NYCFlightsBI_DBT_BATCH_DEV` được nạp lũy kế từ CSV, weather trước flights. Tháng 1 khởi tạo Fact. Từ tháng 2 đến tháng 12, thành viên mới làm dịch khóa `ROW_NUMBER()` của dim_plane hoặc dim_airport. SQL Server trả 51010 và phép kiểm tra xác nhận các ánh xạ cũ vẫn còn sau rollback. Từng tháng đó được dựng lại đồng bộ sau backup rồi chạy MERGE lại tháng tương ứng.

| Tháng | Chuyến trong tháng | Fact lũy kế | Chênh lệch sau MERGE lại |
|---|---:|---:|---:|
| 01 | 27.004 | 27.004 | 0 |
| 02 | 24.951 | 51.955 | 0 |
| 03 | 28.834 | 80.789 | 0 |
| 04 | 28.330 | 109.119 | 0 |
| 05 | 28.796 | 137.915 | 0 |
| 06 | 28.243 | 166.158 | 0 |
| 07 | 29.425 | 195.583 | 0 |
| 08 | 29.327 | 224.910 | 0 |
| 09 | 27.574 | 252.484 | 0 |
| 10 | 28.889 | 281.373 | 0 |
| 11 | 27.268 | 308.641 | 0 |
| 12 | 28.135 | 336.776 | 0 |

Sau tháng 12, bản batch đạt 65/65 data test. Kiểm tra `EXCEPT` hai chiều giữa DEV Full Load và DEV 12 tháng trả 0 dòng chênh lệch cho Fact, dimensions, hai view và mart theo ngày. Các giá trị thực trong mart được so ở 10 chữ số thập phân. `tmp/dbt-batch-summary.txt`, `tmp/dbt-batch/final-test.txt` và `tmp/dbt-full-vs-batch.txt` lưu log và kết quả đối chiếu.

Hook đầu lượt kiểm tra các biến và model được chọn trước khi rekey. Lượt Full Refresh đồng bộ đánh dấu bảng Fact cũ. Với trạng thái mô phỏng gián đoạn trên DEV, lần chạy thường dừng ở lỗi 51011 và Fact bị bỏ qua. Full Refresh đồng bộ thay Fact, xóa dấu cùng bảng cũ và mở lại đường chạy MERGE. Bằng chứng nằm trong `tmp/dbt-rekey-preflight-summary.txt`.

Bằng chứng nằm trong `tmp/dbt-full/`, `tmp/dbt-batch/`, `tmp/dbt-merge/` và `nyc_flights_dbt/target/audit/`. Đây là artifact cục bộ. Định nghĩa nghiệm thu và lệnh tạo lại có trong repo.

## Tra cứu lỗi Fact

Migration `sql/24_dbt_fact_test_failure.sql` thêm bảng `meta.dbt_fact_test_failure`. Audit wrapper lưu mỗi cặp quy tắc và khóa chuyến một lần cho từng lượt test, kèm ngày New York và liên kết tới `meta.event_log` để lấy `run_id`. Hai test lưu chi tiết là `assert_fact_dimension_mapping` và `assert_flight_consistency`. Các kết quả trước đó vẫn tra cứu được sau khi tháng đã chạy lại thành công.

Phép thử DEV tạo sai trạng thái cho một chuyến tháng 2. Wrapper ghi hai bản ghi vi phạm cho đúng chuyến và đúng ngày. Chạy MERGE lại tháng 2 sửa được trạng thái, hai test đạt, Fact vẫn có 51.283 dòng và hai bản ghi của lượt lỗi vẫn còn. Log thử nằm trong `tmp/dbt-fact-audit/`.

## Bàn giao TV3 và TV4

- Fact bỏ `tailnum`, `dest_code`, `dep_time`, `arr_time`, `sched_arr_time`, `flight_count`, `is_cancelled`, `has_arrival_data`, `is_late` và `is_on_time`. TV3 dùng `COUNTROWS(fact_flight)` và lọc `dim_flight_status.status_code`. Truy vấn SQL tương ứng dùng `COUNT(*)` và join dimension. Lấy tailnum từ `dim_plane`, mã đến từ `dim_dest_airport.faa` và dữ liệu giờ gốc từ staging nếu cần.
- Hai quan hệ Power BI nối `fact_flight.origin_airport_key` với `dim_origin_airport.airport_key` và `fact_flight.dest_airport_key` với `dim_dest_airport.airport_key`. Đổi các thuộc tính view có tiền tố sang `faa`, `airport_name` và các tên gốc của `dim_airport`. Dùng `is_inferred` để nhận diện thành viên suy ra. Đổi `has_departed` thành `is_departed`.
- Refresh semantic model sau khi thay schema hoặc rekey. TV4 có thể chuyển nguồn đặc trưng ngày sang `dw.mart_day_features` sau khi DW được triển khai.
- Triển khai lên database nhóm, cập nhật Power BI/AI của TV3/TV4 và đồng bộ từ điển cấu trúc `meta.ds_*` cần phối hợp với nhóm. Quy tắc ngưỡng đang theo báo cáo trong model dbt. Việc lấy ngưỡng từ `meta.business_rule` nằm ở đợt tích hợp metadata sau.
