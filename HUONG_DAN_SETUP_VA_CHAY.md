# Hướng dẫn setup database và chạy phần TV1

Phạm vi: dựng database `NYCFlightsBI`, staging, metadata và chạy hai package SSIS. Đây là toàn bộ phần nền tảng TV1; chưa bao gồm model dbt/DW, Power BI và AI của TV2–TV4. Schema `dw` được chuẩn bị nhưng chưa có nghĩa là kho dữ liệu đã hoàn thành.

## 1. Chuẩn bị trên máy thành viên

- SQL Server Database Engine và Integration Services runtime tương thích với TargetServerVersion của project. Máy phát triển hiện dùng SQL Server 2025, phiên bản `17.0.1000.7`, 64 bit.
- Visual Studio có extension SQL Server Integration Services Projects. Máy hiện tại dùng Visual Studio Community 18. Nếu máy bạn dùng bản khác, kiểm tra khả năng mở project và TargetServerVersion trước khi chạy.
- Microsoft OLE DB Driver for SQL Server; provider trong package hiện là `MSOLEDBSQL.1`.
- SSMS hoặc SQLCMD để chạy SQL; Windows Authentication có quyền tạo database khi setup và quyền đọc/ghi database khi nạp.
- Giải nén/clone nguyên thư mục MiniProject. Mở solution `ssis/NYCFlights_ETL/NYCFlights_ETL.slnx`; nếu VS không nhận `.slnx`, mở trực tiếp `.dtproj` trong thư mục con `NYCFlights_ETL`.
- Đặt đúng 5 file trong `data`: `nyc_airlines.csv`, `nyc_airports.csv`, `nyc_planes.csv`, `nyc_weather.csv`, `nyc_flights.csv`. Không sửa dữ liệu gốc.

Không cần kết nối đến máy TV1 khi mỗi người dựng một database cục bộ. Server mẫu `.\BI_LAB` phải thay bằng instance có thật trên máy bạn.

## 2. Tạo database

Mở PowerShell tại thư mục MiniProject, chạy:

```powershell
.\scripts\setup_db.ps1 -Server '.\BI_LAB' -SqlcmdPath 'C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\180\Tools\Binn\SQLCMD.EXE'
```

Nếu SQLCMD đã có trong PATH, bỏ `-SqlcmdPath`. Script chạy lần lượt:

| Thứ tự | File SQL | Chức năng |
|---|---|---|
| 1 | `sql/01_create_staging_meta.sql` | Database, schema, 5 bảng staging và metadata nền |
| 2 | `sql/03_create_incremental_buffers.sql` | Hai bảng đệm batch |
| 3 | `sql/04_incremental_procedures.sql` | Control counts theo tháng, Begin/Commit Incremental |
| 4 | `sql/09_incremental_error_handler.sql` | Procedure ghi lỗi Incremental |
| 5 | `sql/17_meta_extension_ddl.sql` | Bảng metadata của TV4 và cột audit mới trong `meta.event_log` |
| 6 | `sql/18_meta_seed.sql` | Nạp quy tắc R1–R5 và các tham số metadata |
| 7 | `sql/12_quality_audit_v2.sql` | Audit R1–R5, P1/P2 và Quality Gate của Full Load |
| 8 | `sql/22_sync_reference_data.sql` | Đồng bộ Incremental cho airlines, airports và planes |

Có thể mở từng file trong SSMS và Execute theo thứ tự trong bảng. Setup tạo cấu trúc, nạp metadata và cài procedure. Chạy `sql/21_check_meta_extension.sql` để kiểm tra metadata sau setup. File 05–06 dành cho demo reset dữ liệu.

## 3. Cấu hình SSIS trên máy mới

Trong từng package `01_FullLoad.dtsx` và `02_IncrementalLoad.dtsx`:

1. Mở Connection Managers phía dưới. Đổi `CM_NYCFlightsBI` về SQL instance máy bạn và database `NYCFlightsBI`, chọn Windows Authentication, Test Connection.
2. Nếu có `CM_NYCFlightsBI1`, đổi cả connection này về cùng server/database. Không chỉ đổi một connection rồi bỏ sót connection còn lại.
3. Mở từng Flat File Connection Manager, Browse đến file CSV tương ứng trong `data` trên máy bạn. Package đang lưu đường dẫn tuyệt đối của máy TV1, chưa có project parameters để tự đổi đường dẫn.
4. Kiểm tra header, dấu phân cách, text qualifier và các cột đã cấu hình; tránh tự tạo lại metadata nguồn vì có thể làm mất lineage/mappings.
5. Save All. Không sửa tay XML `.dtsx`. Khi copy sang tài khoản Windows khác, mở và lưu lại bằng VS nếu gặp cảnh báo protection/user key; project không cần lưu mật khẩu SQL.

Cấu hình đã sửa và chạy kiểm chứng không còn warning ngày 09/11/2026 (giữ các mục dưới làm hướng dẫn đối chiếu):

- Full Load → Load flights → OLE DB Destination → Mappings: đổi input `year`, `month`, `day` thành `year_num`, `month_num`, `day_num` cho ba cột đích tương ứng. Bản bàn giao đã map ba cột chuyển kiểu, không còn cảnh báo unused.
- Incremental → Load weather → Data Conversion → Configure Error Output: đặt Error và Truncation của toàn bộ 14 cột output thành **Redirect row**. Bản bàn giao đã dùng Redirect row; Weather Error Details dùng Fail component cho lỗi nội bộ, output bình thường nối đến Save weather errors. Nhánh lỗi đã được thử bằng CSV lỗi riêng trên clone và retry thành công.

Lưu ý phát hiện khi chạy lại đủ 12 tháng trên clone: Incremental flights còn cảnh báo unused output year_num/month_num/day_num (0x80047076); lượt no-op không lộ cảnh báo này. Dữ liệu đối chiếu vẫn khớp. Khi dọn cảnh báo qua GUI, vào Load flights → OLE DB Destination → Mappings và chọn year_num→year, month_num→month, day_num→day; Save All rồi chạy lại trên clone. Chưa tự sửa XML package để xử lý cảnh báo này.

## 4. Chạy bình thường

### Nạp đầy đủ 5 bảng

Trong VS, chọn `01_FullLoad.dtsx` → Execute Package. Hoặc tại MiniProject:

```powershell
.\scripts\run_tv1.ps1 -Mode Full
```

Full Load thay thế dữ liệu cả 5 bảng staging; không reset watermark Incremental. Chỉ chạy khi có thể thay thế dữ liệu staging của nhóm. Không chạy đồng thời với dbt đang đọc/nạp hoặc một package khác.

Với database đã setup trước đây, chạy lại `sql/12_quality_audit_v2.sql` để cài `meta.usp_full_load_quality_gate`. Nếu đích là database thử, đổi dòng `USE` sang database đó trước khi chạy file SQL. `Quality Audit` và `Quality Gate` dùng chung `run_id`. Gate chỉ cho chạy `Log Success` khi R1 (khóa rỗng), R2 (khóa trùng) và P1 (số dòng) đạt. Nhánh `Reject Full Load` lưu lý do qua `OnError`. Gate chạy sau khi các bảng staging đã được nạp, nên dùng database thử và bản sao CSV cho ca demo bị chặn.

Trên nhánh đạt, `Prepare Profile Folder` là File System Task tạo thư mục theo `run_id`. `Profile Staging Data` là Data Profiling Task đo số NULL trong `planes` và `weather`, đồng thời kiểm chứng khóa `airlines.carrier`. Mở `logs/profiling/<run_id>/staging_profile.xml` bằng Data Profile Viewer. `Summarize Profile XML` kiểm tra đủ năm kết quả, rồi dùng XSLT tạo `profiling_summary.xml` trước `Log Success`. Trên máy khác, đặt `User::ProfileOutputDirectory` thành đường dẫn cục bộ có quyền ghi. `CM_ProfileSql` dùng Windows Authentication và lấy server, database từ kết nối Full Load khi chạy. Nhánh `Reject Full Load` dừng trước bước profiling.

### Tiếp tục Incremental

```powershell
.\scripts\run_tv1.ps1 -Mode Incremental
```

Package đọc LSET để xác định tháng tiếp theo, nạp weather trước flights, đối chiếu batch rồi commit cả hai và watermark trong transaction. Sau tháng 12, LSET/CET là `2014-01-01`, Read Next Month trả 13 và vòng lặp không nạp thêm. Đây là chạy thành công không có việc mới, không phải lỗi.

```powershell
.\scripts\run_tv1.ps1 -Mode All
```

`All` chạy Full rồi Incremental. Khi watermark đã hoàn tất năm 2013, phần Incremental là no-op. Nếu chạy Full trước trên DB mới rồi Incremental, các bản ghi đã có nên `rows_inserted` có thể bằng 0; muốn chứng minh 12 tháng nạp mới phải dùng quy trình demo ở mục 6.

Nếu DTExec không ở đường dẫn mặc định, truyền `-DtexecPath` trỏ đến runtime cùng phiên bản phù hợp. Log từng lần chạy nằm trong `evidence/runs`; `latest_run.json` ghi exit code. Mã 0 là package thành công, không đồng nghĩa không còn warning.

### Đặt lịch Incremental cho cả năm bảng

Mở PowerShell tại thư mục dự án. Trên database đã setup trước đây, mở file `sql/22_sync_reference_data.sql` trong SSMS, chọn đúng database đích rồi chạy toàn bộ file. SQL Server và tài khoản chạy task cần đọc được thư mục CSV, tài khoản chạy cần quyền thực thi procedure, đọc bằng BULK INSERT và ghi staging.

```powershell
.\scripts\register_incremental_schedule.ps1 -At '07:00'
Get-ScheduledTaskInfo -TaskName 'NYCFlightsBI ETL - NYCFlightsBI'
```

Task dùng tài khoản Windows đang đăng nhập, theo giờ của máy. Để chạy ngay, mở **Task Scheduler → Task Scheduler Library → NYCFlightsBI ETL - NYCFlightsBI → Run**. Trong **Triggers** xem giờ chạy. Trong **Last Run Result**, `0x0` là thành công. Log mới nhất nằm trong `logs/incremental/NYCFlightsBI/latest.json` và trỏ tới file log chi tiết. Có thể **Disable** task từ Task Scheduler để tạm dừng lịch.

Task gọi `scripts/run_incremental_etl.ps1` để chạy `02_IncrementalLoad.dtsx` qua DTExec. Trong Control Flow, **Read Next Month** đọc checkpoint và **Load Remaining Months** chứa trực tiếp cả năm task nạp. Ở vòng đầu, **Load airlines**, **Load airports** và **Load planes** lần lượt gọi `meta.usp_sync_reference_data` theo khóa `carrier`, `faa` và `tailnum`. Từng task ghi số dòng đọc, thêm và `rows_updated` trong JSON `message` của `meta.event_log`. **Load weather** và **Load flights** chạy từng tháng đến giới hạn `ThroughMonth`. Nếu checkpoint đã qua giới hạn, package vẫn vào vòng đầu để đồng bộ ba danh mục, rồi kết thúc lượt chạy.

Để chạy ngay, bấm **Execute Package** trong Visual Studio hoặc dùng `.\scripts\run_incremental_etl.ps1`. Trong Visual Studio, đặt biến `User::ReferenceDataRoot` trỏ tới thư mục chứa ba CSV danh mục trên máy. Phần weather và flights dùng các Flat File Connection Managers như trước. Runner dùng `-DataRoot` cho cả năm CSV và tự truyền biến này.

### Demo nạp hai lượt 6 tháng

Dùng một database demo bắt đầu từ checkpoint `2013-01-01`. Trong Visual Studio, mở package Incremental, chọn **SSIS → Variables** và đặt `User::ThroughMonth` bằng **6** cho lượt đầu. Checkpoint của flights và weather dừng ở **2013-07-01**. Đổi `ThroughMonth` thành **12** cho lượt thứ hai. Package đọc lại checkpoint, chạy từ tháng 7 và dừng ở **2014-01-01**. Mỗi lượt đồng bộ ba bảng danh mục một lần và mỗi tháng vẫn được kiểm tra rồi commit riêng.

```powershell
.\scripts\run_incremental_etl.ps1 -Database NYCFlightsBI_SplitDemo -ThroughMonth 6
.\scripts\run_incremental_etl.ps1 -Database NYCFlightsBI_SplitDemo -ThroughMonth 12
```

Trên máy Đạt, `NYCFlightsBI_SplitDemo` đã được dựng để demo. Chạy từng lệnh rồi xem checkpoint và số dòng trong SSMS. Nếu demo trực tiếp từ Visual Studio trên DB này, đổi **cả hai** Connection Managers SQL sang `NYCFlightsBI_SplitDemo` trước khi chạy. Kiểm chứng trên nguồn 2013 cho **166.158 chuyến và 13.014 dòng thời tiết sau tháng 6**, sau tháng 12 là **336.776 chuyến và 26.115 dòng thời tiết**. Scheduler dùng mặc định `ThroughMonth = 12`.

```sql
USE NYCFlightsBI_SplitDemo;
SELECT flow_name, lset, last_rows_inserted
FROM meta.data_flow
WHERE load_mode = 'INCREMENTAL'
ORDER BY flow_name;

SELECT 'airlines' AS table_name, COUNT_BIG(*) AS total FROM staging.airlines
UNION ALL SELECT 'airports', COUNT_BIG(*) FROM staging.airports
UNION ALL SELECT 'planes', COUNT_BIG(*) FROM staging.planes
UNION ALL SELECT 'weather', COUNT_BIG(*) FROM staging.weather
UNION ALL SELECT 'flights', COUNT_BIG(*) FROM staging.flights;
```

## 5. Kiểm tra và audit sau nạp

**Demo R4 trên máy Đạt.** Trong SSMS, kết nối tới `.\BI_LAB`, mở `sql/demo_r4_threshold.sql` trong cửa sổ query mới và nhấn **F5** cho toàn bộ file. Database thử `NYCFlightsBI_MetaTest2` cần có staging đủ năm 2013, metadata và procedure của file 12 đã cập nhật. R4 đọc ngưỡng từ phiên bản đang hoạt động trong `meta.dq_rule`. Kết quả đầu tiên lấy từ log của hai lượt audit: ở 200 mph có 1 dòng vượt ngưỡng, ở 40 mph có 5 dòng. Kết quả thứ hai xác nhận ngưỡng đã về 200 và số event demo còn lại bằng 0 sau rollback. Ngưỡng 40 mph chỉ phục vụ thử nghiệm.

Chạy `sql/02_check_staging.sql`. Số dòng kỳ vọng:

| Bảng | Số dòng |
|---|---:|
| staging.airlines | 16 |
| staging.airports | 1.458 |
| staging.planes | 3.322 |
| staging.weather | 26.115 |
| staging.flights | 336.776 |

Sau mỗi lần nạp, chạy trong SSMS:

```sql
USE NYCFlightsBI;
EXEC meta.usp_quality_audit
    @PackageName = '01_FullLoad.dtsx',
    @EmitJson = 1;
```

Procedure ghi 7 event `VALIDATION` có `event_category = 'DQ'`. R1–R5 lấy `rule_key` từ `meta.dq_rule` theo mã luật. P1/P2 có `rule_key = NULL`. Nếu có nhiều phiên bản cùng mở (`valid_to IS NULL`), procedure chọn phiên bản có `valid_from` mới nhất. Có thể truyền `@RunIdText` để liên kết với lượt nạp cụ thể. Bỏ trống tham số sẽ tạo run ID audit riêng. Full Load gọi procedure trước Log Success. Với DB cũ, chạy 17 → 18 → 12 để nâng cấp, rồi dùng 21 để kiểm tra metadata.

Audit v2 đã đúng mã outline: R1 khóa NULL; R2 khóa trùng đủ 5 bảng; R3 lịch flights/weather, HHMM, độ ẩm và hướng gió; R4 gió >200 mph; R5 tham chiếu thiếu, gồm tailnum NULL. Tổng dòng và NULL profile tách riêng P1/P2. Snapshot thật có 30 PASS, 5 WARN, 0 FAIL trên 35 phép kiểm tra. WARN ở staging chỉ ghi nhận, không xóa chuyến bay; Status SUCCEEDED của event nghĩa phép kiểm tra đã chạy, phải đọc checks/result. Xem `docs/KIEM_THU_LOI_VA_AUDIT_V2.md` để chạy lại bài thử lỗi trên clone và đối chiếu bằng chứng.

## 6. Demo Incremental đủ 12 tháng — chỉ trên DB demo riêng

1. Full Load thành công, kiểm tra số dòng.
2. Chạy `sql/05_snapshot_before_incremental_demo.sql` để lưu snapshot đủ dữ liệu.
3. Đọc và chạy `sql/06_reset_incremental_demo_once.sql` đúng một lần. Script có guard, xóa weather/flights đích và buffer để demo nạp lại; giữ 3 bảng tra cứu và log.
4. Chạy package Incremental từ tháng 1 đến 12.
5. Chạy `sql/07_validate_incremental_demo.sql`: 12 tháng khớp, bốn phép so sánh EXCEPT bằng 0, không trùng khóa, checkpoint kết thúc `2014-01-01`.
6. Chạy Incremental lần nữa phải thành công và không nạp thêm. Kiểm thử replay một tháng là bài kiểm thử riêng; không giữ SQL ép tháng trong Read Next Month khi bàn giao.

**DB hiện tại đã hoàn tất demo này. Không chạy lại file 06 trên DB hiện tại.** Để dựng lại từ đầu, dùng một instance/database demo tách biệt và cấu hình lại các tên database cố định trong script qua bản sao được nhóm quản lý.

## 7. Quy ước dữ liệu cho TV2–TV4

- `NA` chuyển thành SQL NULL. Không điền 0 vào độ trễ thiếu; không suy luận hủy chuyến chỉ từ một cột NULL.
- `planes.year` thành `staging.planes.manufacture_year` để tránh nhầm năm bay.
- `time_hour` là thời điểm UTC lưu bằng DATETIME2 không kèm timezone; `year/month/day/hour` của nguồn là lịch địa phương New York. Nối flights–weather theo `origin,time_hour`; không tự cộng/trừ cố định vài giờ vì có DST.
- HHMM 2400 được giữ nguyên. Staging giữ outlier gió; TV2 xử lý theo quy tắc đã chốt ở lớp biến đổi, giữ khả năng truy vết.
- Khi thiếu weather/plane/airport lookup: giữ chuyến bay, dùng Unknown/cờ độ phủ ở DW; không inner join làm mất chuyến. Công bố mẫu phân tích đủ dữ liệu.
- Luồng weather và flights thêm các khóa còn thiếu theo 12 tháng của snapshot 2013. Ba bảng danh mục thêm hoặc cập nhật theo khóa và giữ các khóa vắng trong CSV.
- Buffer dùng chung, chỉ chạy một pipeline tại một thời điểm.

## 8. Chia sẻ với nhóm

Ưu tiên một Git repo chứa `sql/`, `scripts/`, `ssis/`, `docs/`, các hướng dẫn và file phân công; mỗi người làm một branch, review trước khi merge. Repo nhóm: https://github.com/thannthai/BI_mini-project . Bộ bàn giao được bổ sung vào repo này, giữ lịch sử tài liệu và dữ liệu có sẵn.

Repo nhóm hiện đã theo dõi đủ 5 CSV gốc (file flights khoảng 31 MB), nên clone hoặc tải ZIP GitHub sẽ có dữ liệu; giữ nguyên tên và so SHA-256 trong `evidence/config_audit.json`. Không đưa mật khẩu, `.env`, `.vs`, `bin`, `obj`, `.dtproj.user` vào Git. File PBIX/BAK lớn nên lưu ở kho chia sẻ với phiên bản và ngày tạo rõ ràng.

Mỗi thành viên clone code (đã gồm CSV) + setup DB + đổi Connection Managers + Full Load; audit tự chạy trong Full Load. Không thể dùng file `.dtsx` thay cho database; không thể chỉ gửi screenshot để người khác có dữ liệu. Nếu gửi `.bak`, hướng dẫn restore và đổi server trên máy nhận, đồng thời kiểm tra khả năng tương thích phiên bản SQL Server. Bản backup TV1 chỉ chứa staging/meta và snapshot demo, không được gọi là DW hoàn chỉnh của TV2.

TV2 nhận staging và hợp đồng schema trong `evidence/sql_handoff.json`. Phần metadata mở rộng đã được đưa vào setup và audit SSIS đã tra `rule_key` từ danh mục của TV4. TV2 review phần TV1 và chạy thử trên máy khác trước khi nghiệm thu cuối.

## 9. Sự cố thường gặp

| Hiện tượng | Kiểm tra/xử lý |
|---|---|
| SUM trả NULL, COUNT bằng 0 | Bảng đang rỗng; xem execution log và database của Destination trước |
| OLE DB Destination đỏ | Xem Error List/Execution Results và Mappings; không map `_clean` dạng chuỗi vào sai cột số |
| Row Count variable invalid | Chọn biến Int32 có đúng scope của Data Flow, không gõ tên biến chưa tạo |
| Conditional operator DT_STR | Hai nhánh biểu thức phải có kiểu tương thích; dùng cast tường minh như package hiện tại |
| Commit Batch failed | So actual buffer/expected controls, kiểm tra lọc SelectedMonth và nối đúng output của Conditional Split; không bỏ kiểm tra count |
| flights_batch có 336.776 thay vì tháng 1 | Toàn bộ năm đang đi vào output tháng; kiểm tra điều kiện và output mặc định |
| Incremental chạy xanh nhưng không thêm | Kiểm tra LSET; `2014-01-01` nghĩa đã xong. Dữ liệu đã tồn tại thì insert-if-missing bằng 0 |
| Chỉ Error List báo object invalid | Chạy truy vấn thực trên đúng database để phân biệt cache IntelliSense với lỗi Execute |
| Missing driver/runtime | Cài driver và SSIS runtime phù hợp; kiểm tra đường dẫn DTExec và TargetServerVersion |

Không sửa dữ liệu để che lỗi. Với batch thất bại, giữ log, sửa cấu hình/nguồn lỗi rồi retry; chỉ commit thành công mới được tiến watermark.
