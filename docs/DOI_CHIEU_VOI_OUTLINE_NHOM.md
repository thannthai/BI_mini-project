# Đối chiếu TV1 với tài liệu GitHub của nhóm

Đối chiếu ngày 09/11/2026, từ commit gốc `81080be18049c5541d49e6231846fc9fd14b4021` của repo `thannthai/BI_mini-project`.

Khi triển khai ban đầu ở MiniProject cục bộ, chưa có `docs/plan.md` và `docs/report_outline.md`, nên audit đã dùng bộ nhóm kiểm tra tạm. Khi lấy repo GitHub để bàn giao, hai tài liệu này đã có. Không sửa lại log cũ hoặc đổi ý nghĩa mã audit một cách âm thầm.

## Mã quy tắc

| Mã trong outline nhóm | Định nghĩa nhóm | Audit TV1 hiện tại | Khoảng trống cần xử lý khi tích hợp |
|---|---|---|---|
| R1 | Cột khóa không NULL | Nhiều cột khóa đã có NOT NULL trong DDL; nhóm R1 cũ của audit đo tổng dòng và hai khóa trùng | Chưa có phép đếm NULL khóa riêng trong audit; staging đang dùng NOT NULL nên lỗi NULL khóa có thể thất bại ở Destination |
| R2 | Khóa không trùng cho 5 bảng | Nhóm R1 cũ kiểm tra trùng weather/flights | Bổ sung trùng airlines/airports/planes; chuẩn hóa mã khi tích hợp |
| R3 | Phạm vi tháng/ngày/HHMM, độ ẩm, hướng gió | Nhóm R2 cũ đo lịch/HHMM; nhóm R4 cũ đo độ ẩm/hướng gió | Bổ sung calendar weather đầy đủ và chuẩn hóa mã; nhóm R3 cũ hiện là thống kê NULL/NA |
| R4 | wind_speed > 200 mph | Nhóm R4 cũ chỉ đếm >1000 mph, thu được 1 dòng trên snapshot này | Đổi ngưỡng theo outline trong phiên bản audit tiếp theo và kiểm chứng lại; chưa có dbt reject/meta.dq_reject |
| R5 | tailnum thiếu/không tra được, dest/weather thiếu | Audit R5 đo các tham chiếu không khớp; missing_tailnum 2.512 đang ở nhóm R3 cũ | Tập hợp missing_tailnum về đúng nhóm R5 khi tích hợp |

Kết quả “22 PASS, 4 WARN” trong `evidence/quality_audit.json` thuộc **baseline TV1 cũ gồm 26 phép kiểm tra**, không phải bằng chứng đã thực hiện đầy đủ năm quy tắc chính thức trong outline. Task Quality Audit hiện gọi procedure baseline này tự động trong Full Load. Các số đếm nguồn vẫn có giá trị để kiểm tra, nhưng không dùng mã R cũ làm rule_key chính thức.

## Metadata

TV1 đã triển khai các bảng package, status, data_flow, event_type, event_log, ingest_error và batch_control. Tên/cột thực tế lấy từ `evidence/sql_handoff.json` → `schema_contract`, hoặc script SQL setup.

Giá trị status thực tế: **1 RUNNING, 2 SUCCEEDED, 3 FAILED**. Outline có ví dụ số status khác; code tích hợp phải tra theo tên/mapping thực tế, không hard-code theo ví dụ trong outline.

Tên cột khóa hiện dùng `package_key`, `data_flow_key`, `event_log_key`, không dùng chung cột `key` như thiết kế sơ bộ. TV4 cần mở rộng bằng migration có kiểm tra tương thích và bảo toàn watermark/log; không chạy lại DDL có mục đích đổi các ID đang được package sử dụng. `ds_*`, `data_mapping`, `dq_rule`, `dq_reject`, `business_rule` chưa được tạo bởi TV1.

Phần này là danh sách khác biệt cần nhóm xử lý; không thay thế hoặc tự ý sửa outline đã có trên GitHub.
