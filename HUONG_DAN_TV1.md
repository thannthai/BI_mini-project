# Hướng dẫn thực hành TV1 — bản lịch sử

Các bước bên dưới ghi lại quá trình xây dựng. Khi setup máy mới, ưu tiên HUONG_DAN_SETUP_VA_CHAY.md và docs/BAT_DAU_BAN_GIAO_TV1.md. Outline GitHub đã được đối chiếu; xem docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md. Hai warning GUI đã sửa, audit đã tự chạy trong Full Load. Không chạy lại script reset 06 trên DB đã hoàn tất demo.

# Hướng dẫn TV1: SSIS, staging và metadata

## 1. Phạm vi và đầu vào đã đọc

- `Bao_cao_Mini_Project_BI.pdf`: 27 trang, nội dung hiện có là Chương 1–4 và tài liệu tham khảo, chưa có Chương 5–13.
- `phan_cong (2).md`: TV1 phụ trách SQL Server, staging, SSIS Full/Incremental Load, audit phía SSIS; chủ Chương 3, viết 5.1–5.5, phần SSIS của 5.6, hướng dẫn chạy, tổng hợp kết luận và hạn chế.
- `data_profiling.md`: kết quả profiling, khóa, số dòng và các vấn đề dữ liệu.
- `data/`: đủ 5 CSV. Đã đếm lại số dòng và kiểm tra khóa 7 cột của flights: số dòng khớp tài liệu, không trùng khóa.

Tài liệu nhắc `docs/plan.md`, `docs/report_outline.md`, `scripts/profiling.py` nhưng các tệp này chưa có trong thư mục được gửi. Vì vậy chưa biết nguyên văn R1–R5 và chi tiết schema meta của outline. Không tự đặt tên R1–R5 cho các kiểm tra mới.

Quyết định ưu tiên: bám PDF Chương 1–4 và phân công mới. Profiling mục 10 còn nói đổi HHMM trong dbt, nhưng PDF 4.4.1 và phân công TV2 đã chốt giữ số HHMM. Giữ nguyên 2400 ở staging. PDF 2.4 chọn đổi planes.year thành manufacture_year tại staging; script khởi tạo áp dụng lựa chọn đó. Báo rõ mapping này cho TV2 vì CSV và profiling vẫn dùng year.

## 2. Công việc TV1 và việc giao TV2

| TV1 làm trong SSIS | TV2 làm trong dbt |
|---|---|
| Đọc CSV, NA -> NULL, ép kiểu, ghi staging | Tích hợp dimension/fact, sinh khóa và Unknown |
| Giữ nguyên độ trễ âm, giờ 2400, gió bất thường | Từ chối dòng weather bất thường và ghi dq_reject |
| Giữ speed, wind_gust trong staging | Loại các cột không dùng khỏi mô hình phân tích |
| Ghi lỗi ép kiểu, số dòng và trạng thái chạy | Tính trạng thái chuyến và các cờ nghiệp vụ |
| Nạp theo tháng, chống nạp trùng, watermark | Chuẩn hóa hãng sản xuất và kiểm thử DW |

Không sửa các CSV. Script SQL được chuẩn bị để bạn chạy; chưa tạo database hoặc chạy SSIS trong phiên hướng dẫn này. Không viết tay file dtsx.

## 3. Thứ tự thực hiện

1. Kết nối SQL Server và chạy script khởi tạo.
2. Tạo project SSIS; chạy được bảng airlines trước.
3. Full Load 4 bảng còn lại, thêm logging và đường lỗi.
4. Đối chiếu đủ 5 bảng: đây là mốc M1a để TV2 bắt đầu dbt.
5. Làm bản Incremental Load, mô phỏng 12 tháng và chạy lại không trùng: mốc M1b.
6. Gắn audit vào thiết kế meta đầy đủ do TV4 cung cấp; viết Chương 5 và hướng dẫn chạy.

Đừng chờ hoàn tất Incremental Load mới bàn giao Full Load cho TV2.

## 4. Bước đầu tiên: SQL Server và tạo bảng

Máy có instance được đăng ký là BI_LAB, Visual Studio Community 18 và extension SSIS. Lần thử sqlcmd tới `.\BI_LAB` chưa kết nối thành công; điều này chưa xác định được dịch vụ đang dừng hay do khả năng truy cập của môi trường chạy.

1. Mở SSMS, chọn Database Engine, Server name `.\BI_LAB`, Windows Authentication.
2. Nếu chưa kết nối, mở SQL Server Configuration Manager kiểm tra dịch vụ `SQL Server (BI_LAB)` và dùng tên instance thực trên máy. Chưa cần bật kết nối từ máy khác.
3. Mở `sql/01_create_staging_meta.sql`, Execute.
4. Refresh Databases: database `NYCFlightsBI` có 3 schema staging, dw, meta. Schema dw để trống cho TV2.

Script tạo 5 bảng staging và 5 bảng meta tối thiểu, thêm `meta.ingest_error` cho lỗi kỹ thuật. Các cột meta là đề xuất vì thiếu outline; gửi TV4 để thống nhất trước khi tích hợp. Chạy lại script không truncate/drop hay xóa dữ liệu, nhưng cũng không tự sửa cấu trúc bảng đã tồn tại.

Hai cột staging.flights.time_hour và staging.weather.time_hour là DATETIME2(0), quy ước tuyệt đối là UTC; không chuyển sang giờ máy Windows. NULL chỉ dành cho những thuộc tính được phép thiếu. Staging không có FK sang danh mục vì dữ liệu nguồn có mã không tra được.

## 5. Tạo project SSIS bằng giao diện

1. Mở Visual Studio -> Create a new project -> tìm `Integration Services Project`.
2. Đặt tên `NYCFlights_ETL`, Location là thư mục `ssis` trong MiniProject. Kiểm tra đường dẫn cuối không bị lồng thừa thư mục.
3. Tạo hai package: `01_FullLoad.dtsx`, `02_IncrementalLoad.dtsx`.
4. Tạo OLE DB Connection Manager tên `CM_NYCFlightsBI`, dùng Microsoft OLE DB Driver for SQL Server, instance đang kết nối được và database NYCFlightsBI. Test Connection.
5. Tạo project parameter DataFolder, kiểu String, trỏ tới thư mục data. Dùng parameter cho đường dẫn file thay vì lặp đường dẫn ở mọi component. Chuỗi kết nối khác máy đặt qua cấu hình, không ghi mật khẩu vào mã nguồn.

## 6. Làm bảng airlines trước để thử kết nối

Trong `01_FullLoad.dtsx`:

1. Thêm Execute SQL Task tên `Prepare airlines`, dùng CM_NYCFlightsBI, SQL: `TRUNCATE TABLE staging.airlines;`. Chỉ task Full Load mới được xóa bảng đích để thay toàn bộ.
2. Thêm Data Flow Task `Load airlines`, nối từ task trước bằng mũi tên Success màu xanh.
3. Bên trong Data Flow: Flat File Source -> Row Count -> OLE DB Destination.
4. Flat File Connection Manager: chọn nyc_airlines.csv; Format Delimited; delimiter dấu phẩy; có tên cột trên dòng đầu; kiểm tra Preview. Giữ đúng delimiter xuống dòng mà Preview đọc được, không mặc định mọi file đều CRLF.
5. Advanced: carrier DT_STR độ dài 2; name DT_STR độ dài 100. Không dựa vào suy luận độ dài mặc định.
6. Row Count gán biến User::AirlinesRows, Int32, bắt đầu bằng 0 cho mỗi lần chạy.
7. Destination: CM_NYCFlightsBI, Table or view - fast load, bảng staging.airlines. Mappings: carrier -> carrier, name -> name.
8. Chạy package. Truy vấn `SELECT COUNT(*) FROM staging.airlines;` phải bằng 16. Chạy lại vẫn bằng 16 vì có task Prepare.
9. Lưu ảnh Control Flow, Data Flow và kết quả COUNT.

Task Prepare trong thiết kế tối thiểu này không bảo đảm Full Load cũ được giữ nguyên nếu lần nạp mới thất bại. Chỉ bàn giao khi cả kiểm tra và log xác nhận thành công. Cải tiến sau: nạp vào bảng đệm rồi thay đích trong transaction.

## 7. Mở rộng Full Load đủ 5 bảng

Chạy tuần tự airlines -> airports -> planes -> weather -> flights để dễ quan sát và sửa lỗi. Mỗi bảng có Prepare riêng và Data Flow riêng.

### 7.1 Đọc CSV có NA

Với bảng planes/weather/flights, cấu hình ban đầu các cột nguồn thành DT_STR; cột số và time_hour dùng độ dài 64, cột mô tả dùng độ dài phù hợp (100/150 theo SQL). Chữ NA có thể nằm ngoài các dòng Preview nên không để Flat File tự ép mọi cột số ngay ở nguồn.

Data Flow đề xuất:

`Flat File Source -> Derived Column (NA thành NULL) -> Data Conversion -> Row Count -> OLE DB Destination`.

Ví dụ Derived Column tạo cột dep_delay_clean, kiểu vẫn là chuỗi:

```text
TRIM([dep_delay]) == "NA" ? NULL(DT_WSTR,64) : (DT_WSTR,64)[dep_delay]
```

Dùng NULL(DT_WSTR,64) và nhánh còn lại ép DT_WSTR trong toán tử điều kiện; NULL(DT_STR,...) nằm bên trong biểu thức có thể gây lỗi validation. Tương tự với các cột số thiếu. Data Conversion đổi dep_delay_clean sang DT_I2 rồi map cột kết quả sang dep_delay. Chữ NA được xử lý trước conversion để không thành lỗi. Với tailnum, dùng biểu thức `(DT_STR,10,1252)(TRIM([tailnum]) == "NA" ? NULL(DT_WSTR,10) : (DT_WSTR,10)[tailnum])` để đầu ra cuối là chuỗi nullable non-Unicode khớp VARCHAR(10); không chuyển mã máy bay thành số.

Ví dụ riêng cho planes: year_clean = `TRIM([year]) == "NA" ? NULL(DT_WSTR,64) : (DT_WSTR,64)[year]`; speed_clean = `TRIM([speed]) == "NA" ? NULL(DT_WSTR,64) : (DT_WSTR,64)[speed]`. Hai đầu ra là Unicode string DT_WSTR; Data Conversion tiếp theo vẫn đổi sang DT_I2 như bình thường.

| SQL đích | SSIS chuyển đổi |
|---|---|
| SMALLINT | DT_I2 |
| TINYINT | DT_UI1 |
| INT | DT_I4 |
| FLOAT | DT_R8 |
| VARCHAR(n) | DT_STR với độ dài/code page phù hợp |
| DATETIME2(0) | DT_DBTIMESTAMP2, scale 0 |

### 7.2 time_hour

Trong cả hai file, time_hour có dạng `2013-01-01T10:00:00Z`. Tạo chuỗi 19 ký tự bằng `REPLACE(SUBSTRING(time_hour,1,19),"T"," ")`, rồi Data Conversion sang DT_DBTIMESTAMP2. Vì toàn bộ nguồn đã là UTC, đây chỉ là đổi biểu diễn, không cộng/trừ giờ. Map sang cột SQL time_hour và ghi rõ UTC trong bàn giao.

### 7.3 Mapping dễ nhầm

- CSV planes.year -> staging.planes.manufacture_year.
- flights.year vẫn -> staging.flights.year.
- flights dep_time/arr_time chứa 2400: lưu SMALLINT, không TIME.
- wind_speed/wind_gust -> FLOAT; không dùng SMALLINT hoặc precision quá nhỏ.
- Tên dài airports.name cần độ dài tối thiểu 51; script dùng 150.
- Nguồn và đích khác thứ tự tên cột phải map bằng tên, không chỉ dựa vào vị trí.

### 7.4 Đường lỗi

Ở nguồn, Derived Column và Data Conversion, cấu hình Error/Truncation thành Redirect row khi component hỗ trợ; nối đường đỏ để lưu lỗi. Không chọn Ignore failure. Đường lỗi chuyển đổi có ErrorCode và ErrorColumn. Lưu kèm run_id, file nguồn, nội dung dòng/các cột nguồn. Có thể dùng file lỗi riêng từng run cho lần thử đầu; bản bàn giao phải có log lỗi và dữ liệu lỗi truy vết được (bảng meta.ingest_error hoặc phương án đã thống nhất).

Nếu có lỗi ép kiểu, đánh dấu lần chạy FAILED và không cập nhật watermark. Với bộ nguồn hiện tại, dự kiến không có lỗi ép kiểu, nhưng phải ghi số đo thật sau khi chạy. Dòng weather gió bất thường vẫn là số hợp lệ: giữ nguyên ở staging, không đưa vào lỗi ép kiểu.

### 7.5 Đối chiếu

Chạy `sql/02_check_staging.sql` sau Full Load:

| Bảng | Số dòng |
|---|---:|
| staging.airlines | 16 |
| staging.airports | 1.458 |
| staging.planes | 3.322 |
| staging.weather | 26.115 |
| staging.flights | 336.776 |

Khóa flights không trùng, khóa weather không trùng; 2400, độ trễ âm và một giá trị gió bất thường vẫn tồn tại. Chỉ xong bước này mới ghi Full Load hoàn thành.

## 8. Log cho mỗi lần chạy

Tạo run_id mới cho mỗi lần chạy; giữ cùng run_id cho tất cả sự kiện của lần đó. meta.data_flow giữ trạng thái hiện tại/watermark; meta.event_log giữ lịch sử, không ghi đè lịch sử.

1. Execute SQL Task trước luồng: ghi START/RUNNING vào event_log, cập nhật started_at của data_flow.
2. Row Count đếm dòng đọc, dòng hợp lệ, dòng lỗi; biến đếm phải reset mỗi lần chạy.
3. Sau kiểm tra thành công: ghi END/SUCCEEDED, số dòng và finished_at.
4. Event Handler OnError: ghi ERROR/FAILED và thông điệp; kiểm soát Propagate để tránh ghi một lỗi nhiều lần. Không cập nhật LSET ở nhánh lỗi.
5. Với Full Load nhỏ hiện tại, đối chiếu rows_read = rows_inserted + rows_rejected. Với Incremental Load có lọc batch, đếm riêng rows_in_batch và rows_already_present; không so số dòng quét toàn file với số dòng của một tháng.

Execute SQL Task dùng OLE DB có placeholder `?`; Parameter Mapping theo thứ tự 0,1,2... Kiểm tra loại ResultSet khi lấy run_id hoặc watermark. Hướng dẫn tham khảo: https://learn.microsoft.com/en-us/sql/integration-services/control-flow/execute-sql-task?view=sql-server-ver17

## 9. Incremental Load sau khi bàn giao M1a

Đây là giai đoạn sau Full Load. Script khởi tạo 01 không tự triển khai pipeline này. Ngày 09/11 đã bổ sung `sql/04_incremental_procedures.sql`: chạy trong SSMS để cài `meta.usp_begin_incremental` và `meta.usp_commit_incremental`; SSIS vẫn phải được dựng bằng giao diện. Chưa xác nhận chạy SQL Server cho script này từ môi trường trợ lý, cần người thực hiện chạy và kiểm tra kết quả thật.

- Batch 1: [2013-01-01,2013-02-01), ..., batch 12: [2013-12-01,2014-01-01), tính từ year/month/day địa phương New York.
- Mỗi tháng xử lý weather trước flights. Với CSV tĩnh, SSIS có thể phải quét cả file rồi Conditional Split chọn tháng; chỉ phần ghi vào đích là tăng dần, không tuyên bố chỉ đọc vật lý một tháng.
- Ba danh mục airlines/airports/planes vẫn Full Load; flights/weather không truncate trong mỗi batch tăng dần.
- Dùng Lookup theo 7 cột của flights, và origin + time_hour của weather. Chỉ đường No match mới được insert; đường Match đếm là already_present. Không dùng riêng số hiệu flight làm khóa. Chỉ chạy một pipeline tại một thời điểm trong phiên bản này.
- Để chống chạy lại sau lỗi nghiêm ngặt hơn, dùng bảng đệm kỹ thuật trong staging, rồi insert-not-exists và cập nhật watermark trong cùng transaction SQL. Đây là cải tiến độ tin cậy cần làm khi hoàn thiện, không phải một schema NDS mới.
- Theo quy ước của starter: LSET là cận trên độc quyền của khoảng đã xử lý thành công. Ban đầu LSET=2013-01-01. CET=2013-02-01. Phiên bản hướng dẫn thực hành dùng hai bảng đệm, INSERT NOT EXISTS và cập nhật CẢ HAI checkpoint trong một transaction ở usp_commit_incremental: nếu một bước commit lỗi thì rollback cả hai bảng và không tăng LSET. Dù có hai dòng checkpoint, chúng phải bằng nhau. Chạy lại tháng đã xử lý không làm LSET lùi.
- Cần một lần reset riêng để demo Incremental từ đầu sau Full Load: sao lưu bằng chứng Full Load, rồi chỉ xóa staging.flights/weather và reset checkpoint của inc_flights/inc_weather, đồng thời ghi log reset. Không chạy reset tự động mỗi lần package Incremental khởi động; phối hợp TV2 trước vì staging đang được dùng chung.
- Thử chạy tháng 1 hai lần: lần đầu 27.004 flights, lần hai thêm 0; log vẫn lưu cả hai lần chạy. Tiếp tục 11 tháng còn lại. Kết quả sau 12 batch phải giống Full Load.

Trước lần reset để demo, nếu staging vẫn có đủ cả năm do Full Load thì cả lần đầu và lần chạy lại tháng 1 đều thêm 0 dòng; điều này kiểm tra chống trùng, KHÔNG phải bằng chứng đã nạp mới tháng 1 từ đích trống. Lần demo từ đích trống sau đó mới kỳ vọng thêm 27.004 flights ở tháng 1. Script 04 không xóa dữ liệu và không reset checkpoint.

Luồng thực hành: Begin Incremental (Single row -> User::RunId) -> Prepare weather_batch -> Load weather_batch -> Prepare flights_batch -> Load flights_batch -> Commit Batch. Begin nhận User::BatchMonth; Commit nhận User::RunId và User::BatchMonth. Procedure tự sinh log START/END cho quá trình thành công và log ERROR nếu commit lỗi. Lỗi SSIS trước khi tới Commit cần handler OnError riêng của package Incremental (bổ sung sau), không dùng logger Full Load sao chép nguyên trạng. Chỉ chạy một package dùng hai bảng đệm này tại một thời điểm.

Số flights từng tháng: 27004, 24951, 28834, 28330, 28796, 28243, 29425, 29327, 27574, 28889, 27268, 28135.

## 10. Kiểm tra và bằng chứng báo cáo

Ba thời điểm: trước nạp (file, header, schema, số cột); trong nạp (NA/ép kiểu, lỗi, row count); sau nạp (count, khóa trùng, đối soát batch, trạng thái log).

| Phần | Nội dung và bằng chứng TV1 cần giữ |
|---|---|
| Chương 3 | Kiểm tra kiến trúc PDF hiện có; mô tả đúng công cụ và môi trường chạy thật |
| 5.1 | Danh sách package, parameter, connection, ảnh cấu trúc project |
| 5.2 | Full Load: Control Flow, Data Flow, mapping NA/kiểu, kết quả 5 bảng |
| 5.3 | Incremental: điều kiện chọn batch, khóa Lookup, LSET/CET, bảng 12 batch |
| 5.4 | Kiểm tra trước/trong/sau, lỗi ép kiểu; bổ sung đúng R1–R5 khi nhận outline |
| 5.5 | Ảnh event_log, lần lỗi và lần chạy lại, không trùng bản ghi |
| 5.6 phía SSIS | SSIS ghi những trường audit nào, ví dụ một run thật; TV4 viết thiết kế meta đầy đủ |
| 12.2 | Cách mở project, cấu hình server/data, chạy Full và Incremental |
| Chương 11/13 | Hạn chế mảng SSIS, đề xuất cải tiến, kết luận dựa trên kết quả đã chạy |

Tạo thư mục evidence cho ảnh thật; không dựng ảnh hoặc ghi kết quả chưa chạy. Bàn giao TV2: server/database đã thống nhất, tên và cột 5 bảng staging, time_hour là UTC, manufacture_year đã đổi tên, kết quả count và log lần chạy thành công. DDL meta tối thiểu bàn giao TV4 để mở rộng.

## 11. Điểm cần thống nhất trước khi hoàn thiện

1. Nhận thêm report_outline.md và plan.md để có nguyên văn R1–R5 và hợp đồng meta. Hiện chỉ đề xuất cấu trúc tối thiểu, không khẳng định đó là thiết kế đã duyệt.
2. Tài liệu nói dimension dùng ROW_NUMBER nhưng dim_weather có thể thêm thành viên qua 12 tháng. Nạp lại dimension bằng ROW_NUMBER trên tập đang tăng có thể làm đổi khóa fact cũ. TV2 cần chốt dimension cố định từ nguồn đầy đủ hoặc rebuild/rekey fact cùng lúc; TV1 không tự sửa thiết kế DW.
3. Giả định dep_time NULL là hủy được chốt trong PDF: giữ dữ liệu nguồn ở staging; TV2 tạo trạng thái và báo cáo phải ghi đây là giả định.

Tham khảo cấu hình nguồn và chuyển hướng lỗi:
- https://learn.microsoft.com/en-us/sql/integration-services/connection-manager/flat-file-connection-manager?view=sql-server-ver17
- https://learn.microsoft.com/en-us/sql/integration-services/data-flow/error-handling-in-data?view=sql-server-ver17
