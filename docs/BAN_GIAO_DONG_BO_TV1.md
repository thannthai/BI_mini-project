# Bàn giao TV1 để chạy trên máy thành viên

**[Chạy nhanh sau khi pull](BAT_DAU_BAN_GIAO_TV1.md)** · [Truy vấn kiểm tra cập nhật và SKIP](../sql/demo_etl_smart_load.sql)

## Bản dùng để bàn giao

Pull nhánh **main** của [BI_mini-project](https://github.com/thannthai/BI_mini-project). Repo có đủ năm CSV, hai package SSIS, bố cục Incremental mới, SQL setup, các phép kiểm tra metadata và script Windows Task Scheduler.

Chạy tại thư mục repo:

```powershell
git status --short
git pull --ff-only
```

Nếu Git báo thay đổi local cản trở việc pull, dùng **git status --short** để xem file bị trùng và giữ lại cấu hình kết nối của máy mình trước khi cập nhật.

## 1 Chuẩn bị môi trường

Cấu hình đã kiểm chứng là Windows, SQL Server **2025 (17.x)**, SSIS runtime 64 bit, Visual Studio có **SQL Server Integration Services Projects**, Microsoft OLE DB Driver for SQL Server provider **MSOLEDBSQL.1**, và SSMS hoặc SQLCMD. Dùng một SQL instance cục bộ trên máy nhận. Tài khoản Windows chạy các bước cần quyền tạo và nạp DB. Tài khoản đọc CSV qua **BULK INSERT** cần quyền đọc đường dẫn nguồn trong môi trường SQL Server.

Mở PowerShell tại thư mục gốc dự án. Đặt tên instance của máy bạn vào biến dưới đây. Giá trị mẫu là instance của Đạt.

```powershell
$server = '.\BI_LAB'
.\scripts\setup_db.ps1 -Server $server
```

Script tạo hoặc cập nhật **NYCFlightsBI**, cài bảng đệm Full Load, metadata, `meta.file_registry` và các procedure cho cả hai package. Chạy lại bước này khi nâng cấp DB cũ. Nếu SQLCMD chưa có trong PATH, truyền thêm **-SqlcmdPath** với đường dẫn tuyệt đối đến **SQLCMD.EXE**.

Trong SSMS, mở và chạy lần lượt **sql/19_meta_populate_structure.sql**, **sql/20_meta_populate_mapping.sql**, rồi **sql/21_check_meta_extension.sql**. Ba file mặc định dùng **NYCFlightsBI**. Kỳ vọng **53 ánh xạ CSV → staging** và **24 PASS, 0 FAIL**. Danh mục có thể liệt kê thêm bảng đệm, DW hoặc mining tùy thành phần đã cài trên máy. Nếu TV2 dựng DW sau đó, chạy lại SQL 19 để cập nhật danh mục.

## 2 Mở và cấu hình package SSIS

1. Mở **ssis/NYCFlights_ETL/NYCFlights_ETL.slnx**. Nếu Visual Studio của bạn chưa mở được SLNX, mở **NYCFlights_ETL.dtproj** trong thư mục con.
2. Trong **01_FullLoad.dtsx**, mở **CM_NYCFlightsBI**, chọn SQL instance của bạn và database **NYCFlightsBI**, dùng Windows Authentication rồi **Test Connection**. Nếu menu Connection Manager hiện dấu chọn **Work Offline**, bỏ chọn.
3. Mở **SSIS → Variables** trong từng package. Đặt `User::ProjectRoot` về thư mục gốc repo và `User::ReferenceDataRoot` về thư mục `data`. Full Load cần thêm `User::ProfileOutputDirectory` để ghi XML, ví dụ `C:\BI\logs\profiling`. Flat File dùng expression theo các biến này.
4. Trong **02_IncrementalLoad.dtsx**, đổi cả **CM_NYCFlightsBI** và **CM_NYCFlightsBI 1** về cùng server và DB. Giữ **RetainSameConnection = True** trên **CM_NYCFlightsBI** của hai package để giữ khóa và SHA-256 trong phiên SQL. Tài khoản SQL Server cần đọc được thư mục `logs\etl_cache` trong repo.

## 3 Chạy và đối chiếu với máy Đạt

### Dựng dữ liệu để dùng ngay

Chạy `.\scripts\run_tv1.ps1 -Mode Full -Server $server` từ thư mục gốc hoặc **Execute Package** cho **01_FullLoad.dtsx** trên DB mới hoặc DB demo được phép làm mới. Kiểm tra bằng **sql/02_check_staging.sql**.

| Bảng | Số dòng |
|---|---:|
| staging.airlines | 16 |
| staging.airports | 1.458 |
| staging.planes | 3.322 |
| staging.weather | 26.115 |
| staging.flights | 336.776 |
| **Tổng** | **367.687** |

### Demo Incremental hai lượt 6 tháng

Dùng DB demo vừa dựng có bảng staging rỗng và checkpoint ngày **2013-01-01**. Chạy từng lệnh một để quan sát kết quả giữa hai lượt. SQL instance cần là giá trị **$server** đã đặt ở trên.

```powershell
.\scripts\run_incremental_etl.ps1 -Server $server -Database NYCFlightsBI -ThroughMonth 6
.\scripts\run_incremental_etl.ps1 -Server $server -Database NYCFlightsBI -ThroughMonth 12
```

Runner tự dùng **data** và truyền đường dẫn vào package. Nếu DTExec nằm ở chỗ khác, truyền thêm **-DtexecPath**. Có thể truyền **-Database** là tên DB demo khác nếu đã cài schema và metadata vào DB đó.

| Sau lượt | Flights lũy kế | Weather lũy kế | LSET |
|---|---:|---:|---|
| Tháng 1–6 | 166.158 | 13.014 | 2013-07-01 |
| Tháng 7–12 | 336.776 | 26.115 | 2014-01-01 |

Trong SSMS, chạy trên DB vừa demo:

```sql
SELECT flow_name, lset, last_rows_inserted, last_status_key
FROM meta.data_flow
WHERE load_mode = 'INCREMENTAL'
ORDER BY flow_name;

SELECT COUNT(*) AS successful_months
FROM (
    SELECT DISTINCT batch_start
    FROM meta.event_log
    WHERE batch_start IS NOT NULL
      AND data_flow_key IS NULL AND event_type_key = 2 AND status_key = 2
) AS completed;
```

Sau cả hai lượt, chạy lại **sql/02_check_staging.sql** để đối chiếu năm bảng. Khi đã Full Load trước, dữ liệu có sẵn nên một lượt Incremental có thể ghi **0 dòng thêm**. Để dùng riêng **sql/07_validate_incremental_demo.sql** cho so sánh với Full Load, cần có snapshot và lịch sử demo theo mục 6 của **HUONG_DAN_SETUP_VA_CHAY.md**. Các bước reset của mục đó dành cho DB thử.

## 4 Scheduler tùy chọn

Chạy tay bằng **run_incremental_etl.ps1** khi cần. Nếu muốn Windows tự chạy hằng ngày lúc 07:00, đăng ký trên máy nhận:

```powershell
.\scripts\register_incremental_schedule.ps1 -Server $server -Database NYCFlightsBI -At '07:00'
Get-ScheduledTaskInfo -TaskName 'NYCFlightsBI ETL - NYCFlightsBI'
```

Task dùng tài khoản Windows hiện tại và chạy khi tài khoản đó đang đăng nhập. Trong **Task Scheduler → Task Scheduler Library**, tìm **NYCFlightsBI ETL - NYCFlightsBI**. Chọn **Run** để thử. **Last Run Result = 0x0** là chạy thành công. Log ở **logs/incremental/NYCFlightsBI/latest.json** và file log được ghi trong JSON. Chọn **Disable** để tắt lịch và **Enable** khi muốn bật lại.

## 5 File chia sẻ và phạm vi

Gửi link GitHub hoặc link hướng dẫn này cho team. Năm CSV đã nằm trong GitHub. Thành viên tự đăng ký scheduler theo giờ và tài khoản Windows của mình. Tự giữ các đường dẫn, mật khẩu, file **.env** và cache Visual Studio trên máy.

Nếu nhóm cần sao chép **cả lịch sử chạy, event log và checkpoint của một DB cụ thể**, yêu cầu bản **.bak** mới từ đúng database đó và restore sang một database riêng trên SQL Server tương thích. Dựng từ repo tái tạo dữ liệu, quy trình và các số kiểm chứng ở trên. Bộ backup cũ ngày 09/11 ra đời trước bản Incremental năm bảng và các cập nhật metadata mới.

Sau khi phần TV1 chạy ổn, làm tiếp dbt, Power BI và mining theo tài liệu tương ứng của nhóm. Bộ bàn giao này xác nhận lớp SSIS, staging và metadata.
