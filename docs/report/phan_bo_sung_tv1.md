# Nội dung TV1 đóng góp Chương 11–13

## 11.3. Hạn chế triển khai phía TV1

Pipeline xử lý snapshot năm 2013 cố định; Incremental chèn bản ghi chưa có theo khóa tự nhiên, chưa theo dõi update/delete như CDC. Bảng đệm dùng chung nên chưa hỗ trợ hai lượt nạp đồng thời. Kết nối và đường dẫn CSV lưu trong Connection Managers theo máy; Project.params chưa được tham số hóa. Các thiếu hụt nguồn và outlier được giữ ở staging để lớp biến đổi xử lý, vì vậy staging thành công không đồng nghĩa mọi bản ghi đều đủ dữ liệu cho mọi phân tích.

Audit tự chạy trong Full Load nhưng dùng baseline cũ, khác mã R1–R5 của outline GitHub vừa nhận; xem tài liệu đối chiếu. Chưa tích hợp schema metadata mở rộng của TV4, chưa có kiểm thử riêng của handler OnError Incremental mới và chưa nghiệm thu lại trên máy sạch. Hai cảnh báo cấu hình đã được sửa và kiểm chứng bằng lượt chạy mới nhất. Các giới hạn này phải giữ trong báo cáo đến khi có bằng chứng xử lý.

## 11.4. Hướng phát triển phía TV1

Tham số hóa server/database và thư mục nguồn; thống nhất schema audit với TV4; chuẩn hóa mã/ngưỡng audit theo outline và liên kết run_id audit với lượt nạp; bổ sung khóa chạy hoặc bảng đệm theo run_id để hỗ trợ đồng thời. Nếu nguồn phát sinh chỉnh sửa lịch sử, thiết kế upsert/CDC và kiểm thử update/delete trước khi mở rộng. Cần kiểm thử lỗi có kiểm soát trên dữ liệu thử riêng và duy trì bộ kiểm tra đối chiếu snapshot cho các phiên bản mới.

## 12.1–12.3. Môi trường, cách chạy và xử lý sự cố

Nội dung có thể ghép từ `HUONG_DAN_SETUP_VA_CHAY.md`: mục 1 là môi trường TV1, mục 2–6 là cách setup/chạy, mục 9 là xử lý sự cố. TV2–TV4 bổ sung môi trường dbt, Power BI, AI và hướng dẫn tương ứng trước khi gọi đây là hướng dẫn toàn hệ thống.

## Chương 13. Kết luận — phần đã có bằng chứng

Phần TV1 đã tạo được nền tảng SQL Server staging và metadata, Full Load đủ năm bảng nguồn và Incremental theo 12 tháng cho flights/weather. Truy vấn kiểm chứng cho thấy tổng dòng khớp nguồn, không trùng khóa tự nhiên và không khác biệt với snapshot Full Load ở hai bảng Incremental. Checkpoint và log hỗ trợ kiểm tra tiến độ, từ chối batch sai số dòng và chạy lại mà không chèn trùng. Audit chất lượng làm rõ các thiếu hụt liên kết và outlier để các thành viên xử lý có truy vết.

Kết luận toàn đề tài cần bổ sung kết quả thực tế của DW/dbt, dashboard, KPI và AI, cùng kiểm thử đầu cuối trên một máy sạch. Không khẳng định các phần đó đã hoàn thành từ kết quả staging của TV1.
