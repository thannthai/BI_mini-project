# TV1 · Cập nhật Full Load và Incremental Load

Bản ngày 12/12/2026 dành cho nhóm chạy từ nhánh `main`. GitHub có đủ 5 CSV, hai package SSIS, SQL và script. Có thể chạy trực tiếp từ PowerShell, kể cả khi thư mục dự án trên máy bạn khác máy Đạt.

## 1. Cập nhật mã và database

Đóng các tab thiết kế SSIS sau khi lưu phần đang làm. Mở PowerShell ở thư mục gốc repo. Nếu `git status` báo có thay đổi riêng ở hai file `.dtsx`, lưu bản sao cấu hình trước khi đồng bộ.

```powershell
git status --short
git switch main
git pull --ff-only origin main
```

Máy mới có thể dùng `git clone https://github.com/thannthai/BI_mini-project.git` rồi `cd BI_mini-project`. Môi trường đã thử gồm SQL Server 2025 trên Windows, SSIS runtime 64-bit với DTExec 17, MSOLEDBSQL, Windows PowerShell và sqlcmd. Dùng Windows Authentication. Nếu cần chỉnh sơ đồ, cài thêm Visual Studio với Integration Services Projects.

**Máy mới và máy đã có NYCFlightsBI** đều chạy hai dòng sau. Thay giá trị `$server` bằng tên instance dùng để kết nối SSMS trên máy bạn.

```powershell
$server = '.\BI_LAB'
.\scripts\setup_db.ps1 -Server $server
```

Bước này cài cấu trúc và procedure vào `NYCFlightsBI`, giữ dữ liệu staging và checkpoint hiện có. Chờ các lượt ETL đang chạy kết thúc rồi mới cài. Nếu máy báo thiếu sqlcmd, thêm `-SqlcmdPath` như [hướng dẫn setup](../HUONG_DAN_SETUP_VA_CHAY.md#2-tạo-database).

## 2. Chọn cách chạy theo tình trạng máy

**Database mới, cần đủ dữ liệu cho dbt và Power BI.** Chạy Full Load một lần. Lượt thành công thay toàn bộ 5 bảng staging bằng dữ liệu từ repo.

```powershell
.\scripts\run_tv1.ps1 -Mode Full -Server $server
```

**Đã có dữ liệu, muốn đồng bộ thay đổi.** Chạy Incremental. Lần đầu sau nâng cấp có thể đọc lại các tháng cũ để ghi SHA-256. Chạy lại khi nguồn và số dòng đều khớp, đã đủ tháng, log sẽ ghi `SKIP`.

```powershell
.\scripts\run_incremental_etl.ps1 -Server $server -ThroughMonth 12
```

Hai lệnh tự truyền kết nối và đường dẫn cho SSIS. Nếu cần chạy bằng Visual Studio, xem [cấu hình Connection Managers và Variables](../HUONG_DAN_SETUP_VA_CHAY.md#3-cấu-hình-ssis-trên-máy-mới). Script chuẩn bị dữ liệu cần quyền ghi vào `logs\etl_cache`. SQL Server cần đọc được CSV danh mục trong thư mục này và tài khoản thực thi cần có quyền BULK INSERT. Scheduler là tùy chọn riêng trên từng máy.

## 3. Xác nhận kết quả

Trong SSMS chọn **NYCFlightsBI**, mở [demo_etl_smart_load.sql](../sql/demo_etl_smart_load.sql) và nhấn F5. Truy vấn chỉ đọc dữ liệu.

| airlines | airports | planes | weather | flights | Tổng |
|---:|---:|---:|---:|---:|---:|
| 16 | 1.458 | 3.322 | 26.115 | 336.776 | 367.687 |

- Full Load kiểm tra 5 bảng đệm, chạy Quality Gate và xuất XML trước khi công bố cả 5 bảng trong một transaction. Full Load giữ nguyên checkpoint Incremental.
- Incremental so sánh SHA-256 cho từng danh mục và từng tháng của flights, weather. Mỗi tháng ghi hai bảng và tiến độ cùng lúc. Sau khi nạp đủ năm, LSET và CET của hai luồng đều là `2014-01-01`.
- Trong log `Jan-Dec`, mỗi chữ số ứng với một tháng. `100000000000` nghĩa là chỉ xử lý tháng 1. `000000000000` nghĩa là bỏ qua cả 12 tháng.
- Các bảng nguồn theo bộ chuẩn NYC 2013. Khi sửa giá trị của một khóa đã có, xem `rows_updated`. Việc xóa bản ghi nguồn hoặc đổi khóa cần đối chiếu riêng.

## 4. Demo và bàn giao

Dùng database thử và bản sao CSV khi demo lỗi. Xem [kịch bản đổi một dòng, chặn trùng mã và chạy 6+6](../HUONG_DAN_SETUP_VA_CHAY.md#demo-kiểm-tra-và-khôi-phục-trên-database-thử). File 05 và 06 chỉ dùng cho bài thử reset riêng. Khi cập nhật bình thường, dùng các lệnh ở mục 1 và 2.

Nếu cần thêm metadata mô tả cấu trúc, xem [hướng dẫn đồng bộ TV1](BAN_GIAO_DONG_BO_TV1.md). Sau khi staging đã đủ dữ liệu, tiếp tục [dbt, Power BI và AI](HUONG_DAN_CHAY_HE_THONG.md). Chỉ cần gửi riêng bản backup mới khi muốn sao chép chính xác lịch sử chạy và checkpoint của một database cụ thể.
