# Tình hình bàn giao TV1 — 09/11/2026

## Đã chạy và kiểm chứng

- Full Load và Incremental chạy lại bằng DTExec đều trả `DTSER_SUCCESS (0)`; xem `evidence/runs/latest_run.json` và file log được ghi trong đó.
- Staging: airlines 16; airports 1.458; planes 3.322; weather 26.115; flights 336.776.
- Đủ 12 tháng khớp batch controls, ledger có nạp mới theo từng tháng. Cả hai LSET/CET ở `2014-01-01`, trạng thái SUCCEEDED.
- Weather và flights không có nhóm khóa tự nhiên trùng. Bốn phép EXCEPT so hai chiều với snapshot Full Load đều bằng 0.
- Lượt Incremental cuối là no-op vì đã nạp xong năm 2013; không diễn giải thành vừa chạy lại nạp mới 12 tháng.
- Audit baseline R1–R5 chạy thật: 22 PASS, 4 WARN, 0 FAIL; ghi 5 VALIDATION event vào metadata.
- CSV gốc giữ nguyên. Script đọc package XML chỉ phục vụ audit; không sửa tay `.dtsx`.

## Cảnh báo dữ liệu đã đo

| Nội dung | Số dòng | Cách bàn giao |
|---|---:|---|
| Gió >1000 mph | 1 | Giữ ở staging, TV2 xử lý ở lớp biến đổi |
| Flights không có weather tương ứng | 1.556 | Giữ chuyến; báo độ phủ khi phân tích |
| tailnum có giá trị nhưng thiếu planes | 50.094 | Giữ mã gốc; TV2 dùng Unknown theo thiết kế |
| Thiếu lookup destination | 7.602 | Giữ chuyến và mã sân bay gốc |

## Cập nhật sửa cấu hình và phần còn mở

Đã sửa mapping year_num/month_num/day_num trong Full Load, RedirectRow trong weather Incremental và disposition của Weather Error Details. Full Load đã có task Quality Audit. Lượt chạy mới nhất của cả hai package không có warning.

1. Chưa kiểm thử tiêm lỗi riêng handler OnError Incremental và nhánh lỗi weather; không dùng lịch sử lỗi Commit Batch thay cho bài kiểm thử này.
2. Outline lấy từ GitHub vừa nhận có mã R1–R5/ngưỡng R4 và thiết kế metadata khác baseline TV1 hiện tại. Xem `docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md` để tích hợp; 22 PASS/4 WARN không đồng nghĩa đã hoàn tất bộ quy tắc chính thức.
3. Cần ảnh flow đầy đủ, review TV2 và chạy từ setup trên máy thành viên trước nghiệm thu cuối.

Hai package chạy thành công với nguồn hiện tại, nhưng chưa đủ cơ sở ghi “TV1 hoàn tất 100%”. Những việc còn mở được liệt kê cụ thể để không đánh đồng thành công đường chạy dữ liệu sạch với kiểm thử đầy đủ lỗi và triển khai máy mới.

## Tài liệu và công cụ bàn giao đã tạo

- `HUONG_DAN_SETUP_VA_CHAY.md`: setup DB nền tảng, cấu hình SSIS, chạy, demo và chia sẻ nhóm.
- `scripts/setup_db.ps1`: tạo DB/schema/procedures, không tự reset demo.
- `scripts/run_tv1.ps1`: chạy Full/Incremental/All, lưu log và exit code.
- `scripts/audit_tv1.py`: kiểm kê nguồn/hash và cấu hình package, không sửa dữ liệu.
- `scripts/collect_evidence.py`: chuẩn hóa JSON và kiểm tra kết quả đối chiếu đã xuất.
- `docs/report/chuong_5_tv1.md`: nháp chương 5 có số liệu thực tế và giới hạn.
- `docs/report/phan_bo_sung_tv1.md`: nội dung TV1 cho chương 11–13.
- `evidence/sql_handoff.json`, `quality_audit.json`, `incremental_validation.txt`, `config_audit.json`: bằng chứng và schema contract.

## Ngoài phạm vi đã hoàn thành

TV2 tiếp tục dbt/DW/tests/KPI SQL; TV3 EDA/semantic model/DAX/dashboard; TV4 schema metadata mở rộng và AI. TV1 hỗ trợ chốt hợp đồng, tổng hợp chương chung khi nhận kết quả các bạn. Chưa có bằng chứng toàn project chạy từ CSV đến dashboard/AI, chưa có review nhóm hoặc video đầu cuối. Repo nhóm đã có tại https://github.com/thannthai/BI_mini-project ; bộ bàn giao được chuẩn bị để commit/push vào repo này theo yêu cầu.

Repo hiện đã chứa đủ 5 CSV; BAK/PBIX và file build/IDE gửi qua kho file nhóm nếu cần; từng thành viên setup DB của mình theo hướng dẫn. `.gitignore` đã loại dữ liệu nguồn, secrets và file build/IDE thông dụng.
