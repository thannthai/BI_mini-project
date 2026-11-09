# Tình hình bàn giao TV1 — 09/11/2026

## Đã chạy và kiểm chứng

- Full Load và Incremental chạy lại bằng DTExec đều trả `DTSER_SUCCESS (0)`; xem `evidence/runs/latest_run.json` và file log được ghi trong đó.
- Staging: airlines 16; airports 1.458; planes 3.322; weather 26.115; flights 336.776.
- Đủ 12 tháng khớp batch controls, ledger có nạp mới theo từng tháng. Cả hai LSET/CET ở `2014-01-01`, trạng thái SUCCEEDED.
- Weather và flights không có nhóm khóa tự nhiên trùng. Bốn phép EXCEPT so hai chiều với snapshot Full Load đều bằng 0.
- Lượt Incremental cuối là no-op vì đã nạp xong năm 2013; không diễn giải thành vừa chạy lại nạp mới 12 tháng.
- Audit v2 đúng mã/ngưỡng R1–R5 chạy thật: 30 PASS, 5 WARN, 0 FAIL trên 35 phép kiểm tra; ghi 7 VALIDATION event (gồm P1/P2). V1 được giữ trong history và log cũ.
- CSV gốc giữ nguyên. Script đọc package XML chỉ phục vụ audit; không sửa tay `.dtsx`.

## Cảnh báo dữ liệu đã đo

| Nội dung | Số dòng | Cách bàn giao |
|---|---:|---|
| Gió >200 mph theo outline | 1 | Giữ ở staging, TV2 xử lý ở lớp biến đổi |
| Tailnum NULL | 2.512 | Giữ chuyến bay, ghi đúng nhóm R5 |
| Flights không có weather tương ứng | 1.556 | Giữ chuyến; báo độ phủ khi phân tích |
| tailnum có giá trị nhưng thiếu planes | 50.094 | Giữ mã gốc; TV2 dùng Unknown theo thiết kế |
| Thiếu lookup destination | 7.602 | Giữ chuyến và mã sân bay gốc |

## Cập nhật sửa cấu hình và phần còn mở

Đã sửa mapping year_num/month_num/day_num trong Full Load, RedirectRow trong weather Incremental và disposition của Weather Error Details. Full Load đã có task Quality Audit. Lượt chạy mới nhất của cả hai package không có warning.

Audit v2 đã chuẩn hóa R1–R5, tách P1/P2. Bộ 12 kiểm tra trên DB clone đều PASS, bao gồm lỗi số được redirect, lỗi nguồn được OnError ghi một lần, LSET không tiến khi thất bại và retry CSV sạch nạp đủ 12 tháng rồi chạy lại không trùng. Dữ liệu/checkpoint DB chính và hash CSV/package không đổi trong suite. Xem `docs/KIEM_THU_LOI_VA_AUDIT_V2.md`, `evidence/latest_fault_test.json`.

1. TV4 cần mapping rule_key và migration metadata mở rộng; khác biệt schema/status được ghi trong bảng đối chiếu.
2. TV2 thực hiện dbt reject/DW, review TV1 và chạy từ setup trên máy khác.
3. Cần bổ sung ảnh flow đầy đủ và ghép báo cáo/demo toàn hệ thống. Kiểm thử hiện tại không bao phủ mọi loại mất mạng hoặc lỗi ở mọi component.
4. Lượt Incremental nạp thực trên clone còn warning 0x80047076 cho year_num/month_num/day_num chưa dùng; no-op không lộ warning này. Kết quả vẫn khớp snapshot; có thể dọn ba mapping qua GUI theo hướng dẫn setup, không sửa tay XML.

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

Repo hiện đã chứa đủ 5 CSV; BAK/PBIX gửi qua kho file nhóm nếu cần; file build/IDE không cần gửi. Từng thành viên setup DB theo hướng dẫn. `.gitignore` loại backup, secrets, dữ liệu thử và cache/build, không loại 5 CSV đã được theo dõi trong repo.
