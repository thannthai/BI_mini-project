# Audit v2 và kiểm thử lỗi TV1

Kiểm chứng ngày 09/11/2026. Bằng chứng: `evidence/latest_fault_test.json` trỏ đến thư mục lần chạy thành công; `results.json`, log DTExec và `sql_error_and_recovery_proof.json` chứa kết quả thực tế.

## Thay đổi đã triển khai

`sql/12_quality_audit_v2.sql` nâng cấp cùng procedure `meta.usp_quality_audit`, giữ tham số cũ nên task Quality Audit hiện có không cần sửa. Setup mới cài file 12; không chạy lại file 11 legacy sau file 12. Trên DB có sẵn chỉ cần Execute file 12, không reset hay reload metadata.

| Mã | Nội dung thực thi |
|---|---|
| R1 | Khóa tự nhiên không NULL, đủ 5 bảng |
| R2 | Khóa tự nhiên không trùng, đủ 5 bảng; chỉ tiêu là số nhóm khóa trùng |
| R3 | Lịch flights/weather, HHMM, khớp giờ/phút lịch bay, độ ẩm và hướng gió |
| R4 | wind_speed >200 mph đúng outline; 200 được phép, 250 bị ghi nhận |
| R5 | Thiếu tailnum, không tra được planes, destination, weather; kiểm tra carrier/origin bổ sung |
| P1 | Tổng dòng snapshot nguồn |
| P2 | NULL/NA khớp snapshot; không dùng nhóm này thay mã rule R1–R5 |

Audit v2 có 35 phép kiểm tra: 30 PASS, 5 WARN, 0 FAIL trên snapshot thật. Cảnh báo gồm 1 dòng gió >200 mph và các nhóm tham chiếu thiếu: weather 1.556 chuyến, tailnum NULL 2.512, tailnum không tra được 50.094, destination không tra được 7.602. Các nhóm thiếu có thể chồng lấp, không cộng để tính số chuyến lỗi duy nhất.

Mỗi lượt audit ghi 7 VALIDATION event: R1–R5 và P1–P2. JSON mới có `audit_version=2.0`, rule_type, dw_action và checks. R1/R2/R4 có hành động R theo outline nhưng **staging chỉ ghi nhận**, phần từ chối DW do TV2/dbt thực hiện. Status SUCCEEDED biểu thị audit thực thi được, không có nghĩa mọi check đều PASS. V1 được giữ trong log cũ và `evidence/history/quality_audit_v1_20261109.json`; không đổi mã trong log lịch sử.

## Cách kiểm thử không tác động DB bàn giao

`scripts/test_tv1_faults.py` tạo backup COPY_ONLY, restore thành database mới có tiền tố `NYCFlightsBI_TV1_TEST_`, rồi trỏ cả hai SQL Connection Managers sang clone bằng `/CONNECTION` lúc chạy DTExec. Cả năm đường dẫn CSV cũng được override. Không sửa tay `.dtsx`; SHA-256 của package và CSV gốc được đối chiếu trước/sau.

CSV lỗi được tạo trong `tmp/fault_tests/<UTC>/`, không đặt trong `data/`. Clone được giữ để kiểm tra; script không drop DB hoặc ghi đè clone đã có. Cần quyền BACKUP/RESTORE và SQL service có quyền ghi thư mục thử. Dung lượng thử bao gồm backup nén và bản sao database.

Chạy tại gốc repo:

```powershell
python scripts/test_tv1_faults.py
```

Nếu máy khác, truyền `--server`, `--sqlcmd`, `--dtexec`. Script Windows Authentication, database nguồn cố định `NYCFlightsBI`. Không đổi guard để chạy bài reset trên DB nguồn. SQL Server runtime/engine cần tương thích với package và backup.

## Kết quả chạy thật

| Kiểm tra | Kết quả |
|---|---|
| R1: tạo NULL khóa trên clone | Audit phát hiện |
| R2: chèn khóa trùng ở cả 5 bảng trong transaction | Phát hiện đủ 5 nhóm; rollback dữ liệu thử |
| R3: tạo lịch, HHMM, độ ẩm/hướng gió sai | Phát hiện cả 6 phép kiểm tra; rollback |
| R4: đặt gió đúng 200 rồi 250 mph | 200 không vi phạm; 250 vi phạm |
| R5: thêm tham chiếu không khớp | Mỗi chỉ tiêu bị tác động tăng đúng 1 |
| DTExec validation với runtime connection override | Exit code 0 |
| Một ô temp = BAD_TEMP_TV1 | Một dòng mới vào ingest_error; buffer tháng thiếu một dòng, Commit từ chối; exit code 1 |
| Ô temp dài 256 ký tự gây lỗi đọc/chuyển dữ liệu tại nguồn | Data Flow thất bại trước Commit; OnError ghi đúng một ERROR, exit code 1 |
| Sửa về CSV sạch và retry từ tháng 1 | Nạp mới đủ 12 tháng: weather 26.115, flights 336.776; exit code 0 |
| Chạy lại sau hoàn tất | No-op thành công, không trùng; 4 EXCEPT với snapshot đều bằng 0 |

Trong hai bài lỗi, LSET của cả hai flow giữ `2013-01-01`, bảng đích clone vẫn rỗng. CET là khoảng trích xuất đang thử nên có thể ở `2013-02-01`; đó không phải LSET tiến thành công. Sau retry, LSET/CET cùng `2014-01-01` và SUCCEEDED.

Log failed/warning trong hai bài tiêm lỗi là kết quả mong đợi; không tăng MaximumErrorCount để che lỗi. Numeric redirect và lỗi nguồn là hai đường lỗi khác nhau: lỗi số vào ingest_error, lỗi đọc nguồn được ghi event ERROR bởi OnError.

12 kiểm tra trong runner đều PASS, bao gồm kiểm tra clone/baseline và các kịch bản trên. `production_before.json`/`production_after.json` xác nhận số dòng/checksum dữ liệu và checkpoint Incremental DB chính không đổi trong suite. Hash CSV/package gốc không đổi. Sau suite, Full Load + audit v2 và Incremental no-op trên DB bàn giao cũng được chạy lại thành công, không warning ở hai lượt này.

Lượt retry nạp thực 12 tháng trên clone có cảnh báo 0x80047076: output year_num/month_num/day_num của Incremental flights chưa được dùng (3 cảnh báo mỗi tháng). Đây là cảnh báo mapping/chuyển kiểu ngầm đã có trong package, không phải dữ liệu bị mất hoặc test thất bại; 4 EXCEPT và kiểm tra trùng đều 0. Chưa sửa XML `.dtsx` trong suite; cách dọn mapping qua GUI có trong hướng dẫn setup. Không diễn giải lượt no-op không warning thành mọi lần nạp Incremental đều không warning.

## Giới hạn còn lại

Chưa thay cho kiểm thử mọi loại lỗi ở mọi Data Flow hoặc mô phỏng mất mạng giữa transaction. Các bảng metadata mở rộng và mapping rule_key vẫn cần TV4; dbt reject/DW vẫn do TV2. Cần TV2 chạy lại bộ setup trên máy khác và review trước nghiệm thu nhóm.

Tham khảo cách override connection khi chạy: [Microsoft Learn — DTExec /CONNECTION](https://learn.microsoft.com/en-us/sql/integration-services/packages/dtexec-utility?view=sql-server-ver17).
