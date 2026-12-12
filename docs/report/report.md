# BÁO CÁO – MINI PROJECT

**Trường Đại học Khoa học Tự nhiên – ĐHQG TP.HCM · Khoa Công nghệ Thông tin**

## HỆ THỐNG BUSINESS INTELLIGENCE TÍCH HỢP AI

### Dữ liệu chuyến bay New York năm 2013

|              |                                                                 |
| ------------ | --------------------------------------------------------------- |
| Giảng viên | **[CẦN BỔ SUNG: họ tên giảng viên]**                |
| Lớp         | **[CẦN BỔ SUNG: mã lớp]**                             |
| Nhóm        | **[CẦN BỔ SUNG: số nhóm]**                            |
| Thành viên | **[CẦN BỔ SUNG: MSSV – Họ và tên, 4 thành viên]** |
| Năm học    | **[CẦN BỔ SUNG: năm học]**                            |
| Ngày        | **[CẦN BỔ SUNG: ngày tháng năm]**                    |

> **Ghi chú cho bản nháp (xóa khi chuyển sang Word):**
>
> - **[Đề xuất]** là phương án nhóm chưa duyệt; **[CẦN BỔ SUNG: …]** là thông tin còn thiếu. Tìm hai cụm này để biết còn việc gì.
> - Các sơ đồ viết bằng mermaid để xem nhanh; bản cuối nên vẽ lại bằng draw.io hoặc công cụ khác rồi chèn ảnh.
> - Các chương 5–13 sẽ bổ sung sau khi nhóm chia việc (xem `docs/report_outline.md`). Các chỗ nhắc "Chương 5", "Chương 7", "Chương 11" hiện chỉ là chữ, chưa có liên kết.
> - Mọi con số trong báo cáo do code tính ra từ các tệp CSV. Hầu hết nằm trong `scripts/profiling.py`; các số do code tính riêng, chưa nằm trong script, gồm: tỷ lệ trễ 24,47%, tỷ lệ trễ cất cánh 22,19%, 107 mã sân bay, các số trong bảng ngưỡng ở mục 1.4, và các số riêng của Chương 4 (độ phủ tuổi máy bay, chuẩn hóa tên hãng sản xuất, số dòng của các phương án grain).

**Mục lục (tạm):** Chương 1. Giới thiệu đề tài · Chương 2. Tổng quan dữ liệu · Chương 3. Kiến trúc hệ thống · Chương 4. Thiết kế Data Warehouse · Tài liệu tham khảo

---

# Chương 1. Giới thiệu đề tài

## 1.1 Bối cảnh và chủ đề phân tích

Một chuyến bay có đúng giờ hay không ảnh hưởng đồng thời đến hành khách, hãng bay và sân bay. Khi dữ liệu vận hành được tổ chức tốt, có thể chỉ ra tình trạng trễ hoặc hủy chuyến tập trung ở đâu, vào lúc nào và đi kèm điều kiện nào. Từ đó người quản lý có căn cứ để quyết định thay vì dựa vào cảm nhận.

Đề tài sử dụng bộ dữ liệu *NYC Flights 2013* trên Kaggle [1] ([https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013](https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013)). Bộ dữ liệu gồm 336.776 chuyến bay cất cánh từ ba sân bay của New York (EWR, JFK, LGA) trong năm 2013, kèm dữ liệu thời tiết theo giờ, thông tin máy bay, sân bay và hãng bay. Dữ liệu có đủ chiều thời gian, địa điểm, hãng bay, máy bay và điều kiện thời tiết để thiết kế mô hình dữ liệu đa chiều (xem Chương 4).

**Chủ đề phân tích:** hiệu suất đúng giờ của các chuyến bay cất cánh từ New York năm 2013, và các yếu tố liên quan tới trễ và hủy chuyến.

Dự án xây dựng một hệ thống Business Intelligence hoàn chỉnh trên chủ đề này: nạp dữ liệu bằng SSIS, biến đổi và xây dựng kho dữ liệu bằng dbt trên SQL Server, trực quan hóa bằng Power BI, và dùng Generative AI để tóm tắt, giải thích kết quả phân tích.

## 1.2 Mục tiêu phân tích

Hệ thống hướng tới năm mục tiêu. Mỗi mục tiêu gắn với các chỉ số (KPI) được định nghĩa ở Mục 1.5.

| Mã | Mục tiêu                                                                                             | KPI gắn kèm                                                                                                                                                        |
| --- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| M1  | Đo tỷ lệ đúng giờ, tỷ lệ hủy và độ trễ theo thời gian, hãng, sân bay                   | Tỷ lệ đúng giờ, tỷ lệ trễ, tỷ lệ hủy, độ trễ đến (trung bình, trung vị, P95)                                                                       |
| M2  | Tìm sân bay, khung giờ, tháng, điểm đến có rủi ro cao                                        | Các KPI trên theo từng sân bay, giờ, tháng, điểm đến, so với mức chung                                                                                   |
| M3  | Đánh giá mức liên quan của các yếu tố ngoài (thời tiết, tuổi máy bay) tới trễ và hủy | Chênh lệch tỷ lệ trễ cất cánh và tỷ lệ hủy giữa các nhóm thời tiết; chênh lệch tỷ lệ trễ giữa các nhóm tuổi máy bay trong cùng một hãng |
| M4  | So sánh hãng trong cùng điều kiện (cùng sân bay, cùng giờ)                                   | Chênh lệch tỷ lệ trễ giữa các hãng trong cùng sân bay                                                                                                      |
| M5  | Tóm tắt và giải thích tự động bằng AI, dựa trên số liệu đã tính                        | Các KPI ở trên; số trong câu trả lời của AI được đối chiếu với số tính từ kho dữ liệu                                                            |

## 1.3 Đối tượng sử dụng hệ thống

| Mã | Đối tượng                                 | Cần ra quyết định gì                                  | Câu hỏi quan tâm |
| --- | --------------------------------------------- | ---------------------------------------------------------- | ------------------- |
| A   | Điều hành sân bay                         | Sân bay, khung giờ, tháng nào cần tăng nguồn lực   | Q1, Q3, Q4, Q6, Q8  |
| B   | Bộ phận khai thác của hãng bay           | Tuyến, giờ bay, hãng nào kém so với mặt bằng chung | Q1 đến Q8         |
| C   | Công ty du lịch, hành khách doanh nghiệp | Chọn hãng và giờ bay ít rủi ro trễ                  | Q1 đến Q5         |

## 1.4 Câu hỏi nghiệp vụ

Chuỗi liên kết trong báo cáo đi từ chung đến cụ thể: đối tượng cho biết *ai* cần quyết định gì, mục tiêu cho biết nhóm muốn biết điều gì ở mức chung, còn câu hỏi nghiệp vụ là phiên bản cụ thể có thể trả lời bằng một biểu đồ hoặc một truy vấn. Mỗi câu hỏi mang một mã (Q1 đến Q8) để các chương sau (thiết kế kho dữ liệu, dashboard, AI) tham chiếu lại.

| Mã | Câu hỏi nghiệp vụ                                                                                                            | Đối tượng | Mục tiêu |
| --- | -------------------------------------------------------------------------------------------------------------------------------- | ------------- | ---------- |
| Q1  | KPI cả năm và theo tháng là bao nhiêu?                                                                                     | A, B, C       | M1         |
| Q2  | Hãng nào tốt/kém nhất trong cùng một sân bay đi?                                                                        | B, C          | M1, M4     |
| Q3  | Sân bay và khung giờ nào có tỷ lệ trễ/hủy cao?                                                                          | A, B, C       | M1, M2     |
| Q4  | Độ trễ thay đổi thế nào theo giờ trong ngày?                                                                            | A, B, C       | M2         |
| Q5  | Điểm đến nào trễ nhiều?                                                                                                   | B, C          | M2         |
| Q6  | Mưa, tầm nhìn, gió tại sân bay đi liên quan thế nào tới việc cất cánh trễ và hủy chuyến?                       | A, B          | M3         |
| Q7  | Máy bay càng cũ thì có càng hay trễ không? Chỉ so sánh trong từng hãng; dữ liệu tuổi máy bay phủ 82,80% chuyến | B             | M3         |
| Q8  | Những ngày bất thường là ngày nào và có yếu tố gì đi kèm?                                                         | A, B          | M2, M5     |

**[Đề xuất]** Danh sách Q1–Q8 và các ngưỡng ở mục dưới đây là bản đề xuất, chờ nhóm duyệt.

### Ngưỡng và quy tắc dùng chung cho các câu hỏi

Một số câu hỏi cần một con số cụ thể để phân loại dữ liệu hoặc loại bỏ nhóm quá nhỏ. Các số dưới đây được chọn dựa trên dữ liệu, kèm lý do.

| Quy tắc                                         | Dùng ở       | Giá trị                                                                                                                                           | Vì sao chọn                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ------------------------------------------------ | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Số chuyến tối thiểu của một nhóm so sánh | Q2, Q3, Q5, Q7 | 500 chuyến                                                                                                                                         | Nhóm quá ít chuyến thì tỷ lệ dễ lên xuống thất thường do may rủi. Ví dụ, nếu thực tế một hãng đúng giờ 75%, thì nhóm 100 chuyến có thể đo ra khoảng 67% đến 83%, còn nhóm 500 chuyến chỉ đo ra khoảng 71% đến 79%. Chênh lệch giữa các hãng thường lớn hơn mức dao động này (ví dụ ở JFK, hãng tốt nhất và hãng kém nhất cách nhau khoảng 11 điểm), nên từ 500 chuyến là đủ để đưa nhóm vào so sánh |
| Ngày bất thường                              | Q8             | Tỷ lệ hủy từ 10% trở lên, hoặc tỷ lệ đúng giờ dưới 50% (tính theo Mục 1.5, mẫu số là chuyến có `arr_delay` trong ngày đó) | Hủy 10% là hơn gấp 4 lần mức cả năm (2,45%); đúng giờ dưới 50% nghĩa là hơn một nửa số chuyến trễ                                                                                                                                                                                                                                                                                                                                                               |
| Có mưa                                         | Q6             | Lượng mưa lớn hơn 0                                                                                                                            | Giờ có ghi nhận lượng mưa là giờ có mưa; không cần chọn mốc                                                                                                                                                                                                                                                                                                                                                                                                            |
| Tầm nhìn thấp                                 | Q6             | Từ 3 dặm trở xuống                                                                                                                              | Nhóm 5% chuyến có tầm nhìn thấp nhất (cứ 20 chuyến có 1 chuyến)                                                                                                                                                                                                                                                                                                                                                                                                           |
| Gió mạnh                                       | Q6             | Từ 20,7 dặm/giờ trở lên                                                                                                                        | Nhóm gió mạnh nhất, khoảng 6% số chuyến; không tính một giá trị đo bị lỗi                                                                                                                                                                                                                                                                                                                                                                                             |
| Nhóm tuổi máy bay                             | Q7             | Mới: dưới 5 tuổi. Trung bình: 5 đến 14 tuổi. Cũ: từ 15 tuổi                                                                              | Khoảng 1/4 số chuyến dùng máy bay từ 15 tuổi trở lên, nên đây là nhóm cũ nhất                                                                                                                                                                                                                                                                                                                                                                                        |

**Lưu ý cho Q3 và Q4.** "Khung giờ" là giờ cất cánh theo lịch (từ 0 đến 23). Buổi trong ngày (đêm, sáng, chiều, tối) chỉ là mức tổng hợp của giờ trong hierarchy ở Chương 4. Ngưỡng 500 chuyến áp dụng ở mức giờ.

**Lưu ý cho Q6.** Thời tiết chỉ được đo tại sân bay *đi*. Độ trễ khi đến còn phụ thuộc thời tiết tại sân bay đến, mà dữ liệu không có. Vì vậy Q6 so thời tiết với **độ trễ cất cánh và tỷ lệ hủy**, không dùng độ trễ khi đến. Kết quả chỉ cho thấy mối liên hệ, không kết luận nguyên nhân.

**Lưu ý cho Q7.** Với quy tắc 500 chuyến mỗi nhóm, chỉ 4 hãng (DL, UA, US, WN) có đủ cả nhóm máy bay mới và nhóm máy bay cũ, nên câu trả lời của Q7 chỉ áp dụng cho 4 hãng này. Ngưỡng 500 chỉ quyết định nhóm có được đưa vào so sánh hay không; kết luận phụ thuộc cỡ nhóm thật. Vì vậy khi báo cáo Q7 phải kèm số chuyến của mỗi nhóm và khoảng tin cậy 95% của chênh lệch. Kiểm tra sơ bộ (chưa phải kết quả chính thức, sẽ tính lại từ kho dữ liệu): DL có nhóm mới 824 chuyến, nhóm cũ 23.731 chuyến, chênh lệch tỷ lệ trễ 3,5 điểm, khoảng tin cậy 95% từ 0,9 đến 6,1; WN chênh lệch 3,0 điểm, khoảng từ −0,1 đến 6,1, chứa số 0 nên chưa phân biệt được với không có chênh lệch. Kết luận cuối cùng có thể là "không thấy liên quan rõ", và đó vẫn là một câu trả lời hợp lệ.

## 1.5 Định nghĩa KPI

### Bốn trạng thái của một chuyến bay

Mỗi chuyến bay thuộc đúng một trong bốn trạng thái. Ngưỡng 15 phút để phân biệt trễ và đúng giờ là quy ước thường dùng cho tỷ lệ đúng giờ của chuyến bay, đo theo độ trễ khi đến (`arr_delay`). **[CẦN BỔ SUNG: trích nguồn cho ngưỡng 15 phút]**

| Trạng thái                                                           | Quy tắc                                   | Số chuyến | Tỷ lệ trên tổng |
| ---------------------------------------------------------------------- | ------------------------------------------ | ----------: | ------------------: |
| Đúng giờ (`on_time`)                                              | `arr_delay` < 15 phút                   |     247.246 |              73,42% |
| Trễ (`late`)                                                        | `arr_delay` ≥ 15 phút                  |      80.100 |              23,78% |
| Cất cánh nhưng không có dữ liệu đến (`departed_no_arrival`) | có `dep_time`, `arr_delay` bị thiếu |       1.175 |               0,35% |
| Hủy (`cancelled`)                                                   | `dep_time` bị thiếu                    |       8.255 |               2,45% |

*Tổng 336.776 chuyến, tính từ tệp CSV.*

Dữ liệu không có cột nào ghi trực tiếp việc hủy chuyến; một chuyến được coi là bị hủy khi `dep_time` bị thiếu. Cả 8.255 chuyến này đều thiếu luôn `dep_delay`, `arr_time`, `arr_delay` và `air_time`, nên cách hiểu này hợp lý, nhưng vẫn là một giả định của phân tích. Nhóm *không có dữ liệu đến* đã cất cánh nhưng không có độ trễ khi đến; dữ liệu không có cột nào xác nhận nguyên nhân, nên báo cáo gọi nhóm này là "không có dữ liệu đến" và không suy ra là chuyến bị chuyển hướng. Đây là một giả định của phân tích (xem thêm Chương 11).

### Các KPI chính

| KPI                          | Công thức                                                                                                                                             | Mẫu số                          | Giá trị cả năm |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | -----------------: |
| Tỷ lệ đúng giờ          | Số chuyến đúng giờ chia cho số chuyến có `arr_delay`                                                                                          | 327.346 chuyến có `arr_delay` |             75,53% |
| Tỷ lệ trễ                 | Số chuyến trễ chia cho số chuyến có `arr_delay`                                                                                                 | 327.346 chuyến có `arr_delay` |             24,47% |
| Tỷ lệ hủy                 | Số chuyến hủy chia cho tổng số chuyến                                                                                                             | 336.776 chuyến                   |              2,45% |
| Tỷ lệ trễ cất cánh      | Số chuyến có `dep_delay` ≥ 15 phút chia cho số chuyến đã cất cánh (có `dep_delay`); dùng để so với thời tiết ở sân bay đi (Q6) | 328.521 chuyến đã cất cánh   |             22,19% |
| Độ trễ đến, trung bình | Trung bình `arr_delay` (phút)                                                                                                                       | 327.346 chuyến có `arr_delay` |         6,90 phút |
| Độ trễ đến, trung vị   | Trung vị `arr_delay` (phút)                                                                                                                         | như trên                        |          −5 phút |
| Độ trễ đến, P95         | Phân vị 95 (P95) của `arr_delay`: 95% chuyến có độ trễ thấp hơn mức này, tức cứ 20 chuyến thì có 1 chuyến trễ hơn mức này       | như trên                        |           91 phút |

*Giá trị cả năm tính từ tệp CSV.*

Mẫu số của tỷ lệ đúng giờ và tỷ lệ trễ là các chuyến có độ trễ khi đến, vì chuyến bị hủy và chuyến không có dữ liệu đến không thể xếp là đúng giờ hay trễ. Nếu chia cho tất cả 336.776 chuyến thì tỷ lệ đúng giờ là 73,42%; tỷ lệ hủy được báo cáo riêng nên không mất thông tin về chuyến hủy.

Phân bố độ trễ lệch phải rất mạnh: trung bình 6,90 phút nhưng trung vị là −5 phút (hơn một nửa số chuyến đến sớm), vì một số ít chuyến trễ hàng giờ kéo trung bình lên. Vì vậy KPI về độ trễ luôn báo cáo kèm trung vị và P95, không chỉ trung bình.

**Vì sao dùng P95?** Trung bình (6,90 phút) bị vài chuyến trễ cực lớn kéo lên, còn trung vị (−5 phút) chỉ cho biết chuyến ở giữa nên che mất phần đuôi xấu. P95 cho biết mức trễ mà cứ 20 chuyến có 1 chuyến vượt quá (91 phút), phản ánh trải nghiệm khi gặp chuyến xấu mà không bị chi phối bởi vài giá trị cực đoan (P99 là 190 phút, lớn nhất là 1.272 phút). Con số 95 là quy ước phổ biến để mô tả phần đuôi, không phải kết quả suy ra từ dữ liệu; nếu cần có thể thay bằng P90 hoặc P99. Các giá trị cả năm ở trên tính trực tiếp từ tệp CSV và sẽ được đối chiếu với số liệu trong kho dữ liệu và Power BI.

## 1.6 Phạm vi và kết quả hướng đến

**Phạm vi dữ liệu.**

- Chỉ có các chuyến *cất cánh* từ ba sân bay New York (EWR, JFK, LGA) trong năm 2013; không có chuyến đến New York.
- Dữ liệu không có cột nguyên nhân trễ (hãng, thời tiết, kiểm soát không lưu…). Phân tích các yếu tố đi kèm trễ chỉ là gián tiếp, so sánh giữa các nhóm; báo cáo không kết luận quan hệ nhân quả.

**Công nghệ sử dụng.** SSIS (nạp dữ liệu vào vùng staging), SQL Server (staging, kho dữ liệu, metadata), dbt (biến đổi dữ liệu, kiểm thử chất lượng, tài liệu mô hình), Power BI (semantic model và dashboard), Google Gemini API (tóm tắt và giải thích bằng AI).

**Kết quả hướng đến.** Một hệ thống chạy lại được từ đầu đến cuối, gồm: pipeline nạp dữ liệu với Full Load và Incremental Load; các mô hình dbt kèm kiểm thử và tài liệu; kho dữ liệu theo star schema; semantic model và hai trang dashboard (tổng quan và chẩn đoán); chức năng AI tóm tắt, giải thích và hỏi đáp dựa trên số liệu đã tính.

---

# Chương 2. Tổng quan dữ liệu

## 2.1 Nguồn dữ liệu

|                       |                                                                                                                                   |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Tên bộ dữ liệu    | NYC Flights 2013                                                                                                                  |
| Tác giả đăng tải | `aephidayatuloh`                                                                                                                |
| Đường dẫn         | [https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013](https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013) |
| Giấy phép           | "Unknown" (chưa được xác định trên Kaggle)                                                                                |
| Cập nhật lần cuối | 15/05/2019                                                                                                                        |

*Thông tin nguồn dữ liệu [1].*

**[CẦN BỔ SUNG: mở trang Kaggle xác nhận lại tác giả, giấy phép và mô tả; các thông tin trên lấy từ metadata của Kaggle API]**

Năm tệp CSV được lưu trong thư mục `data/` và dùng nguyên trạng, không chỉnh sửa. Mọi xử lý đều ghi kết quả ra nơi khác.

## 2.2 Thống kê dữ liệu nguồn

**Profiling** là việc chạy thống kê trên dữ liệu thô để biết dữ liệu có gì, thiếu gì và sai ở đâu trước khi xây dựng pipeline. Nhóm viết một script Python (pandas) đọc các tệp CSV, coi chuỗi `NA` là ô không có dữ liệu, và tính các số liệu thống kê trong chương này. Không có số liệu nào được ước lượng.

| Tệp                 | Nội dung                                    | Số dòng | Số cột | Dòng trùng |
| -------------------- | -------------------------------------------- | --------: | -------: | -----------: |
| `nyc_flights.csv`  | Mỗi dòng là một chuyến bay              |   336.776 |       19 |            0 |
| `nyc_weather.csv`  | Thời tiết một giờ tại một sân bay đi |    26.115 |       15 |            0 |
| `nyc_planes.csv`   | Mỗi dòng là một máy bay                 |     3.322 |        9 |            0 |
| `nyc_airports.csv` | Mỗi dòng là một sân bay                 |     1.458 |        8 |            0 |
| `nyc_airlines.csv` | Mỗi dòng là một hãng bay                |        16 |        2 |            0 |

*Quy mô năm tệp dữ liệu ("dòng trùng" là hai dòng giống nhau ở mọi cột).*

Các tệp không có dòng trùng, không có ký tự ngoài ASCII và không có dấu ngoặc kép, nên có thể đọc bằng cấu hình đơn giản. Chữ `NA` được ghi cho ô thiếu; không tệp nào có ô rỗng thật sự. Các cột có giá trị thiếu đáng chú ý:

| Tệp    | Cột                        | Số dòng thiếu | Tỷ lệ | Ý nghĩa                                                                |
| ------- | --------------------------- | ---------------: | ------: | ------------------------------------------------------------------------ |
| flights | `dep_time`                |            8.255 |   2,45% | Chuyến bị hủy (suy ra từ việc thiếu giờ cất cánh, xem Mục 1.5) |
| flights | `arr_time`                |            8.713 |   2,59% | Hủy hoặc không có giờ đến                                         |
| flights | `arr_delay`, `air_time` |            9.430 |   2,80% | Hủy, hoặc đã cất cánh nhưng không có dữ liệu đến            |
| flights | `tailnum`                 |            2.512 |   0,75% | Thiếu số đăng ký máy bay                                           |
| weather | `wind_gust`               |           20.778 |  79,56% | Gió giật, thiếu phần lớn                                            |
| weather | `pressure`                |            2.729 |  10,45% | Áp suất                                                                |
| weather | `wind_dir`                |              460 |   1,76% | Hướng gió                                                             |
| planes  | `year`                    |               70 |   2,11% | Năm sản xuất máy bay                                                 |
| planes  | `speed`                   |            3.299 |  99,31% | Tốc độ, gần như rỗng                                               |

Các tệp airports và airlines không có giá trị thiếu. Phạm vi thời gian: tệp flights từ tháng 1 đến tháng 12 năm 2013; tệp weather từ 06:00 ngày 01/01/2013 đến 23:00 ngày 30/12/2013 (giờ UTC); năm sản xuất máy bay từ 1956 đến 2013.

## 2.3 Mô tả các tệp dữ liệu

Đơn vị các cột lấy theo tài liệu gốc của bộ dữ liệu *nycflights13*; ví dụ lấy từ dòng thật trong tệp.

### Tệp flights

| Cột                         | Ý nghĩa                                                                     | Đơn vị    | Ví dụ                  |
| ---------------------------- | ----------------------------------------------------------------------------- | ------------ | ------------------------ |
| `year`, `month`, `day` | Ngày cất cánh theo lịch (giờ New York)                                   | —           | 2013, 1, 1               |
| `dep_time`                 | Giờ cất cánh thực tế, giờ New York, dạng HHMM (giờ-phút viết liền) | HHMM         | `517` = 5:17 sáng     |
| `sched_dep_time`           | Giờ cất cánh theo lịch, giờ New York                                     | HHMM         | `515` = 5:15 sáng     |
| `dep_delay`                | Độ trễ cất cánh = thực tế − lịch; số âm là cất cánh sớm        | phút        | 2                        |
| `arr_time`                 | Giờ đến thực tế, **giờ địa phương của sân bay đến**       | HHMM         | `830` = 8:30 sáng     |
| `sched_arr_time`           | Giờ đến theo lịch, giờ địa phương sân bay đến                     | HHMM         | `819`                  |
| `arr_delay`                | Độ trễ khi đến; số âm là đến sớm                                   | phút        | 11                       |
| `carrier`                  | Mã hãng bay (2 ký tự)                                                     | —           | `UA`                   |
| `flight`                   | Số hiệu chuyến                                                             | —           | 1545                     |
| `tailnum`                  | Số đăng ký máy bay (số đuôi), dùng để nối với planes             | —           | `N14228`               |
| `origin`, `dest`         | Sân bay đi, sân bay đến (mã FAA)                                        | —           | `EWR`, `IAH`         |
| `air_time`                 | Thời gian bay trên không                                                   | phút        | 227                      |
| `distance`                 | Khoảng cách giữa hai sân bay                                              | dặm         | 1400                     |
| `hour`, `minute`         | Giờ và phút của `sched_dep_time`, tách riêng                          | —           | 5, 15                    |
| `time_hour`                | Giờ cất cánh theo lịch, làm tròn xuống đầu giờ, **theo UTC**  | thời điểm | `2013-01-01T10:00:00Z` |

### Tệp weather

Mỗi dòng là thời tiết một giờ tại một trong ba sân bay đi. Các cột gồm `origin`, các cột giờ đo theo giờ New York (`year`, `month`, `day`, `hour`), `time_hour` (giờ đo theo UTC, dùng để nối với flights) và các chỉ số thời tiết:

| Cột                          | Ý nghĩa                            | Đơn vị     | Ví dụ      |
| ----------------------------- | ------------------------------------ | ------------- | ------------ |
| `temp`, `dewp`            | Nhiệt độ, điểm sương          | độ F        | 39,02; 26,06 |
| `humid`                     | Độ ẩm tương đối               | %             | 59,37        |
| `wind_dir`                  | Hướng gió                         | độ (0–360) | 270          |
| `wind_speed`, `wind_gust` | Tốc độ gió, tốc độ gió giật | dặm/giờ     | 10,36        |
| `precip`                    | Lượng mưa                         | inch          | 0            |
| `pressure`                  | Áp suất mực nước biển          | millibar      | 1012         |
| `visib`                     | Tầm nhìn                           | dặm          | 10           |

### Các tệp planes, airports, airlines

- **planes:** `tailnum` (số đăng ký), `year` (**năm sản xuất** máy bay, không phải năm chuyến bay), `type`, `manufacturer`, `model`, `engines` (số động cơ), `seats` (số ghế), `speed`, `engine` (loại động cơ). Ví dụ: `N10156`, 2004, EMBRAER, EMB-145XR, 2 động cơ, 55 ghế.
- **airports:** `faa` (mã sân bay), `name`, `lat`, `lon` (vĩ độ, kinh độ), `alt` (độ cao), `tz` (múi giờ so với UTC), `dst` (mã giờ mùa hè), `tzone` (tên múi giờ). Ví dụ: `04G`, Lansdowne Airport, `America/New_York`.
- **airlines:** `carrier` (mã hãng) và `name` (tên hãng). Ví dụ: `9E`, Endeavor Air Inc.

## 2.4 Quan hệ dữ liệu và lưu ý thiết kế

### Quan hệ giữa các tệp

Tệp flights là trung tâm, nối với bốn tệp còn lại bằng các cột sau.

```mermaid
flowchart TB
  flights["flights<br/>336.776 dòng"]
  airlines["airlines<br/>16 dòng"]
  planes["planes<br/>3.322 dòng"]
  airports["airports<br/>1.458 dòng"]
  weather["weather<br/>26.115 dòng"]
  flights ---|carrier| airlines
  flights ---|tailnum| planes
  flights ---|"origin, dest nối với faa"| airports
  flights ---|"(origin, time_hour)"| weather
```

*Quan hệ giữa năm tệp dữ liệu nguồn.*

**Khóa định danh của flights.** Bộ bảy cột (`year`, `month`, `day`, `carrier`, `flight`, `origin`, `sched_dep_time`) không có dòng trùng nào trong 336.776 dòng, nên xác định duy nhất một chuyến bay. Nếu bỏ sân bay đi và giờ cất cánh theo lịch, có 48 dòng trùng (24 cặp): mỗi cặp là cùng một hãng và số hiệu chuyến nhưng bay từ hai sân bay đi khác nhau, ở hai giờ khác nhau.

**Số chuyến theo tháng** khá đều, từ 24.951 chuyến (tháng 2) đến 29.425 chuyến (tháng 7), nên phù hợp để mô phỏng nạp dữ liệu tăng dần theo tháng (Chương 5).

### Các vấn đề dữ liệu và cách xử lý

| Vấn đề                                                        | Số liệu                                                                                                                                                                                 | Cách xử lý dự kiến                                                                                                                                    |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Ô thiếu ghi bằng chữ `NA`                                  | Không có ô rỗng thật sự trong năm tệp                                                                                                                                             | Đổi `NA` thành NULL khi nạp vào staging, nếu không cột số sẽ lỗi chuyển kiểu                                                                |
| Giờ dạng HHMM, có giá trị `2400`                          | 29 giá trị `dep_time` và 150 giá trị `arr_time` bằng 2400                                                                                                                       | Giữ nguyên số nguyên ở staging và ở bảng fact; chỉ khi cần đổi sang thời điểm mới đổi 2400 thành 00:00 của ngày hôm sau                                                                               |
| `arr_time` là giờ địa phương nơi đến                  | Khoảng cách `arr_time` − `dep_time` − `air_time` lệch khoảng 60 phút mỗi múi giờ; 10.633 chuyến (3,24%) có `arr_time` nhỏ hơn `dep_time`                          | Muốn có thời điểm đến chính xác phải dùng múi giờ sân bay đến; dùng `dep_delay`, `arr_delay` có sẵn, không tự tính lại từ giờ |
| `dep_delay` với chuyến qua nửa đêm                        | 1.207 chuyến (0,37%) chỉ khớp `dep_time` − `sched_dep_time` khi cộng hoặc trừ 24 giờ                                                                                          | Dùng `dep_delay` có sẵn                                                                                                                               |
| `time_hour` là UTC, `year/month/day/hour` là giờ New York | Ngày theo UTC khác ngày New York ở 38.444 chuyến (11,42%); tháng khác ở 1.218 chuyến; năm khác ở 88 chuyến                                                                   | Chia batch và đặt watermark theo giờ New York; nối weather theo (`origin`, `time_hour`)                                                           |
| weather trùng khóa theo giờ New York                          | 6 dòng trùng, đều lúc 1:00 sáng ngày 3/11/2013 (giờ bị lặp khi New York đổi từ giờ mùa hè về giờ thường)                                                              | Chỉ nối theo `time_hour` (UTC), không nối theo giờ New York                                                                                         |
| Trùng tên cột `year` giữa flights và planes               | `planes.year` là năm sản xuất máy bay                                                                                                                                              | Đổi tên thành `manufacture_year` ở staging                                                                                                          |
| `tailnum` không ghép được planes                          | 50.094 chuyến (14,87%), 721 số đăng ký khác nhau; thêm 2.512 chuyến (0,75%) có `tailnum` bị thiếu. Thiếu tập trung ở hãng MQ (96,20% chuyến của hãng) và AA (68,67%) | Left join, dùng thành viên "Unknown", vẫn giữ `tailnum` ở bảng fact; phân tích tuổi máy bay chỉ trong phạm vi từng hãng                   |
| Máy bay thiếu năm sản xuất                                  | 70 máy bay trong planes không có năm sản xuất, ứng với 5.306 chuyến                                                                                                              | Tuổi máy bay là NULL; các chuyến này bị loại khỏi phân tích tuổi (Mục 4.3.6)                                                                  |
| Tên hãng sản xuất máy bay không thống nhất               | 16 trong 127 mẫu máy bay có nhiều hơn một tên hãng sản xuất; 11 trường hợp là cùng một hãng viết khác nhau ("AIRBUS" và "AIRBUS INDUSTRIE")                           | Chuẩn hóa "AIRBUS INDUSTRIE" thành "AIRBUS" ở dbt; 5 mẫu còn lại giữ nguyên (Mục 4.3.6)                                                          |
| `dest` không có trong airports                               | 7.602 chuyến (2,26%), 4 mã: BQN, PSE, SJU, STT                                                                                                                                          | Như trên, vẫn giữ mã điểm đến ở bảng fact                                                                                                       |
| Chuyến không ghép được weather                             | 1.556 chuyến (0,46%): 932 chuyến sau giờ weather cuối cùng, 624 chuyến rơi vào giờ thiếu giữa năm                                                                             | Left join, để NULL                                                                                                                                       |
| Giá trị bất thường của `wind_speed`                      | 1 dòng bằng 1.048,36 dặm/giờ (EWR, 12/02/2013); giá trị lớn kế tiếp là 42,58                                                                                                    | Từ chối dòng ở dbt (quy tắc kiểm tra) và ghi vào bảng dòng bị từ chối; không chuyến bay nào bị ảnh hưởng vì không có chuyến cất cánh lúc 3 giờ sáng                                                                                                              |
| Cột gần như rỗng                                             | `wind_gust` thiếu 79,56%; `planes.speed` thiếu 99,31%                                                                                                                               | Không đưa vào mô hình phân tích                                                                                                                    |

**Về thời tiết.** Mỗi sân bay có 8.760 giờ trong năm 2013 (giờ New York) nhưng bảng weather chỉ có 8.703 giờ (EWR) và 8.706 giờ (JFK, LGA), tức thiếu 57, 54 và 54 giờ. Phần lớn là 29 giờ cuối năm; còn lại thiếu rải rác, đoạn liên tiếp dài nhất là 5 giờ. Các cột `precip`, `visib`, `wind_speed`, `temp` gần như đầy đủ nên phù hợp cho phân tích; riêng `pressure` thiếu 10,45% nên khi dùng phải ghi rõ độ phủ.

---

# Chương 3. Kiến trúc hệ thống

## 3.1 Thành phần của hệ thống

| Công cụ         | Vai trò                                                                                                                                                                                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| SSIS              | Đọc năm tệp CSV, kiểm tra cấu trúc và chất lượng cơ bản, nạp vào vùng staging (Full Load và Incremental Load), ghi trạng thái chạy, số dòng, lỗi                                                                                                           |
| SQL Server        | Lưu vùng staging, kho dữ liệu và metadata                                                                                                                                                                                                                                    |
| dbt               | Biến đổi dữ liệu từ staging sang kho dữ liệu: làm sạch, chuẩn hóa, tích hợp, dựng bảng fact và dimension; kiểm thử chất lượng bằng dbt tests; tạo tài liệu mô hình bằng dbt docs. Mọi bảng của kho dữ liệu đều được nạp qua mô hình dbt |
| Power BI          | Semantic model (quan hệ, hierarchy, measure DAX) và hai trang dashboard                                                                                                                                                                                                         |
| Python (pandas)   | Profiling và phân tích khám phá dữ liệu; thành phần AI                                                                                                                                                                                                                   |
| Google Gemini API | Mô hình ngôn ngữ lớn (dùng gói miễn phí): tóm tắt KPI, giải thích biến động, trả lời câu hỏi. Nhà cung cấp và tên model đặt qua biến môi trường để dễ đổi; khóa API để trong tệp `.env`, không đưa lên git                           |

Đề bài chỉ định Mage.ai cho phần nạp dữ liệu; nhóm dùng SSIS với sự đồng ý của giảng viên.

## 3.2 Kiến trúc tổng thể, luồng dữ liệu và tổ chức cơ sở dữ liệu

```mermaid
flowchart LR
  csv["5 tệp CSV<br/>(Kaggle)"] -->|1| ssis["SSIS"]
  ssis -->|1| stg["Schema staging"]
  stg -->|2| dbt["dbt"]
  dbt -->|2| dw["Schema dw"]
  dw -->|3| bi["Power BI"]
  dw -->|4| ai["Python + Gemini API"]
  ssis -.->|5| meta["Schema meta"]
  dbt -.->|5| meta
```

*Kiến trúc tổng thể. Nét liền là luồng dữ liệu; nét đứt là luồng ghi nhật ký chạy. Số trên các đường nối là số thứ tự bước bên dưới.*

Luồng xử lý gồm các bước:

1. **Nạp dữ liệu (SSIS):** đọc các tệp CSV, đổi chữ `NA` thành giá trị rỗng (NULL), ép kiểu, kiểm tra chất lượng cơ bản và ghi vào schema `staging`. Khi nạp tăng dần, SSIS chọn các tháng cần xử lý cho flights và weather theo giờ New York, đồng thời đồng bộ airlines, airports và planes theo khóa.
2. **Biến đổi (dbt):** đọc `staging`, làm sạch, tích hợp và dựng các bảng dimension, fact trong schema `dw`; chạy dbt tests để kiểm tra chất lượng dữ liệu.
3. **Phân tích (Power BI):** kết nối schema `dw`, xây dựng semantic model và dashboard.
4. **AI (Python + Gemini):** đọc các KPI đã tính từ `dw`, đưa vào mô hình ngôn ngữ để tóm tắt và giải thích.
5. **Nhật ký (`meta`):** SSIS và dbt đều ghi mỗi lần chạy vào schema `meta`: chạy gì, lúc nào, kết quả, bao nhiêu dòng, lỗi gì (thiết kế ở Chương 5).

Hệ thống đi thẳng từ staging sang kho dữ liệu, không có vùng chuẩn hóa trung gian (NDS), đúng theo yêu cầu của đề. Nguyên tắc xuyên suốt: mọi con số trong báo cáo và trong câu trả lời của AI đều đến từ code hoặc truy vấn, không ước lượng; AI chỉ nhận các số đã tính sẵn. Chỉ số (KPI) hiển thị trong Power BI được viết bằng DAX, còn chỉ số đưa cho AI được tính bằng truy vấn SQL trên `dw`; cả hai dùng chung định nghĩa ở Mục 1.5 và được đối chiếu để khớp nhau.

Tất cả nằm trong một database SQL Server, chia thành ba schema:

| Schema      | Nội dung                                                                                                                                                                                                                  | Do ai ghi    |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ |
| `staging` | Bản sao dữ liệu nguồn sau khi đổi `NA` thành NULL và ép kiểu; chưa biến đổi nghiệp vụ                                                                                                                    | SSIS         |
| `dw`      | Kho dữ liệu đa chiều (DDS, Dimensional Data Store): các bảng dimension và fact                                                                                                                                      | dbt          |
| `meta`    | Metadata và audit: cấu trúc các bảng, ánh xạ nguồn đến đích, quy trình ETL, quy tắc chất lượng, nhật ký chạy | SSIS và dbt |

---

# Chương 4. Thiết kế Data Warehouse

Chương này trình bày thiết kế kho dữ liệu đa chiều theo yêu cầu 3.3 của đề, đi qua bốn bước: (1) xác định quy trình nghiệp vụ, (2) xác định grain của bảng fact, (3) xác định các bảng dimension, (4) xác định bảng fact và measures. Sau đó là loại bảng fact, lược đồ star schema và kiểm chứng thiết kế bằng các câu hỏi nghiệp vụ ở Chương 1. Kho dữ liệu nằm trong schema `dw` (DDS, Dimensional Data Store) trên SQL Server.

## 4.1 Xác định quy trình nghiệp vụ

### Quy trình được phân tích

Quy trình nghiệp vụ là **khai thác chuyến bay** (flight operations). Một chuyến bay được xếp lịch cất cánh từ một trong ba sân bay New York (EWR, JFK, LGA) vào một giờ nhất định trong năm 2013. Sau đó chuyến bay rơi vào một trong ba tình huống:

1. bị hủy, không cất cánh;
2. cất cánh và đến nơi, có ghi nhận độ trễ khi đến (đến đúng giờ hoặc trễ);
3. cất cánh nhưng không có dữ liệu đến.

Sự kiện này được ghi trong tệp flights, mỗi dòng là một chuyến. Các tệp airlines, planes, airports và weather cung cấp bối cảnh cho sự kiện, và bản thân chúng không sinh ra sự kiện nào cần đo. Định nghĩa bốn trạng thái ở Mục 1.5 là kết quả của quy trình này.

### Quy trình trả lời những câu hỏi nào

Mỗi chiều phân tích trả lời một câu hỏi về sự kiện "chuyến bay":

| Câu hỏi                | Trả lời bằng                                     | Dimension                              |
| ------------------------ | --------------------------------------------------- | -------------------------------------- |
| Khi nào?                | Ngày, giờ cất cánh theo lịch                   | `dim_date`, `dim_time_of_day`      |
| Của ai?                 | Hãng bay                                           | `dim_airline`                        |
| Bằng gì?               | Máy bay                                            | `dim_plane`                          |
| Ở đâu?                | Sân bay đi, sân bay đến                        | `dim_airport` (hai vai)              |
| Trong điều kiện nào? | Thời tiết tại sân bay đi, tại giờ cất cánh | `dim_weather`                        |
| Kết quả ra sao?        | Trạng thái chuyến và các chỉ số trễ         | `dim_flight_status` và các measure |

### Vì sao một quy trình và một bảng fact

Mình đã cân nhắc ba phương án:

| Phương án                                        | Ưu điểm                                                                                       | Nhược điểm                                                                                                                                                                                                       | Kết luận                   |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| Một fact, mỗi dòng là một chuyến bay          | Cất cánh và đến nằm trên cùng một dòng; mọi câu hỏi Q1–Q8 trả lời từ một bảng | Không có                                                                                                                                                                                                           | **Chọn**              |
| Hai fact: sự kiện cất cánh và sự kiện đến  | Mỗi fact có grain riêng                                                                       | Số dòng nhân đôi; chuyến hủy không có sự kiện đến nên phải ghép lại mới tính được tỷ lệ đúng giờ và tỷ lệ hủy trên cùng mẫu số                                                    | Loại                        |
| Thêm fact thời tiết theo giờ (`fact_weather`) | Phân tích thời tiết độc lập với chuyến bay                                              | Thời tiết chỉ được dùng làm bối cảnh cho chuyến bay (Q6, Q8), không có câu hỏi nào cần phân tích riêng; thêm một fact làm mô hình phức tạp hơn mà không trả lời thêm câu hỏi nào | Loại |

## 4.2 Xác định grain

### Phát biểu grain

**Một dòng của `fact_flight` là một chuyến bay được xếp lịch cất cánh**, xác định bởi bộ bảy cột `year`, `month`, `day`, `carrier`, `flight`, `origin`, `sched_dep_time` (ngày, hãng, số hiệu chuyến, sân bay đi, giờ cất cánh theo lịch).

Đây là mức chi tiết nhỏ nhất có trong dữ liệu. Chọn grain nguyên tử như vậy để giữ khả năng đi sâu từ dashboard tổng quan xuống từng chuyến (drill-down, drill-through theo yêu cầu 3.4), và để tính được trung vị, P95 của độ trễ, vì các giá trị này không thể tính từ số liệu đã tổng hợp.

### Ví dụ

Ba dòng lấy từ ngày 01/01/2013 minh họa ba trạng thái. Mỗi dòng tương ứng đúng một dòng của `fact_flight`:

| Chuyến                | Cất cánh theo lịch | Kết quả                                           | `dep_delay_min` | `arr_delay_min` | `air_time_min` | Trạng thái                |
| ---------------------- | --------------------- | --------------------------------------------------- | ----------------: | ----------------: | ---------------: | --------------------------- |
| UA 1545, EWR đến IAH | 05:15                 | Cất cánh trễ 2 phút, đến trễ 11 phút        |                 2 |                11 |              227 | Đúng giờ (11 < 15 phút) |
| EV 4308, EWR đến RDU | 16:30                 | Bị hủy                                            |              NULL |              NULL |             NULL | Hủy                        |
| MQ 4525, LGA đến XNA | 15:30                 | Cất cánh sớm 5 phút, không có dữ liệu đến |               −5 |              NULL |             NULL | Không có dữ liệu đến  |

Chuyến bị hủy vẫn có một dòng ở bảng fact. Không loại bỏ chúng vì tỷ lệ hủy cần chúng, và loại bỏ sẽ làm sai mẫu số của các KPI.

### Kiểm tra grain

Bộ bảy cột không có dòng trùng nào trong 336.776 dòng của tệp flights (Mục 2.4), nên số dòng kỳ vọng của bảng fact là 336.776. Sau khi nạp vào staging, truy vấn sau phải trả về 0 dòng:

```sql
SELECT year, month, day, carrier, flight, origin, sched_dep_time,
       COUNT(*) AS n
FROM staging.flights          -- tên bảng staging sẽ chốt ở Chương 5
GROUP BY year, month, day, carrier, flight, origin, sched_dep_time
HAVING COUNT(*) > 1;
```

### Vì sao không chọn grain khác

| Mức grain                     | Số dòng | Q1  | Q2     | Q3         | Q4     | Q5     | Q6     | Q7     | Q8         | Trung vị, P95 |
| ------------------------------ | --------: | --- | ------ | ---------- | ------ | ------ | ------ | ------ | ---------- | -------------- |
| Một chuyến bay (chọn)       |   336.776 | Có | Có    | Có        | Có    | Có    | Có    | Có    | Có        | Có            |
| Ngày × hãng × sân bay đi |    11.864 | Có | Có    | Một phần | Không | Không | Không | Không | Một phần | Không         |
| Ngày × sân bay đi × giờ  |    19.486 | Có | Không | Có        | Có    | Không | Có    | Không | Có        | Không         |

Hai grain tổng hợp nhỏ gọn hơn nhưng mất ít nhất một chiều mà các câu hỏi cần: hãng, điểm đến, máy bay hoặc giờ. "Một phần" nghĩa là chỉ trả lời được một nửa câu hỏi (Q3 có sân bay nhưng không có giờ, Q8 có theo ngày nhưng không có thời tiết theo giờ). Cả hai cũng không tính được trung vị và P95 của độ trễ.

## 4.3 Xác định các bảng dimension

### 4.3.1 Danh sách dimension

| Bảng                 | Một dòng là                   | Nguồn                                             | Khóa tự nhiên            |        Số dòng |
| --------------------- | -------------------------------- | -------------------------------------------------- | --------------------------- | ---------------: |
| `dim_date`          | Một ngày (giờ New York)       | Tạo từ `year`, `month`, `day` của flights | Ngày                       |              365 |
| `dim_time_of_day`   | Một giờ trong ngày            | Tạo cố định                                    | Giờ (0–23)                |               24 |
| `dim_airline`       | Một hãng bay                   | airlines                                           | `carrier`                 |               16 |
| `dim_airport`       | Một sân bay                    | airports, chỉ lấy sân bay có trong flights     | `faa`                     |    103 + Unknown |
| `dim_plane`         | Một máy bay                    | planes                                             | `tailnum`                 |  3.322 + Unknown |
| `dim_weather`       | Một sân bay đi tại một giờ | weather                                            | (`origin`, `time_hour`) | 26.114 + Unknown |
| `dim_flight_status` | Một trạng thái chuyến bay    | Tạo cố định theo Mục 1.5                      | Mã trạng thái            |                4 |

**Quy ước chung cho mọi dimension.**

- Mỗi dimension có một khóa thay thế (surrogate key) dạng số nguyên, tên kết thúc bằng `_key`, và giữ lại khóa tự nhiên (mã của hệ thống nguồn) làm một cột. Khóa thay thế giúp liên kết nhanh và không phụ thuộc vào việc mã nguồn có đổi hay không. Khóa của dimension (trừ `dim_date` dùng dạng yyyymmdd và `dim_time_of_day` dùng chính giờ) là số nguyên sinh bằng `ROW_NUMBER` theo khóa tự nhiên; vì vậy nếu danh sách thành viên của một dimension thay đổi thì phải nạp lại toàn bộ bảng fact (full refresh), nếu không các khóa ngoại cũ sẽ trỏ sai. Dữ liệu là bản chụp tĩnh nên điều này không xảy ra trong dự án.
- Thành viên "Unknown" có khóa −1 (xem Mục 4.3.10).
- Dimension nạp đầy đủ mỗi lần chạy (kích thước nhỏ, tối đa 26.115 dòng); chỉ bảng fact nạp tăng dần theo tháng.

### 4.3.2 `dim_date`

| Thuộc tính                                     | Ý nghĩa                                       |
| ------------------------------------------------ | ----------------------------------------------- |
| `date_key`                                     | Khóa dạng yyyymmdd, ví dụ 20130101          |
| `full_date`                                    | Ngày đầy đủ (giờ New York)                |
| `year`, `quarter`, `month`, `month_name` | Năm, quý, tháng, tên tháng                 |
| `day_of_month`, `day_of_week`, `day_name`  | Ngày trong tháng, thứ trong tuần, tên thứ |
| `is_weekend`, `week_of_year`                 | Cờ cuối tuần, tuần trong năm               |

- **Hierarchy:** Năm → Quý → Tháng → Ngày.
- **SCD:** Type 0 (không bao giờ đổi).
- **Ghi chú:** đây là ngày cất cánh theo lịch, tính theo giờ New York. Không có cột ngày lễ vì dữ liệu không có nguồn cho thông tin này.

### 4.3.3 `dim_time_of_day`

| Thuộc tính           | Ý nghĩa                                                                                             |
| ---------------------- | ----------------------------------------------------------------------------------------------------- |
| `sched_dep_hour_key` | Khóa chính, bằng chính giờ (0–23)                                                               |
| `hour`               | Giờ cất cánh theo lịch                                                                            |
| `day_part`           | Buổi trong ngày: đêm (0–4), sáng (5–11), chiều (12–17), tối (18–23). Mức giờ luôn có sẵn để xem chi tiết (hierarchy Buổi → Giờ) |

- **Hierarchy:** Buổi → Giờ.
- **SCD:** Type 0.
- **Ghi chú:** dữ liệu chỉ có 20 trong 24 giờ (giờ 1 và giờ 5 đến 23). Dimension vẫn có đủ 24 dòng để không phụ thuộc vào dữ liệu hiện có.

### 4.3.4 `dim_airline`

| Thuộc tính     | Ý nghĩa                               |
| ---------------- | --------------------------------------- |
| `airline_key`  | Khóa thay thế                         |
| `carrier`      | Mã hãng (2 ký tự), khóa tự nhiên |
| `airline_name` | Tên hãng                              |

- **Hierarchy:** một cấp.
- **SCD:** Type 1 hiện tại; cần Type 2 khi mở rộng nhiều năm (xem Mục 4.3.9).

### 4.3.5 `dim_airport` (vai: sân bay đi và sân bay đến)

| Thuộc tính                              | Ý nghĩa                                                |
| ----------------------------------------- | -------------------------------------------------------- |
| `airport_key`                           | Khóa thay thế                                          |
| `faa`                                   | Mã sân bay, khóa tự nhiên                           |
| `airport_name`                          | Tên sân bay                                            |
| `latitude`, `longitude`, `altitude` | Vĩ độ, kinh độ, độ cao                            |
| `tz`, `dst`, `tzone`                | Múi giờ so với UTC, mã giờ mùa hè, tên múi giờ |
| `is_nyc_origin`                         | Cờ: là một trong ba sân bay đi của New York        |

- **Hierarchy:** Múi giờ (`tzone`) → Sân bay. Trong 103 sân bay được dùng có 7 múi giờ khác nhau.
- **SCD:** Type 1.
- **Phạm vi:** flights có 107 mã sân bay khác nhau (3 sân bay đi và 105 điểm đến, trong đó LGA vừa là sân bay đi vừa là điểm đến). 103 mã có trong airports; 4 mã (BQN, PSE, SJU, STT) không có nên rơi vào thành viên Unknown. Chỉ nạp 103 sân bay được dùng đến thay vì cả 1.458 sân bay, để bộ lọc trong Power BI không bị rối. Dự án chỉ có một bảng fact và một năm dữ liệu nên không có rủi ro thiếu sân bay.
- **Hai vai:** `dim_airport` được tạo thành hai view `dim_origin_airport` và `dim_dest_airport` có cùng cột, để Power BI nối mỗi khóa ngoại của bảng fact với một bảng riêng và không phải xử lý quan hệ không được bật và không cần viết DAX riêng để chọn quan hệ.

### 4.3.6 `dim_plane`

| Thuộc tính                          | Ý nghĩa                                                                                       |
| ------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `plane_key`                         | Khóa thay thế                                                                                 |
| `tailnum`                           | Số đăng ký máy bay, khóa tự nhiên                                                       |
| `manufacture_year`                  | Năm sản xuất (đổi tên từ `year` để không nhầm với năm chuyến bay)               |
| `age_in_2013`                       | Tuổi tại năm 2013 = 2013 trừ năm sản xuất                                                |
| `age_group`                         | Nhóm tuổi: mới (dưới 5), trung bình (5 đến 14), cũ (từ 15), theo ngưỡng ở Mục 1.4 |
| `type`, `manufacturer`, `model` | Loại, hãng sản xuất, mẫu máy bay                                                          |
| `engines`, `engine`, `seats`    | Số động cơ, loại động cơ, số ghế                                                      |

- **Hierarchy:** Hãng sản xuất → Mẫu máy bay.
- **SCD:** Type 1.
- **Tuổi:** năm sản xuất nằm trong khoảng 1956 đến 2013 nên tuổi từ 0 đến 57. 70 máy bay thiếu năm sản xuất thì `age_in_2013` và `age_group` là NULL. Hệ quả: có 57.912 chuyến không có tuổi máy bay, gồm 52.606 chuyến thuộc thành viên Unknown (không có `tailnum` hoặc không có trong planes) và 5.306 chuyến có máy bay trong planes nhưng máy bay đó thiếu năm sản xuất. Các chuyến này bị loại khỏi phân tích tuổi máy bay (Q7); 278.864 chuyến còn lại (82,80%) có tuổi.
- **Tên hãng sản xuất không thống nhất:** 16 trong 127 mẫu máy bay mang nhiều hơn một tên hãng sản xuất, nên hierarchy Hãng sản xuất → Mẫu sẽ hiển thị lặp. 11 trường hợp là cùng một hãng viết khác nhau ("AIRBUS" và "AIRBUS INDUSTRIE"). Thiết kế chuẩn hóa "AIRBUS INDUSTRIE" thành "AIRBUS" ở bước làm sạch của dbt; sau đó còn 5 mẫu (trong tổng 127) vẫn xuất hiện dưới nhiều hơn một tên hãng. Không ép gộp các mẫu còn lại vì dữ liệu không có căn cứ để quyết định tên nào đúng; hierarchy vẫn dùng được, chỉ là các mẫu đó hiện dưới từng hãng.

### 4.3.7 `dim_weather`

| Thuộc tính                                              | Ý nghĩa                                                                                                                         |
| --------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `weather_key`                                           | Khóa thay thế                                                                                                                   |
| `origin`, `time_hour_utc`                             | Sân bay đo và giờ đo (UTC): khóa tự nhiên, dùng để nối với flights                                                   |
| `obs_year`, `obs_month`, `obs_day`, `obs_hour`    | Giờ đo theo giờ New York                                                                                                       |
| `temp_f`, `dewp_f`, `humid_pct`                     | Nhiệt độ, điểm sương, độ ẩm                                                                                             |
| `wind_dir_deg`, `wind_speed_mph`                      | Hướng gió, tốc độ gió                                                                                                      |
| `precip_in`, `pressure_mb`, `visib_mi`              | Lượng mưa, áp suất, tầm nhìn                                                                                               |
| `is_raining`, `is_low_visibility`, `is_strong_wind` | Cờ nhóm theo Mục 1.4: lượng mưa lớn hơn 0; tầm nhìn từ 3 dặm trở xuống; tốc độ gió từ 20,7 dặm/giờ trở lên |

- **Hierarchy:** không có.
- **SCD:** Type 0: mỗi dòng là một quan sát đã xảy ra nên không đổi.
- **Làm sạch:** bỏ cột `wind_gust` (thiếu 79,56%); dòng weather có `wind_speed` bất thường (1.048,36) bị từ chối ở bước làm sạch của dbt (quy tắc kiểm tra) và ghi vào bảng dòng bị từ chối, nên không vào `dim_weather`; không chuyến bay nào bị ảnh hưởng vì không có chuyến cất cánh lúc 3 giờ. Khóa nối với flights là (`origin`, `time_hour`), không dùng giờ New York vì giờ đổi mùa ngày 3/11 bị lặp.
- **Thiết kế:** thời tiết là một dimension, không phải bảng fact riêng, để giữ lược đồ đơn giản (xem Mục 4.1).

### 4.3.8 `dim_flight_status`

| `flight_status_key` | `status_code`         | Tên                                         | Đã cất cánh | Có dữ liệu đến |
| --------------------: | ----------------------- | -------------------------------------------- | --------------- | ------------------- |
|                     1 | `on_time`             | Đúng giờ                                  | Có             | Có                 |
|                     2 | `late`                | Trễ                                         | Có             | Có                 |
|                     3 | `departed_no_arrival` | Cất cánh nhưng không có dữ liệu đến | Có             | Không              |
|                     4 | `cancelled`           | Hủy                                         | Không          | Không              |

- **Hierarchy:** không có.
- **SCD:** Type 0.
- **Ghi chú:** bảng bốn dòng cố định theo định nghĩa ở Mục 1.5.

### 4.3.9 Chiến lược SCD

SCD (Slowly Changing Dimension) là cách xử lý khi thuộc tính của một dimension thay đổi theo thời gian. Có bốn loại thường dùng:

| Loại  | Cách làm                                                                                    | Hệ quả                                                                                               |
| ------ | --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Type 0 | Giữ giá trị ban đầu, không bao giờ cập nhật                                          | Không có lịch sử, không có thay đổi                                                            |
| Type 1 | Ghi đè giá trị mới lên giá trị cũ                                                    | Mất lịch sử; báo cáo cũ cũng hiện giá trị mới                                               |
| Type 2 | Thêm một dòng mới cho mỗi phiên bản, kèm `valid_from`, `valid_to`, `is_current` | Giữ đầy đủ lịch sử; bảng fact phải nối với đúng phiên bản có hiệu lực vào ngày bay |
| Type 3 | Thêm cột lưu giá trị trước đó                                                        | Chỉ giữ một bước lịch sử; ít dùng                                                             |

Quyết định cho từng dimension:

| Dimension             | Thuộc tính có thể đổi trong thực tế                            | Loại hiện tại | Khi mở rộng nhiều năm                                                           |
| --------------------- | ---------------------------------------------------------------------- | ---------------- | ----------------------------------------------------------------------------------- |
| `dim_date`          | Không (lịch cố định)                                              | Type 0           | Type 0                                                                              |
| `dim_time_of_day`   | Không; định nghĩa buổi do nhóm đặt                             | Type 0           | Type 0                                                                              |
| `dim_flight_status` | Không; bốn trạng thái cố định                                   | Type 0           | Type 0; thêm trạng thái mới là thêm dòng                                     |
| `dim_weather`       | Không; quan sát là bất biến (nếu có hiệu chỉnh thì ghi đè) | Type 0           | Type 0                                                                              |
| `dim_airline`       | Tên hãng (đổi tên, sáp nhập)                                    | Type 1           | **Type 2**                                                                    |
| `dim_airport`       | Tên sân bay; múi giờ, giờ mùa hè                                | Type 1           | Type 1 (cân nhắc Type 2 nếu cần tính giờ địa phương theo từng thời kỳ) |
| `dim_plane`         | Cấu hình khi cải tạo (số ghế, động cơ)                        | Type 1           | Type 2 nếu cần theo dõi cấu hình theo thời gian                               |

**Vì sao hiện tại chưa dùng Type 2 ở đâu.**

1. Dữ liệu là một bản chụp của năm 2013, không có lịch sử thay đổi nào để theo dõi; trong các tệp nguồn, mỗi khóa chỉ có một dòng.
2. Type 2 làm phức tạp việc nạp: bảng fact phải nối theo khoảng thời gian có hiệu lực thay vì nối bằng một khóa, và mỗi lần thay đổi sinh thêm dòng. Chi phí này chưa đem lại lợi ích khi chưa có thay đổi nào.
3. Các batch nạp tăng dần theo tháng chỉ thêm dòng vào bảng fact, nên dimension không đổi giữa các batch.

**Trường hợp sẽ cần Type 2.** Trong dữ liệu có cả hãng US (US Airways Inc.) và AA (American Airlines Inc.); hai hãng này sáp nhập sau năm 2013. Nếu mở rộng sang các năm sau, một chuyến bay cũ phải vẫn gắn đúng hãng tại thời điểm bay, nên `dim_airline` cần Type 2: thêm `valid_from`, `valid_to`, `is_current`, và nối bảng fact theo phiên bản có hiệu lực vào ngày bay. **[CẦN BỔ SUNG: trích nguồn về việc sáp nhập US Airways và American Airlines]**

**Dimension đến muộn.** Nếu một chuyến bay tham chiếu tới một máy bay hoặc sân bay chưa có trong dimension, chuyến đó được gán vào thành viên Unknown (xem Mục 4.3.10). Vì dimension nạp đầy đủ mỗi lần chạy, khi nguồn được bổ sung thì các dòng fact cũ vẫn giữ khóa −1 cho đến khi nạp lại; với bộ dữ liệu tĩnh này điều đó không xảy ra, nhưng cần nhớ khi mở rộng.

### 4.3.10 Thành viên Unknown

Ba dimension có thêm một dòng `key = -1`, tên "Unknown", dùng cho các chuyến bay không ghép được với bảng nguồn. Các chuyến này vẫn giữ mã gốc (`tailnum`, `dest_code`) ở bảng fact, nên vẫn phân tích được theo máy bay và điểm đến. Cách này tốt hơn việc loại các chuyến đó khỏi bảng fact (sẽ làm sai tổng số chuyến) hoặc dùng NULL ở khóa ngoại (làm rơi dòng khi nối).

| Dimension                      | Số chuyến | Cách tính                                                                           |
| ------------------------------ | ----------: | ------------------------------------------------------------------------------------- |
| `dim_plane`                  |      52.606 | 2.512 chuyến có `tailnum` bị thiếu cộng 50.094 chuyến không có trong planes |
| `dim_airport` (điểm đến) |       7.602 | 4 điểm đến thiếu trong airports: BQN, PSE, SJU, STT                              |
| `dim_weather`                |       1.556 | Không ghép được weather theo (`origin`, `time_hour`)                         |

Các dimension `dim_date`, `dim_time_of_day`, `dim_airline`, `dim_flight_status` và sân bay đi không có chuyến nào không ghép được, nên không cần dòng Unknown.

## 4.4 Xác định bảng fact và measures

### 4.4.1 Các cột của `fact_flight`

Kiểu dữ liệu dùng cho SQL Server. Các cột số nguyên đều nằm trong khoảng của kiểu SMALLINT (−32.768 đến 32.767): `dep_delay` từ −43 đến 1.301, `arr_delay` từ −86 đến 1.272, `air_time` từ 20 đến 695, `distance` từ 17 đến 4.983, số hiệu chuyến từ 1 đến 8.500.

| Nhóm                | Cột                                                                | Kiểu                   | Cho phép NULL | Ghi chú                                                                                  |
| -------------------- | ------------------------------------------------------------------- | ----------------------- | -------------- | ----------------------------------------------------------------------------------------- |
| Khóa chính         | `flight_key`                                                      | BINARY(16)             | Không         | Khóa thay thế là hàm băm MD5 (`HASHBYTES`) của bộ bảy cột của grain; hàm băm xác định nên chạy lại cùng một batch không sinh dòng trùng |
| Khóa ngoại         | `date_key`                                                        | INT                     | Không         | Tới `dim_date`                                                                         |
| Khóa ngoại         | `sched_dep_hour_key`                                              | TINYINT                 | Không         | Tới `dim_time_of_day`                                                                  |
| Khóa ngoại         | `airline_key`                                                     | INT                     | Không         | Tới `dim_airline`                                                                      |
| Khóa ngoại         | `origin_airport_key`, `dest_airport_key`                        | INT                     | Không         | Tới `dim_origin_airport`, `dim_dest_airport`; −1 nếu không có                    |
| Khóa ngoại         | `plane_key`                                                       | INT                     | Không         | Tới `dim_plane`; −1 nếu không có                                                   |
| Khóa ngoại         | `weather_key`                                                     | INT                     | Không         | Tới `dim_weather`; −1 nếu không có                                                 |
| Khóa ngoại         | `flight_status_key`                                               | TINYINT                 | Không         | Tới `dim_flight_status`                                                                |
| Degenerate dimension | `flight_number`                                                   | SMALLINT                | Không         | Số hiệu chuyến                                                                         |
| Degenerate dimension | `tailnum`                                                         | VARCHAR(10)             | Có            | Số đăng ký máy bay gốc                                                              |
| Degenerate dimension | `dest_code`                                                       | CHAR(3)                 | Không         | Mã điểm đến gốc                                                                     |
| Degenerate dimension | `sched_dep_time`                                                  | SMALLINT                | Không         | Giờ cất cánh theo lịch, dạng HHMM                                                    |
| Cột giờ gốc       | `dep_time`, `arr_time`                                          | SMALLINT                | Có            | Số HHMM gốc; `arr_time` là giờ địa phương nơi đến                            |
| Cột giờ gốc       | `sched_arr_time`                                                  | SMALLINT                | Không         | Số HHMM gốc, giờ địa phương nơi đến                                             |
| Measure              | `dep_delay_min`, `arr_delay_min`, `air_time_min`              | SMALLINT                | Có            | NULL khi không có dữ liệu                                                             |
| Measure              | `distance_miles`                                                  | SMALLINT                | Không         |                                                                                           |
| Measure              | `flight_count`                                                    | TINYINT                 | Không         | Luôn bằng 1                                                                             |
| Cờ                  | `is_cancelled`, `has_arrival_data`, `is_late`, `is_on_time` | BIT                     | Không         | Theo định nghĩa ở Mục 1.5                                                            |

Các cột giờ HHMM giữ nguyên dạng số nguyên gốc; không thêm cột đã đổi sang thời điểm, vì Q1–Q8 chỉ dùng giờ cất cánh theo lịch (qua `sched_dep_hour_key`) và không cần thời điểm cụ thể. Tên bảng và cột chốt trước khi bắt đầu làm dbt và Power BI (xem Mục 4.5).

### 4.4.2 Measures và khả năng tổng hợp

| Measure                                                             | Ý nghĩa                                         | Đơn vị | Khả năng tổng hợp                                                                               | Xử lý NULL                                           |
| ------------------------------------------------------------------- | ------------------------------------------------- | --------- | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `flight_count`                                                    | Một chuyến bay                                  | Chuyến   | Cộng được (additive)                                                                            | Không có NULL                                        |
| `is_cancelled`, `has_arrival_data`, `is_late`, `is_on_time` | Cờ trạng thái                                  | 0 hoặc 1 | Cộng được; tổng của cờ là số chuyến thuộc nhóm                                          | Không có NULL                                        |
| `dep_delay_min`                                                   | Độ trễ cất cánh; số âm là cất cánh sớm | Phút     | Cộng được về mặt kỹ thuật nhưng cộng không có nghĩa; dùng trung bình, trung vị, P95 | NULL khi chuyến hủy; không đổi thành 0           |
| `arr_delay_min`                                                   | Độ trễ khi đến; số âm là đến sớm       | Phút     | Như trên                                                                                          | NULL khi chuyến hủy hoặc không có dữ liệu đến |
| `air_time_min`                                                    | Thời gian bay                                    | Phút     | Cộng được                                                                                       | NULL khi chuyến hủy hoặc không có dữ liệu đến |
| `distance_miles`                                                  | Khoảng cách                                     | Dặm      | Cộng được                                                                                       | Không có NULL                                        |

Độ trễ không đổi NULL thành 0, vì sẽ kéo trung bình xuống và làm sai chuyến hủy (hủy khác với đúng giờ). Các hàm trung bình, trung vị, phân vị tự bỏ qua NULL.

### 4.4.3 KPI tính từ các measure

Các tỷ lệ không cộng được (non-additive), nên không lưu ở bảng fact mà tính khi truy vấn (DAX trong Power BI), từ các measure cộng được:

| KPI                                         | Công thức                                                                                                   | Mẫu số |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | -------: |
| Tỷ lệ đúng giờ                         | tổng `is_on_time` chia tổng `has_arrival_data`                                                          |  327.346 |
| Tỷ lệ trễ                                | tổng `is_late` chia tổng `has_arrival_data`                                                             |  327.346 |
| Tỷ lệ hủy                                | tổng `is_cancelled` chia tổng `flight_count`                                                            |  336.776 |
| Tỷ lệ trễ cất cánh                     | số chuyến có `dep_delay_min` từ 15 trở lên, chia (tổng `flight_count` trừ tổng `is_cancelled`) |  328.521 |
| Độ trễ đến trung bình, trung vị, P95 | trung bình, trung vị, phân vị 95 của `arr_delay_min`                                                   |  327.346 |

### 4.4.4 Ràng buộc nhất quán của bảng fact

Các ràng buộc sau luôn đúng với dữ liệu, và sẽ được kiểm tra bằng dbt tests (Chương 7):

1. `flight_count` bằng 1 ở mọi dòng.
2. Chuyến hủy (`is_cancelled` = 1) thì `has_arrival_data` = 0 và `dep_delay_min`, `arr_delay_min`, `air_time_min` đều NULL: đúng với cả 8.255 chuyến hủy.
3. `has_arrival_data` bằng `is_on_time` cộng `is_late`: 327.346 = 247.246 + 80.100.
4. Nhóm "không có dữ liệu đến" (1.175 chuyến) đều có `dep_delay_min` và đều thiếu `air_time_min`.
5. Mỗi dòng có đúng một `flight_status_key`.

### 4.4.5 Loại bảng fact

`fact_flight` là bảng fact **dạng giao dịch** (transaction fact): mỗi dòng ghi một sự kiện "một chuyến bay đã được xếp lịch và đã có kết quả", và các dòng độc lập với nhau.

Các loại khác không phù hợp:

- **Accumulating snapshot** (theo dõi một quy trình qua nhiều mốc, dòng được cập nhật dần): một chuyến bay có các mốc lịch cất cánh, cất cánh thực tế, lịch đến, đến thực tế, nhưng dữ liệu được nạp một lần khi chuyến đã xong, không cập nhật dần, và ngày đến không có sẵn.
- **Periodic snapshot** (chụp trạng thái định kỳ, như số dư cuối ngày): không có đại lượng tồn kho hay số dư nào để chụp.
- **Factless fact** (chỉ ghi sự kiện, không có measure): ở đây có các measure về độ trễ.

## 4.5 Thiết kế star schema

### Sơ đồ

```mermaid
erDiagram
    fact_flight }o--|| dim_date : date_key
    fact_flight }o--|| dim_time_of_day : sched_dep_hour_key
    fact_flight }o--|| dim_airline : airline_key
    fact_flight }o--|| dim_origin_airport : origin_airport_key
    fact_flight }o--|| dim_dest_airport : dest_airport_key
    fact_flight }o--|| dim_plane : plane_key
    fact_flight }o--|| dim_weather : weather_key
    fact_flight }o--|| dim_flight_status : flight_status_key
```

*Star schema của kho dữ liệu chuyến bay. `dim_origin_airport` và `dim_dest_airport` là hai view của cùng bảng `dim_airport`.*

**[CẦN BỔ SUNG: thay sơ đồ trên bằng ảnh ERD vẽ lại từ draw.io hoặc từ Model view của Power BI, có tô màu khóa chính, khóa ngoại, degenerate dimension và measure]**

Bảng fact ở giữa; bảy bảng dimension vật lý xung quanh, mỗi quan hệ là nhiều dòng fact trỏ tới một dòng dimension (nhiều-một).

### Vì sao star schema

| Mô hình              | Đặc điểm                                                                                                                  | Đánh giá                                                                                                      |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Star** (chọn) | Mỗi dimension là một bảng phẳng, nối trực tiếp với bảng fact                                                        | Ít phép nối, DAX đơn giản, Power BI xử lý tốt                                                           |
| Snowflake              | Tách dimension thành nhiều bảng chuẩn hóa, ví dụ tách hãng sản xuất khỏi mẫu máy bay, múi giờ khỏi sân bay | Tiết kiệm lưu trữ không đáng kể (bảng lớn nhất chỉ 3.322 dòng) nhưng thêm phép nối và quan hệ |
| Galaxy (nhiều fact)   | Nhiều bảng fact dùng chung dimension                                                                                       | Chưa cần: chỉ có một quy trình (xem Mục 4.1)                                                              |

### Quy ước đặt tên và thay đổi cấu trúc

Schema `dw`; bảng dimension đặt tên `dim_*`, bảng fact là `fact_flight`; tên bảng và cột bằng tiếng Anh, `snake_case`; cột khóa kết thúc bằng `_key`; thành viên Unknown có khóa −1. Tên bảng và cột là cam kết giữa các mảng dùng chung kho dữ liệu (dbt, Power BI, AI): đổi tên hoặc xóa cột sau khi đã chốt phải thông báo cho các mảng đó; thêm cột mới thì không ảnh hưởng.

## 4.6 Kiểm chứng thiết kế

### Mỗi câu hỏi nghiệp vụ trả lời được

| Câu hỏi                                          | Bảng dùng                                                  | Phép tính chính                                                                                      | Lưu ý dữ liệu                                                             |
| -------------------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Q1: KPI cả năm và theo tháng                   | `fact_flight`, `dim_date`                                | Các KPI ở Mục 4.4.3 theo tháng                                                                      |                                                                               |
| Q2: hãng tốt/kém nhất trong cùng sân bay đi | `fact_flight`, `dim_airline`, `dim_origin_airport`     | Tỷ lệ đúng giờ theo (hãng, sân bay đi)                                                          | Chỉ nhóm từ 500 chuyến                                                    |
| Q3: sân bay và khung giờ trễ/hủy cao          | `fact_flight`, `dim_origin_airport`, `dim_time_of_day` | Tỷ lệ trễ, hủy theo (sân bay đi, giờ)                                                            | Chỉ nhóm từ 500 chuyến                                                    |
| Q4: độ trễ theo giờ trong ngày                | `fact_flight`, `dim_time_of_day`                         | Tỷ lệ đúng giờ và độ trễ theo giờ                                                             | Giờ 0, 2, 3, 4 không có chuyến                                            |
| Q5: điểm đến trễ nhiều                       | `fact_flight`, `dim_dest_airport`                        | Tỷ lệ trễ theo điểm đến                                                                          | Chỉ điểm đến từ 500 chuyến; 4 điểm đến Unknown dùng `dest_code` |
| Q6: mưa, tầm nhìn, gió                         | `fact_flight`, `dim_weather`                             | Tỷ lệ trễ cất cánh và tỷ lệ hủy theo `is_raining`, `is_low_visibility`, `is_strong_wind` | Loại 1.556 chuyến Unknown                                                   |
| Q7: tuổi máy bay, trong từng hãng              | `fact_flight`, `dim_plane`, `dim_airline`              | Tỷ lệ trễ theo `age_group` trong từng hãng                                                       | Loại 57.912 chuyến không có tuổi; nhóm từ 500 chuyến                  |
| Q8: ngày bất thường và yếu tố đi kèm      | `fact_flight`, `dim_date`, `dim_weather`               | Tỷ lệ hủy và tỷ lệ đúng giờ theo ngày                                                         | Ngày bất thường theo Mục 1.4                                             |

Truy vấn minh họa cho Q6 (chưa chạy, vì kho dữ liệu chưa được dựng):

```sql
-- Q6: tỷ lệ trễ cất cánh và tỷ lệ hủy, chia theo có mưa hay không
SELECT w.is_raining,
       COUNT(*) AS flights,
       1.0 * SUM(CASE WHEN f.dep_delay_min >= 15 THEN 1 ELSE 0 END)
           / (COUNT(*) - SUM(f.is_cancelled)) AS dep_late_rate,
       1.0 * SUM(f.is_cancelled) / COUNT(*)   AS cancel_rate
FROM dw.fact_flight AS f
JOIN dw.dim_weather AS w ON w.weather_key = f.weather_key
WHERE f.weather_key <> -1
GROUP BY w.is_raining;
```

### Kiểm tra sau khi nạp

Sau khi dbt nạp kho dữ liệu, các số sau phải khớp với số liệu profiling (tính trên tệp CSV); nếu khác thì phải tìm nguyên nhân trước khi dùng kết quả (Chương 7).

| Kiểm tra                                                                            | Giá trị kỳ vọng           |
| ------------------------------------------------------------------------------------ | ----------------------------- |
| Số dòng `fact_flight`                                                            | 336.776                       |
| `flight_key` trùng                                                                | 0 dòng                       |
| Số dòng `dim_date`, `dim_time_of_day`, `dim_airline`                         | 365, 24, 16                   |
| Số dòng `dim_airport`, `dim_plane`, `dim_weather` (đã tính dòng Unknown) | 104, 3.323, 26.115            |
| Số chuyến theo trạng thái (đúng giờ, trễ, không có dữ liệu đến, hủy)  | 247.246; 80.100; 1.175; 8.255 |
| Số chuyến có `weather_key` = −1                                                | 1.556                         |
| Số chuyến có `plane_key` = −1                                                  | 52.606                        |
| Số chuyến có `dest_airport_key` = −1                                           | 7.602                         |
| Số chuyến có tuổi máy bay (`age_group` khác NULL)                            | 278.864                       |

### Giới hạn của dữ liệu và của thiết kế

**Giới hạn do dữ liệu** (không cải thiện được trong phạm vi project):

| Giới hạn | Hệ quả | Hướng mở rộng |
|---|---|---|
| Thời tiết chỉ đo tại sân bay đi, không có tại sân bay đến | Q6 so thời tiết với độ trễ cất cánh và tỷ lệ hủy, không dùng độ trễ khi đến | Thêm dữ liệu thời tiết sân bay đến từ nguồn ngoài |
| Không có nguyên nhân trễ | Các yếu tố đi kèm (thời tiết, tuổi máy bay) chỉ cho thấy mối liên hệ, không kết luận nhân quả | Không có |
| Tuổi máy bay chỉ phủ 82,80% chuyến (planes thiếu phần lớn máy bay của MQ và AA; xem Mục 4.3.6) | Q7 chỉ phân tích được trên phần có tuổi | Bổ sung nguồn đăng ký máy bay bên ngoài |
| Dữ liệu chỉ một năm | Các lựa chọn SCD chưa được thử với dữ liệu thay đổi thật | Thiết kế đã dự phòng SCD Type 2 (Mục 4.3.9) |

**Giới hạn do lựa chọn thiết kế:**

| Giới hạn | Vì sao chấp nhận | Có thể mở rộng thế nào |
|---|---|---|
| Không mô hình hóa ngày và giờ đến | Q1–Q8 chỉ dùng độ trễ khi đến (`arr_delay`), không cần giờ đến | Đổi giờ đến địa phương sang một thời điểm bằng múi giờ sân bay đến (cột `tz`, có cho 103 sân bay); 4 điểm đến thiếu trong airports phải bổ sung từ nguồn ngoài; cần xử lý chuyến qua nửa đêm và giờ mùa hè |

Các hướng mở rộng được tổng hợp ở Chương 11.

---

# Tài liệu tham khảo

1. Aephidayatuloh, *NYC Flights 2013*, Kaggle. [https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013](https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013)
2. Bài giảng môn học, *Lesson 4 – Data integration*, Khoa Công nghệ Thông tin, Trường Đại học Khoa học Tự nhiên – ĐHQG TP.HCM.

---

# Phụ lục A. Căn cứ chọn ngưỡng 500 chuyến *(chỉ ở bản nháp để cả nhóm đọc thêm, xóa khi nộp)*

Một tỷ lệ tính trên *n* chuyến có sai số do ngẫu nhiên khoảng 1,96 × căn bậc hai của (p × (1 − p) / n), ở độ tin cậy 95%, với p là tỷ lệ cần tính. Lấy p = 75% (tỷ lệ đúng giờ cả năm khoảng 75%; với tỷ lệ trễ khoảng 25% sai số như nhau), sai số là:

| Số chuyến của nhóm | Sai số (điểm phần trăm) |
| ---------------------: | ---------------------------: |
|                    100 |                        ±8,5 |
|                    500 |                        ±3,8 |
|                  1.000 |                        ±2,7 |

Khi p = 50% thì sai số ở 500 chuyến lớn nhất, là ±4,4 điểm.

Ngưỡng 500 được chọn vì sai số ±3,8 điểm (±5,4 điểm khi so sánh hai nhóm, xem bên dưới) nhỏ hơn chênh lệch cần phân biệt: ở JFK, tỷ lệ đúng giờ của các hãng có từ 1.000 chuyến trở lên cách nhau 10,74 điểm phần trăm (từ 71,99% đến 82,73%). Ngưỡng 100 quá lỏng (sai số ±8,5 điểm gần bằng chênh lệch cần phân biệt). Ngưỡng 1.000 chặt hơn nhưng loại thêm nhiều điểm đến: với 1.000 chuyến chỉ còn 58 trong 105 điểm đến, so với 72 điểm đến khi dùng 500.

**Khi so sánh hai nhóm** (hai hãng, hoặc hai nhóm tuổi), sai số của hiệu giữa hai tỷ lệ lớn hơn sai số của một tỷ lệ khoảng 1,4 lần: với hai nhóm 500 chuyến, sai số khoảng ±5,4 điểm phần trăm. Với chênh lệch lớn như ở JFK (10,74 điểm) thì 500 chuyến vẫn đủ, nhưng với chênh lệch cỡ 3 điểm như ở Q7 thì chưa đủ. Vì vậy ngưỡng 500 chỉ dùng để quyết định nhóm có được đưa vào so sánh; kết luận về một chênh lệch cụ thể phải dựa trên cỡ nhóm thật và khoảng tin cậy của chênh lệch.
