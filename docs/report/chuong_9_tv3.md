# Chương 9. Semantic Model và Dashboard Power BI

Dashboard phân tích 336.776 chuyến bay khởi hành từ New York năm 2013. Hai trang Overview và Diagnostic sử dụng cùng mô hình Import từ kho `NYCFlightsBI.dw`. Bản kiểm thử dùng Power BI Desktop trên Windows và SQL Server `PC\SQLEXPRESS01`. [Power BI Project](../../powerbi/dashboard_design/NYC_Flights_TV3.pbip)

## 9.1. Semantic model

`fact_flight` có một dòng cho mỗi chuyến. Tám dimension nối vào fact bằng quan hệ 1:nhiều, lọc một chiều từ dimension sang fact. `dim_origin_airport` và `dim_dest_airport` dùng hai khóa riêng nên có thể phân tích sân bay đi và điểm đến độc lập. Model ẩn khóa kỹ thuật khỏi danh sách trường báo cáo.

| Dimension | Khóa nối vào fact | Chiều phân tích |
| --- | --- | --- |
| `dim_date` | `date_key` | Năm, quý, tháng, ngày |
| `dim_time_of_day` | `sched_dep_hour_key` | Buổi và giờ khởi hành theo lịch |
| `dim_airline` | `airline_key` | Hãng |
| `dim_origin_airport` | `origin_airport_key` | Sân bay đi |
| `dim_dest_airport` | `dest_airport_key` | Sân bay đến |
| `dim_plane` | `plane_key` | Máy bay và nhóm tuổi |
| `dim_weather` | `weather_key` | Điều kiện tại sân bay đi |
| `dim_flight_status` | `flight_status_key` | Bốn trạng thái chuyến |

Overview dùng tháng, sắp xếp theo số tháng. Diagnostic dùng giờ theo lịch và ngày thực tế. Mô hình hiện dùng các trường thời gian riêng cho từng biểu đồ và drill-through theo ngày.

![Hình 9.1. Model view của Power BI](../../evidence/powerbi_tv3/01-model.jpg)

## 9.2. Measures DAX và đối chiếu SQL

Các measure tỷ lệ lấy mẫu số theo điều kiện của từng KPI. `[On-Time Flights]`, `[Late Arrivals]` và `[Cancelled Flights]` tính `[Total Flights]` qua `CALCULATE` với cờ tương ứng bằng `TRUE()`. `[Late Departures]` lọc `dep_delay_min >= 15`, còn `[Valid Departures]` đếm `dep_delay_min` có giá trị.

| Measure | Công thức DAX | SQL cả năm |
| --- | --- | ---: |
| Total Flights | `SUM(fact_flight[flight_count])` | 336.776 |
| Valid Arrivals | `COUNT(fact_flight[arr_delay_min])` | 327.346 |
| On-Time Rate | `DIVIDE([On-Time Flights] + 0, [Valid Arrivals])` | 75,53% |
| Late Arrival Rate | `DIVIDE([Late Arrivals] + 0, [Valid Arrivals])` | 24,47% |
| Cancellation Rate | `DIVIDE([Cancelled Flights] + 0, [Total Flights])` | 2,45% |
| Late Departure Rate | `DIVIDE([Late Departures] + 0, [Valid Departures])` | 22,19% |
| Avg Arrival Delay | `AVERAGE(fact_flight[arr_delay_min])` | 6,90 phút |
| Median Arrival Delay | `MEDIAN(fact_flight[arr_delay_min])` | −5 phút |
| P95 Arrival Delay | `PERCENTILE.INC(fact_flight[arr_delay_min], 0.95)` | 91 phút |

Chín measure khớp SQL ở cả bốn phạm vi, gồm toàn năm, tháng 1, Delta và JFK (**36/36**). Kiểm thử trên giao diện cũng xác nhận ba bộ lọc đưa thẻ KPI về đúng phạm vi. [Bảng đối chiếu DAX–SQL](../../powerbi/dashboard_design/NYC_Flights_TV3_KPI_Validation.csv)

## 9.3. Overview

Trang Overview có năm thẻ KPI, đường xu hướng theo tháng, phân bố trạng thái, bảng ngày bất thường và bộ lọc tháng, hãng, sân bay đi. Một ngày vào bảng khi tỷ lệ hủy từ 10% trở lên hoặc tỷ lệ đúng giờ dưới 50%. Với toàn bộ năm, bảng có 36 ngày và tổng 34.440 chuyến. Số trên thẻ tổng được Power BI rút gọn thành 337K.

![Hình 9.2. Overview trên dữ liệu cả năm](../../evidence/powerbi_tv3/02-overview.jpg)

| Câu hỏi | Trang và biểu đồ |
| --- | --- |
| Q1. KPI cả năm và theo tháng | Overview, thẻ KPI và xu hướng theo tháng |
| Q2. Hãng tốt hoặc kém trong cùng sân bay đi | Diagnostic, bảng tỷ lệ đúng giờ theo sân bay đi và hãng, chỉ hiện tỷ lệ cho nhóm từ 500 chuyến |
| Q3. Sân bay và giờ có tỷ lệ trễ hoặc hủy cao | Diagnostic, biểu đồ tỷ lệ trễ cất cánh theo sân bay và giờ. Tỷ lệ hủy theo sân bay × giờ nằm trong EDA và chưa có biểu đồ riêng trong project |
| Q4. Độ trễ thay đổi theo giờ | Diagnostic, đường tỷ lệ trễ cất cánh theo giờ cất cánh theo lịch |
| Q5. Điểm đến có tỷ lệ đến trễ cao | Diagnostic, bảng điểm đến với ngưỡng 500 chuyến. Mã gốc cho điểm đến không tra được vẫn có ở fact, bảng hiện dùng nhóm Unknown |
| Q6. Thời tiết và trễ cất cánh hoặc hủy | Diagnostic, ba bảng mưa, tầm nhìn thấp và gió mạnh |
| Q7. Nhóm tuổi máy bay và tỷ lệ đến trễ | Diagnostic, bảng chênh lệch cũ trừ mới và khoảng tin cậy 95% trong từng hãng |
| Q8. Ngày bất thường và yếu tố đi kèm | Overview liệt kê ngày, Diagnostic hiển thị thời tiết từng ngày. Drill-through truyền ngày được chọn |

## 9.4. Diagnostic

![Hình 9.3. Diagnostic trên dữ liệu cả năm](../../evidence/powerbi_tv3/03-diagnostic.jpg)

| Yếu tố | Cách đo và độ phủ |
| --- | --- |
| Sân bay × giờ | Tỷ lệ trễ cất cánh dùng mẫu số có `dep_delay_min`. Chỉ hiện tỷ lệ cho nhóm từ 500 chuyến. Khi lọc một ngày, một số nhóm không còn đủ mẫu và biểu đồ có thể trống. |
| Mưa, tầm nhìn, gió | Mưa khi lượng mưa > 0, tầm nhìn thấp khi ≤ 3 dặm, gió mạnh khi ≥ 20,7 mph. Mưa và tầm nhìn mỗi biến có 335.220 chuyến hợp lệ, gió có 335.142 chuyến. Mỗi bảng dùng mẫu số có dữ liệu của biến đang xét. Gió > 200 mph bị loại theo R4. |
| Tuổi máy bay | Dữ liệu tuổi phủ 278.864 chuyến (82,80%). So sánh mới (< 5 tuổi) và cũ (≥ 15 tuổi) trong từng hãng DL, UA, US và WN. Giữ hai nhóm từ 500 chuyến, tính tỷ lệ trên chuyến có dữ liệu đến. |
| Ngày bất thường | Bảng H4 hiển thị tỷ lệ gặp mưa, tầm nhìn thấp, gió mạnh và độ phủ mưa cho từng ngày. Mức tham chiếu của ngày bình thường lấy từ EDA. |

Từ bảng ngày bất thường trên Overview, nhấp phải dòng **16/01/2013**, chọn **Drill through → Diagnostic**. Trang đích hiển thị **901 chuyến**, **43,02% đúng giờ** và **5,11% hủy**. Nút Back ở góc dưới bên phải trả về trang nguồn. Trong chế độ chỉnh sửa, có thể dùng Ctrl+click để chạy hành động nút.

![Hình 9.4. Drill-through ngày 16/01/2013](../../evidence/powerbi_tv3/04-drill-through-2013-01-16.jpg)

## 9.5. Insight theo giả thuyết

| Giả thuyết | Kết quả và diễn giải |
| --- | --- |
| **H1 · Q3–Q4** | Các đỉnh trễ cất cánh buổi tối khác nhau theo sân bay. EWR lúc 19:00 có 2.483/5.748 chuyến đủ dữ liệu bị trễ (43,20%). JFK lúc 21:00 có 1.332/3.413 (39,03%). LGA lúc 20:00 có 1.099/3.245 (33,87%). |
| **H2 · Q6** | Trong 23.002 chuyến gặp mưa, 39,99% chuyến có dữ liệu cất cánh bị trễ và 8,33% tổng số chuyến bị hủy. Nhóm 312.218 chuyến không mưa có tỷ lệ tương ứng 20,96% và 2,02%. Các nhóm thời tiết có thể chồng lấn. |
| **H3 · Q7** | DL chênh +3,52 điểm phần trăm, khoảng tin cậy 95% [0,94; 6,11], với 824 chuyến nhóm mới và 23.731 chuyến nhóm cũ có dữ liệu đến. UA chênh +1,56 điểm, khoảng [0,41; 2,70]. Khoảng của US và WN chứa 0. |
| **H4 · Q8** | Theo EDA, các chuyến có dữ liệu mưa trong ngày bất thường gặp mưa với tỷ lệ 23,82%, so với 4,93% ngày bình thường. Tổng hợp theo ngày, hãng và sân bay đều khớp 34.440 chuyến và 4.188 chuyến hủy trong 36 ngày bất thường. |

Các kết quả mô tả mối liên hệ quan sát trong năm 2013. Giờ bay, tuyến, hãng và thời tiết có thể cùng thay đổi, nên các chênh lệch cần được đọc trong phạm vi bộ lọc và mẫu số hiển thị.

## 9.6. Khuyến nghị

| Đối tượng | Khuyến nghị |
| --- | --- |
| Điều hành sân bay | Theo dõi riêng các khung giờ tối có tỷ lệ trễ cao và rà soát kế hoạch nguồn lực cho giờ có mưa hoặc tầm nhìn thấp (H1, H2). |
| Bộ phận khai thác hãng | So sánh hiệu suất trong cùng sân bay và nhóm giờ. Dùng kết quả tuổi máy bay để chọn nhóm cần phân tích thêm theo tuyến và lịch khai thác (H1, H3). |
| Công ty du lịch và hành khách doanh nghiệp | Khi so sánh lựa chọn chuyến, xem đồng thời tỷ lệ đúng giờ, tỷ lệ hủy và cỡ mẫu theo hãng, sân bay và giờ. Dùng lịch sử năm 2013 để minh họa biến động giữa các nhóm (Q2, H1, H4). |
