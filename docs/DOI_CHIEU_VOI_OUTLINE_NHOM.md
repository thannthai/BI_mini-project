# Đối chiếu TV1 với tài liệu GitHub của nhóm

Đối chiếu ngày 09/11/2026, từ commit gốc `81080be18049c5541d49e6231846fc9fd14b4021` của repo `thannthai/BI_mini-project`.

Khi triển khai ban đầu ở MiniProject cục bộ, chưa có `docs/plan.md` và `docs/report_outline.md`, nên audit đã dùng bộ nhóm kiểm tra tạm. Khi lấy repo GitHub để bàn giao, hai tài liệu này đã có. Không sửa lại log cũ hoặc đổi ý nghĩa mã audit một cách âm thầm.

## Mã quy tắc

| Mã trong outline nhóm | Định nghĩa nhóm | Audit TV1 v2 hiện tại | Phần tích hợp còn lại |
|---|---|---|---|
| R1 | Cột khóa không NULL | Đếm dòng có NULL ở khóa tự nhiên đủ 5 bảng; đã thử NULL trên clone | Gắn rule_key của TV4; DDL staging hiện có NOT NULL ở nhiều cột khóa |
| R2 | Khóa không trùng cho 5 bảng | Đếm nhóm khóa trùng đủ 5 bảng; đã thử chèn trùng trên clone | Gắn rule_key của TV4 |
| R3 | Phạm vi tháng/ngày/HHMM, độ ẩm, hướng gió | Đã bổ sung lịch weather, ngày thực tế và miền giá trị; thử lỗi đều phát hiện | Gắn rule_key của TV4 |
| R4 | wind_speed > 200 mph | Đúng ngưỡng >200, thử 200/250 đúng kết quả; nguồn thật 1 dòng vi phạm | TV2 triển khai dbt reject, TV4 cung cấp dq_reject/rule_key |
| R5 | tailnum thiếu/không tra được, dest/weather thiếu | missing_tailnum đã về R5; kiểm tra đủ các tham chiếu trong outline | Gắn rule_key của TV4 |

Audit v2 trong `sql/12_quality_audit_v2.sql` đã thay baseline cũ bằng đúng mã/ngưỡng outline, tách tổng dòng và NULL profile thành P1/P2. Kết quả mới trong `evidence/quality_audit.json`: **30 PASS, 5 WARN, 0 FAIL trên 35 phép kiểm tra**. Full Load tự gọi cùng procedure hiện có. Kết quả cũ 22 PASS/4 WARN lưu tại `evidence/history/quality_audit_v1_20261109.json`, log lịch sử không bị sửa; không dùng mã V1 làm rule_key chính thức.

Nhánh lỗi và retry đã được kiểm chứng bằng package SSIS thật trên clone; xem `docs/KIEM_THU_LOI_VA_AUDIT_V2.md` và `evidence/latest_fault_test.json`.

## Metadata

TV1 đã triển khai các bảng package, status, data_flow, event_type, event_log, ingest_error và batch_control. Tên/cột thực tế lấy từ `evidence/sql_handoff.json` → `schema_contract`, hoặc script SQL setup.

Giá trị status thực tế: **1 RUNNING, 2 SUCCEEDED, 3 FAILED**. Outline có ví dụ số status khác; code tích hợp phải tra theo tên/mapping thực tế, không hard-code theo ví dụ trong outline.

Tên cột khóa hiện dùng `package_key`, `data_flow_key`, `event_log_key`, không dùng chung cột `key` như thiết kế sơ bộ. TV4 cần mở rộng bằng migration có kiểm tra tương thích và bảo toàn watermark/log; không chạy lại DDL có mục đích đổi các ID đang được package sử dụng. `ds_*`, `data_mapping`, `dq_rule`, `dq_reject`, `business_rule` chưa được tạo bởi TV1.

Phần này là danh sách khác biệt cần nhóm xử lý; không thay thế hoặc tự ý sửa outline đã có trên GitHub.
