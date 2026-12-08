# Phạm vi phần AI theo dashboard Power BI (bước 0)

Ngày 07/12/2026. Nguồn: đọc (không sửa) `powerbi/dashboard_design/NYC_Flights_TV3.Report` và `NYC_Flights_TV3.SemanticModel/model.bim` (bản `.pbip` của TV3). Mục đích: AI chỉ diễn giải những gì dashboard đang thể hiện, nên mẫu truy vấn nào không có visual tương ứng thì không đưa vào luồng Power BI.

**Lưu ý:** đây là bản `.pbip` trong repo. Dataset đã publish (`b85123da-…`) là snapshot Import của TV3; bước 2 phải kiểm lại tên measure trên dataset đã publish (một truy vấn `EVALUATE` thử từng measure), không chỉ tin vào `model.bim`.

## 1. Trang → visual → trường dữ liệu

| Trang | Visual | Measure | Chiều |
|---|---|---|---|
| Overview | 5 thẻ KPI | `Total Flights`, `On-Time Rate`, `Late Arrival Rate`, `Cancellation Rate`, `Late Departure Rate` | — |
| Overview | Donut trạng thái chuyến | `Total Flights` | `dim_flight_status.status_name` |
| Overview | Q1 xu hướng theo tháng | `On-Time Rate`, `Late Arrival Rate`, `Cancellation Rate` | `dim_date.month_name` |
| Overview | Q8 ngày bất thường (bảng) | `Total Flights`, `On-Time Rate`, `Cancellation Rate` | `dim_date.full_date` |
| Overview | Bộ lọc | — | tháng, hãng (`dim_airline.carrier`), sân bay đi (`dim_origin_airport.origin_faa`) |
| Diagnostic | Q2 hãng × sân bay đi | `Eligible On-Time Rate` | `carrier`, `origin_faa` |
| Diagnostic | Q3 hủy theo giờ và sân bay | `Eligible Cancellation Rate` | `dim_time_of_day.hour`, `origin_faa` |
| Diagnostic | H1 trễ cất cánh theo giờ | `Eligible Late Departure Rate` | `hour`, `origin_faa` |
| Diagnostic | Q5 điểm đến | `Eligible Late Arrival Rate` | `dim_dest_airport.dest_faa` |
| Diagnostic | H2 mưa / tầm nhìn / gió | `Rain|Visibility|Wind` × (`Total Flights`, `Late Departure Rate`, `Cancellation Rate`) | `dim_weather.is_raining`, `is_low_visibility`, `is_strong_wind` |
| Diagnostic | H3 tuổi máy bay trong hãng | `New|Old` × (`Total Flights`, `Valid Arrivals`), `Age Difference pp`, `Age CI Low/High pp` | `carrier` |
| Diagnostic | H4 thời tiết ngày bất thường | `Rain/Visibility/Wind Exposure Rate`, `Rain Coverage`, `Total Flights`, `On-Time Rate`, `Cancellation Rate` | `full_date` |
| Diagnostic | Xu hướng theo cấp lịch | 3 tỷ lệ chính | năm/quý/tháng/ngày |
| Data Mining | Q9 chỉ số bộ phân loại | cột `auc_test`, `avg_precision_test` | `Classifier Metrics.model` |
| Data Mining | Q9 hồ sơ nhóm ngày | cột `days`, `flights`, `late_rate`, `cancel_rate`, `q8_anomaly_days` | `Cluster Profile.cluster` |

Mô hình có 44 measure trong bảng `fact_flight` và các quan hệ fact → 7 dimension. Quy tắc ngày bất thường (`Abnormal Day`: hủy ≥ 10% hoặc đúng giờ < 50%) và ngưỡng 500 chuyến (các measure `Eligible …`) nằm sẵn trong DAX.

## 2. Đối chiếu với mẫu T1–T8 của `ai/`

| Mẫu AI | Visual tương ứng | Quyết định cho luồng Power BI |
|---|---|---|
| T1 KPI cả năm | 5 thẻ + donut | **Giữ** (làm đầu tiên). Có thể bổ sung `Late Departure Rate` nếu T1 hiện chưa dùng |
| T2 theo tháng | Q1 xu hướng | **Giữ** |
| T3 hãng theo sân bay | Q2 | **Giữ**; dùng `Eligible On-Time Rate` |
| T4 theo giờ | H1 và Q3 | **Giữ**; tách 2 chỉ số (trễ cất cánh, hủy) |
| T5 điểm đến | Q5 | **Giữ**; dùng `Eligible Late Arrival Rate` |
| T6 thời tiết | H2 và H4 | **Giữ**; dùng 3 nhóm measure mưa / tầm nhìn / gió |
| T7 tuổi máy bay | H3 | **Giữ**, nhưng dashboard chỉ so **New và Old** trong từng hãng (kèm khoảng tin cậy); mẫu SQL hiện có thêm nhóm Medium. Cần thống nhất |
| T8 ngày bất thường | Q8 và H4 | **Giữ** |
| T9 hỏi đáp tự do (`query_builder`) | không có | **Đã xóa** (08/12/2026): nằm ngoài dashboard; câu hỏi kết hợp nhiều điều kiện và so sánh theo thứ trong tuần bị từ chối kèm lời giải thích |
| *(mới)* Q9 data mining | 2 bảng ở trang Data Mining | **T10 đã làm** (08/12/2026): đọc `Classifier Metrics` và `Cluster Profile` |
| `thresholds.py` (đọc `meta.business_rule`) | DAX có ngưỡng cứng 0,10 / 0,50 / 500 | Với nguồn Power BI, lấy ngưỡng từ DAX; ghi rõ nguồn ngưỡng trong câu trả lời |

## 3. Điểm cần xử lý khi viết mẫu DAX (bước 2)

1. **Nhãn nhóm tuổi:** dashboard dùng `New` / `Old`, báo cáo ghi "mới / cũ"; TV2 vẫn chưa thống nhất nhãn. Mẫu DAX dùng đúng giá trị trong mô hình rồi ánh xạ sang tiếng Việt ở phía AI (như `NHAN_TUOI`).
2. **Bảng mining:** dashboard ghi tiêu đề "from the TV4 CSV snapshot", tức dữ liệu đến từ CSV chứ chưa phải `mining.*` trong SQL; khi đọc, ghi nguồn đúng như vậy.
3. **Tỷ lệ trong DAX trả về dạng số thập phân (0–1)**; AI giữ giá trị gốc để đối chiếu và chỉ định dạng phần trăm khi hiển thị (như bàn giao yêu cầu).
4. **Giới hạn kích thước nhóm 500 chuyến** đã nằm trong measure `Eligible …`; mẫu DAX không lọc thêm lần nữa để tránh lệch với dashboard.
5. **Bộ lọc của mẫu:** chỉ dùng tháng, hãng, sân bay đi, tương ứng 3 slicer của dashboard; chưa kiểm tra mẫu T1–T8 hiện tại có lọc chiều nào ngoài ba chiều này không (việc của bước 2).
