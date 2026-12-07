# TV3 trên thiết kế kho dữ liệu mới

## Kiểm thử TV1 và TV2

- Baseline của nhóm là `3ea6a20`. Dùng [hướng dẫn TV1](BAN_GIAO_DONG_BO_TV1.md) và [hướng dẫn TV2](../HUONG_DAN_CHAY_THU_DBT_TV2.md). Full Load thay dữ liệu staging, nên dùng database thử riêng. Chạy SQL 22 với database đích đã chọn bằng `sqlcmd -d` vì file tạo procedure không tự chọn database.
- SQL setup và metadata đã chạy trên database thử. Package Incremental nạp được ba danh mục (16 hãng, 1.458 sân bay, 3.322 máy bay). Data Flow weather dừng ở lỗi DTExec `0xC000F427` trên SQL Server 2022 Express. Full Load sau đó chạy thành công trong SSIS Designer. Lượt Incremental 6 + 6 tháng cần tiếp tục sau khi SQL Server kết nối ổn định.
- Để tách kiểm thử TV2 khỏi lỗi SSIS, chép 336.776 dòng flights và 26.115 dòng weather từ bản staging thử nghiệm đủ năm. Chạy `dbt build --full-refresh --vars '{full_2013: true}'` với ODBC Driver 17 trên database thử. Kết quả 16 model, 65 test và 1 hook thành công. `mart_day_features` có 365 ngày.

## Power BI

1. Mở [NYC_Flights_TV3.pbip](../powerbi/dashboard_design/NYC_Flights_TV3.pbip) trong Power BI Desktop và giữ hai thư mục đi kèm cùng vị trí.
2. Trong **Transform data → Manage parameters**, đổi `SqlServerName` và `SqlDatabaseName` sang kho đã build. Chọn **Close & Apply** rồi **Refresh** với thông tin xác thực đã được cấp.
3. Đối chiếu Overview với SQL cả năm. Kỳ vọng 336.776 chuyến, 75,53% đúng giờ, 24,47% đến trễ, 2,45% hủy và 22,19% trễ cất cánh.
4. Nhấp phải ngày **16/01/2013** trong bảng ngày bất thường → **Drill through → Diagnostic**. SQL đối chiếu ngày này là 901 chuyến, 43,02% đúng giờ và 5,11% hủy.
5. Trang **Data Mining** nhúng snapshot hai bảng tổng hợp của TV4 từ `mining/output/` để có thể mở cùng báo cáo. Snapshot hiển thị sáu nhóm ngày và ba cấu hình classifier. Kết quả mining phản ánh mẫu và cách chia tập ghi trong [tài liệu mining](../mining/README.md). Cần TV4 review trước khi dùng kết luận trong báo cáo nhóm.

## Chương 9

| Câu hỏi | Trang và biểu đồ |
| --- | --- |
| Q1 | Overview, thẻ KPI và xu hướng theo tháng |
| Q2 | Diagnostic, đúng giờ theo sân bay đi và hãng |
| Q3–Q4 | Diagnostic, trễ cất cánh và hủy theo sân bay đi và giờ theo lịch |
| Q5 | Diagnostic, đến trễ theo sân bay đến |
| Q6 | Diagnostic, mưa, tầm nhìn thấp và gió mạnh |
| Q7 | Diagnostic, chênh lệch tỷ lệ đến trễ giữa nhóm máy bay cũ và mới trong cùng hãng |
| Q8 | Overview và Diagnostic, drill-through ngày bất thường |
| Q9 | Data Mining, đặc trưng nhóm ngày và kết quả classifier |

Fact có 15 cột vật lý và giữ grain một dòng mỗi chuyến. Measure tổng dùng `COUNTROWS(fact_flight)`. Measure đúng giờ, đến trễ và hủy lọc qua `dim_flight_status[status_code]`. Mẫu số của hai tỷ lệ đến lấy chuyến có `has_arrival_data`, tỷ lệ trễ cất cánh dùng chuyến có `is_departed`, tỷ lệ hủy dùng tổng chuyến. Hai bảng sân bay giữ vai trò đi và đến riêng. Cờ `is_inferred` giúp phân biệt mã quan sát được còn thiếu thông tin danh mục. Phân cấp `Calendar` gồm năm, quý, tháng và ngày.

EDA gốc nằm trong [notebook](../scripts/eda/eda_nyc_flights.ipynb) và [mục 8.1–8.5](report/bao_cao_eda_tv3.docx). Phân tích chỉ mô tả dữ liệu NYC năm 2013. Các chênh lệch theo thời tiết và tuổi máy bay cần đọc cùng độ phủ và cỡ mẫu. Trang mining là kết quả hồi cứu, với nhóm nghiêm trọng nhất chỉ có hai ngày.


## Trạng thái nghiệm thu

- Full Load qua `DTExec 16 /VALIDATE` với năm đường dẫn CSV cục bộ và database thử. Lệnh này kiểm tra cấu hình package. DTExec 17 đi kèm Visual Studio báo `0x80040154` lúc khởi tạo DTS.Application.
- Đã đối chiếu toàn bộ cột nguồn của fact và tám dimension trong PBIP với database thử. Đã kiểm tra tham chiếu cột và measure của các biểu đồ. SQL xác nhận các mốc cả năm và ngày 16/01/2013 ở trên.
- Power BI Desktop mở được ba trang. Lượt đầu tải fact bị lỗi thiếu bộ nhớ trong SQL Server buffer pool. Sau khi đóng các cửa sổ Power BI thử và giữ một cửa sổ Live, refresh trực tiếp qua shared memory đã hoàn tất và KPI khớp SQL. Bản PBIX phía dưới dùng CSV trích từ đúng kho thử.
- Việc publish và cấp quyền sử dụng dataset cần workspace và thông tin tài khoản do nhóm xác nhận.

## Bản Power BI đã kiểm thử trong Desktop

- Mở [NYC_Flights_TV3_Snapshot.pbix](../powerbi/dashboard_design/NYC_Flights_TV3_Snapshot.pbix) để xem dữ liệu Import của kho thử mà không cần kết nối. Đây là bản demo tại thời điểm kiểm thử. Dùng PBIP và hai tham số SQL ở trên khi cần refresh từ kho.
- Overview hiển thị **337K** chuyến (SQL đếm **336.776**), **75,53%** đúng giờ, **24,47%** đến trễ, **2,45%** hủy và **22,19%** trễ cất cánh.
- Đã drill-through ngày **16/01/2013** từ Overview vào Diagnostic. Tại biểu đồ **Flight performance by calendar level**, nút đi xuống cấp kế tiếp chuyển qua tháng January và ngày Jan 16. **Drill up** quay về mức tháng.
- Data Mining đã hiển thị sáu nhóm ngày, ba cấu hình classifier và AUC kiểm thử 0,687 cho cấu hình có thời tiết.
- DBT chạy lại tháng 1 bằng MERGE trên kho thử. Kết quả 33 test đạt và tổng số chuyến vẫn là 336.776.
## Kiểm thử TV1 trong SSIS Designer

- Dùng bản sao solution tại máy kiểm thử và đổi cả đường dẫn CSV lẫn kết nối SQL. Full Load và Incremental dùng hai database thử riêng. Không chạy Full Load trên database dùng cho Power BI.
- Visual Studio báo Full Load thành công và DtsDebugHost thoát với mã 0. SQL xác nhận đủ năm bảng: 16 hãng, 1.458 sân bay, 3.322 máy bay, 26.115 dòng thời tiết và 336.776 chuyến. Audit ghi trạng thái hoàn tất cho cả năm bảng.
- Database thử Incremental đã được dựng và đặt `ThroughMonth=6`. Lượt đầu dừng ở validation vì OLE DB báo login timeout và Shared Memory timeout 258. Kiểm tra lại kết nối trước khi chạy mốc 6, rồi mới đổi `ThroughMonth=12` để chạy phần còn lại.
## Refresh trực tiếp từ SQL Server

Đã kiểm chứng với nguồn lpc:.\SQLEXPRESS01 và database thử NYCFlightsBI_Main_20261207. Chọn Windows Authentication trong Power BI Desktop. Nếu lượt đầu báo thiếu bộ nhớ ở buffer pool, đóng các cửa sổ Power BI thử khác rồi chạy lại Refresh. Lượt chạy lại đã hiển thị 337K chuyến và các tỷ lệ 75,53%, 24,47%, 2,45% và 22,19%.
