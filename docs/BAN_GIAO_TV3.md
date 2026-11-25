# Bàn giao TV3

Mở bản PBIX để xem kết quả đã nạp hoặc dùng project PBIP để chỉnh sửa và refresh từ kho dữ liệu. Phần cài đặt và chạy bên dưới dùng cho mục 12.2 của báo cáo.

## Nội dung bàn giao

| Thành phần | Mục đích |
| --- | --- |
| [`NYC_Flights_TV3.pbix`](../powerbi/dashboard_design/NYC_Flights_TV3.pbix) | Mở bằng Power BI Desktop trên Windows để xem và thử bộ lọc trên dữ liệu Import đã lưu. Có thể mở xem trước khi dựng SQL Server. |
| `powerbi/dashboard_design/NYC_Flights_TV3.pbip` và hai thư mục `NYC_Flights_TV3.Report/`, `NYC_Flights_TV3.SemanticModel/` | Mở và chỉnh sửa dashboard. Giữ ba thành phần cạnh nhau và giữ nguyên tên thư mục. |
| `powerbi/dashboard_design/NYC_Flights_TV3_KPI_Validation.csv` | Đối chiếu 36 kết quả DAX và SQL của toàn năm, tháng 1, Delta và JFK. |
| `docs/report/chuong_9_tv3.md` và `evidence/powerbi_tv3/` | Công thức, câu hỏi nghiệp vụ, kết quả phân tích và bốn ảnh minh chứng. |
| [Notebook EDA](../scripts/eda/eda_nyc_flights.ipynb) và [báo cáo EDA](report/bao_cao_eda_tv3.docx) | Tái lập phân tích Q1–Q8 từ CSV và xem giả thuyết H1–H4 ở mục 8.5. |

Giao link repo kèm mã commit bàn giao. Nếu gửi ZIP, xuất từ đúng commit đó và giữ cấu trúc thư mục. Bản PBIX chứa dữ liệu Import của bộ NYC Flights 2013, nên chỉ gửi cho người nhận thuộc phạm vi đã thống nhất.

## 12.2. Cài đặt và chạy Power BI

1. **Chuẩn bị môi trường.** Dùng Power BI Desktop trên Windows. Người dùng macOS hoặc Linux có thể dùng máy Windows hoặc máy ảo Windows để mở và chỉnh sửa project. Người nhận có thể đặt repo ở bất kỳ đường dẫn nào, miễn giữ nguyên cấu trúc tương đối của các thành phần `.pbip`.
2. **Chuẩn bị kho dữ liệu.** Trỏ đến SQL Server đã có `NYCFlightsBI.dw` hoặc dựng từ repo theo thứ tự setup SQL, SSIS Full Load và dbt build. Dùng tên instance của máy nhận trong từng hướng dẫn. Kiểm tra `dw.fact_flight` có 336.776 dòng với dữ liệu mẫu đầy đủ. [Setup SQL và SSIS](../HUONG_DAN_SETUP_VA_CHAY.md) · [Chạy dbt](../HUONG_DAN_CHAY_THU_DBT_TV2.md)
3. **Đổi nguồn kết nối.** Mở `NYC_Flights_TV3.pbip` trong Power BI Desktop. Vào **Transform data → Data source settings**, chọn nguồn SQL Server và dùng **Change Source** để nhập server và database trên máy nhận. Nếu phiên bản Desktop không cho đổi ở hộp thoại này, mở **Transform data → Advanced Editor** và thay đối số server/database trong bước `Sql.Database` của cả chín query. Giữ nguyên schema `dw` và tên bảng. Chọn **Close & Apply**.
4. **Xác thực và refresh.** Chọn phương thức do quản trị SQL Server cấp, ví dụ **Windows → Use my current credentials** cho instance cục bộ. Dùng kết nối mã hóa với chứng chỉ được tin cậy. Nếu Desktop báo lỗi chứng chỉ, kiểm tra cấu hình với người quản trị SQL Server trước khi tiếp tục. Chọn **Home → Refresh**, đợi nạp đủ bảng, rồi lưu.
5. **Kiểm tra đầu ra.** Overview phải có 75,53% đúng giờ, 24,47% đến trễ, 2,45% hủy và 22,19% trễ cất cánh khi chưa lọc. Thử tháng 1, Delta hoặc JFK với bảng đối chiếu KPI. Nhấp phải ngày **16/01/2013** trong bảng ngày bất thường, chọn **Drill through → Diagnostic**, kiểm tra **901 chuyến**, rồi dùng nút **Back**.

## Chạy lại notebook EDA

Notebook tìm thư mục `data/` từ thư mục chạy hiện tại và các thư mục cha. Chạy các lệnh sau tại thư mục gốc repo bằng môi trường Python của người nhận. Các lệnh dùng được trên Windows, macOS và Linux khi `python` trỏ tới Python 3.

```text
python -m pip install pandas numpy matplotlib seaborn scipy jupyterlab
python -m jupyter lab scripts/eda/eda_nyc_flights.ipynb
```

Chọn **Restart Kernel and Run All Cells**. Đối chiếu 336.776 chuyến trong năm và 34.440 chuyến, gồm 4.188 chuyến hủy, trong 36 ngày bất thường. Notebook đã chạy lại đủ 68 ô mã với CSV trong repo.

## Kiểm tra khi nhận bàn giao

- Ghi phiên bản Git và môi trường đã chạy thử. Nhờ một người nhận chạy lại theo tài liệu và xác nhận kết quả.
- Giao cấu hình dự án, hướng dẫn và bằng chứng. Giữ cache Power BI, thông tin xác thực, cấu hình cá nhân và bản backup cục bộ ngoài gói Git.
- Nếu người nhận cần dựng SQL Server từ backup, dùng bộ backup đầy đủ đã kiểm tra phục hồi trên phiên bản máy nhận. Phương án mặc định là dựng từ CSV, SSIS và dbt hoặc dùng một kho đã được cấp quyền truy cập.
- Ghi nhận kết quả ở ba bước: mở PBIX xem dữ liệu đã nạp, đổi nguồn và refresh PBIP, chạy lại notebook từ repo.
