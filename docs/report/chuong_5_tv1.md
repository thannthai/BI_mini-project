# Chương 5. Nạp dữ liệu staging bằng SSIS

## 5.1. Chuẩn bị năm nguồn CSV

Hai gói SSIS trong dự án `NYCFlights_ETL` cùng xử lý năm tệp CSV năm 2013. Full Load thay toàn bộ dữ liệu sau khi kiểm tra. Incremental Load chọn từng danh mục và từng tháng cần đồng bộ. Cả hai dùng khóa phiên SQL Server (`sp_getapplock`) để tránh hai lượt chạy cùng ghi vào vùng đệm.

Tác vụ Check CSV and SHA256 gọi PowerShell để kiểm tra tên và thứ tự cột, tính mã băm SHA-256 và chuẩn bị tệp theo tháng cho flights và weather. Tháng lấy theo ngày địa phương tại New York. Cột `time_hour` giữ mốc UTC để nối chuyến bay với quan trắc thời tiết.

Trong Data Flow, Derived Column chuyển ký hiệu thiếu `NA` thành NULL trước khi Data Conversion ép kiểu. Năm sản xuất của máy bay được đổi tên thành `manufacture_year` để phân biệt với năm của chuyến bay. Row Count đếm số dòng đi qua luồng để đối chiếu với kết quả ghi vào SQL Server.

## 5.2. Full Load và điều kiện công bố dữ liệu

![Hình 5.1. Control Flow của 01_FullLoad.dtsx trong Visual Studio.](tv1_full_load.png)

Mỗi tác vụ Prepare làm trống bảng đệm tương ứng trong nhóm `staging.*_full`. Năm tác vụ Load ghi vào vùng đệm để các bảng mà dbt đang đọc vẫn giữ dữ liệu của lần công bố trước. Quality Audit kiểm tra bản vừa nạp. Quality Gate chỉ cho đi tiếp khi cả năm bảng đạt yêu cầu về số dòng, khóa không rỗng và khóa duy nhất, tổng cộng 15 điều kiện bắt buộc.

Nếu vi phạm, nhánh Reject Full Load ghi nhận lỗi và dừng gói. Nếu đạt, File System Task chuẩn bị thư mục, Data Profiling Task thống kê dữ liệu và XML Task dùng XSLT để rút gọn kết quả. Chẳng hạn, 3.299 trong 3.322 máy bay thiếu tốc độ (99,31%). Vì vậy nhóm giữ NULL để người phân tích biết mức độ thiếu của thuộc tính này.

Tác vụ Publish and Log Success thay năm bảng chính, ghi mã băm và nhật ký thành công trong cùng một giao dịch. Nếu bước ghi cuối cùng lỗi, SQL Server hoàn tác cả giao dịch. Tệp XML có thể đã được tạo trước thời điểm đó, nên nhóm xác nhận thành công bằng sự kiện END trong nhật ký. Full Load giữ nguyên mốc tiến độ của Incremental Load.

## 5.3. Incremental Load cho năm bảng

![Hình 5.2. Năm tác vụ Load trong vòng lặp Load Remaining Months.](tv1_incremental_load.png)

Ở vòng đầu, SSIS kiểm tra riêng airlines theo `carrier`, airports theo `faa` và planes theo `tailnum`. Nếu mã băm và số dòng khớp, gói bỏ qua danh mục đó. Nếu có thay đổi, gói thêm khóa mới và cập nhật thuộc tính khác biệt. Ba danh mục không có tháng nghiệp vụ nên chỉ cần xét một lần trong mỗi lượt chạy.

Với flights và weather, Read Next Month chọn các tháng còn thiếu hoặc đã thay đổi trong phạm vi `ThroughMonth`. SSIS đối chiếu mã băm và số dòng của từng tháng. Khi một trong hai nguồn thay đổi, gói xử lý lại cặp dữ liệu của tháng đó. Commit Batch ghi hai bảng, mã băm và tiến độ trong cùng giao dịch.

**Bảng 5.1. Kết quả nạp hai đợt trên cơ sở dữ liệu thử ban đầu trống**

| Phạm vi đã nạp | Chuyến bay lũy kế | Thời tiết lũy kế | Mốc LSET |
| --- | ---: | ---: | --- |
| Tháng 1–6 | 166.158 | 13.014 | 01/07/2013 |
| Tháng 1–12 | 336.776 | 26.115 | 01/01/2014 |

LSET đánh dấu biên kết thúc của phần đã nạp thành công. CET là biên đang xét. Khi tháng 6 hoàn tất, lần kế tiếp bắt đầu từ tháng 7. Nếu một tháng cũ được sửa sau khi đã nạp đủ năm, gói xử lý lại tháng đó và giữ mốc 01/01/2014.

## 5.4. Kiểm tra dữ liệu và đối chiếu hai cách nạp

Ngày 12/12/2026, nhóm kiểm tra hai gói SSIS trên SQL Server bằng bộ CSV năm 2013. Bảng 5.2 trình bày số dòng trong năm bảng sau khi nạp đủ năm. Cột khóa cho biết cách nhận diện một bản ghi khi kiểm tra trùng hoặc cập nhật dữ liệu.

**Bảng 5.2. Số dòng và khóa tự nhiên của từng bảng staging**

| Bảng | Khóa tự nhiên | Số dòng |
| --- | --- | ---: |
| airlines | carrier | 16 |
| airports | faa | 1.458 |
| planes | tailnum | 3.322 |
| weather | origin, time_hour | 26.115 |
| flights | year, month, day, carrier, flight, origin, sched_dep_time | 336.776 |
| Tổng | Năm bảng | 367.687 |

Nhóm so sánh flights và weather sau hai đợt nạp với bản chụp Full Load. Với mỗi bảng, phép `EXCEPT` được thực hiện theo cả hai chiều để tìm dòng thiếu hoặc dòng thừa. Cả bốn phép so sánh đều trả về 0 dòng. Truy vấn nhóm theo khóa cũng không phát hiện khóa trùng ở hai bảng.

## 5.5. Kiểm thử lỗi và khả năng chạy lại

Nhóm thay đổi từng bản sao CSV trên cơ sở dữ liệu thử và theo dõi cả dữ liệu đã công bố lẫn nhật ký. Ca trùng mã hãng giữ nguyên số dòng để kiểm tra xem Quality Gate có phát hiện được lỗi mà phép đếm bỏ sót hay không.

**Bảng 5.3. Kết quả thử lỗi và khôi phục**

| Tình huống | Kết quả quan sát |
| --- | --- |
| Đổi tên cột carrier thành airline | Gói từ chối cấu trúc tệp trước khi nạp. |
| Đổi mã 9E thành AA | Tệp vẫn có 16 dòng nhưng chỉ còn 15 mã khác nhau. Quality Gate chặn công bố. Bảng chính vẫn có 16 mã. |
| Gây lỗi khi ghi bảng thứ năm | SQL Server hoàn tác cả giao dịch. Dữ liệu đã thay thử ở bảng hãng và thời tiết không xuất hiện ở bảng chính. |
| Đặt nhiệt độ thành BAD_TEMP | Dòng sai kiểu được ghi vào meta.ingest_error. Lô thiếu dòng bị từ chối và LSET giữ nguyên. |
| Khôi phục tệp sạch và chạy lại | Gói nạp đủ 12 tháng. Lần kế tiếp ghi SKIP khi dữ liệu và số dòng đều khớp. |

Khi xử lý sự cố, nhóm dùng `run_id` để tìm sự kiện ERROR và đọc dòng nguồn trong `meta.ingest_error` nếu lỗi xảy ra lúc chuyển kiểu. Sau khi sửa tệp, gói tiếp tục từ mốc thành công gần nhất. CET có thể phản ánh lần thử bị lỗi nên không dùng riêng CET để kết luận đã nạp xong.

## 5.6. Metadata và nhật ký kiểm tra chất lượng

Bảng `meta.data_flow` lưu tiến độ từng luồng. Bảng `meta.file_registry` lưu 27 mã băm sau khi nạp đủ năm, gồm ba danh mục và 24 tệp tháng của hai bảng nghiệp vụ. Bảng `meta.event_log` liên kết từng lượt chạy với kết quả kiểm tra, số dòng và trạng thái qua `run_id`.

**Bảng 5.4. Kiểm chứng việc cập nhật dữ liệu lịch sử qua nhật ký SSIS**

| Thao tác trên bản sao CSV | Tháng được chọn | Kết quả trong nhật ký |
| --- | --- | --- |
| Sửa độ trễ chuyến UA 1545 ngày 01/01 từ 2 lên 45 phút | Tháng 1 | Đọc 27.004 chuyến, sửa 1 dòng, giữ nguyên 27.003 dòng, thêm 0 dòng. |
| Sửa dữ liệu tháng 1 và tháng 12 | Tháng 1 và 12 | Mặt nạ 100000000001. Mười tháng ở giữa được bỏ qua. |
| Chạy lại khi nguồn không đổi | Không có | SKIP với mặt nạ 000000000000. |

Mỗi vị trí trong mặt nạ ứng với một tháng từ trái sang phải, bắt đầu từ tháng 1. Giá trị 1 nghĩa là tháng đó cần xử lý. Ở phép thử đầu tiên, khóa chuyến bay giữ nguyên nên SSIS sửa đúng giá trị `dep_delay` mà không tạo thêm chuyến. Cách này phát hiện chỉnh sửa trên bản chụp CSV, nhưng chưa tự xóa bản ghi khi khóa biến mất khỏi nguồn.

**Kết quả kiểm tra chất lượng**

Thủ tục `meta.usp_quality_audit` ghi bảy sự kiện VALIDATION cho các nhóm R1–R5 và P1–P2. Năm nhóm R liên kết với phiên bản luật đang hoạt động trong `meta.dq_rule` qua `rule_key`. Trên bộ CSV gốc, 35 phép kiểm tra cho kết quả 30 đạt, 5 cảnh báo và 0 thất bại.

Ngưỡng gió R4 mặc định là 200 mph. Khi hạ xuống 40 mph trong một giao dịch thử, số quan trắc vượt ngưỡng tăng từ 1 lên 5. Nhóm hoàn tác giao dịch để khôi phục cấu hình. Bốn cảnh báo R5 còn lại ghi nhận 1.556 chuyến thiếu quan trắc thời tiết, 2.512 chuyến thiếu số đăng ký, 50.094 chuyến có số đăng ký không tra được trong planes và 7.602 chuyến có sân bay đến không tra được trong airports. Các chuyến này được giữ lại ở staging.

**Vận hành theo lịch**

Windows Task Scheduler có thể gọi `run_incremental_etl.ps1` để nạp theo lịch. Khi chạy thử tập lệnh trên cơ sở dữ liệu đã đủ năm, tiến trình trả mã 0 và nhật ký ghi SKIP. Phép thử này kiểm chứng tập lệnh nạp SSIS. Các bước dựng kho bằng dbt và làm mới Power BI được thực hiện riêng.
