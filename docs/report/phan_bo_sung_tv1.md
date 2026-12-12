# Tài liệu đối chiếu Chương 5 và phần giới hạn của SSIS

[Báo cáo chung](Bao_cao_Mini_Project_BI_hoan_chinh.docx) · [Nội dung Chương 5](chuong_5_tv1.md) · [Hướng dẫn chạy](../BAT_DAU_BAN_GIAO_TV1.md)

## Kết quả kiểm chứng ngày 12/12/2026

- Full Load nạp 367.687 dòng vào năm bảng. Quality Gate chặn tệp 16 dòng chỉ có 15 mã hãng. Lỗi khi ghi bảng thứ năm làm giao dịch công bố hoàn tác.
- Incremental Load đồng bộ ba danh mục theo khóa và xử lý flights cùng weather theo tháng. Sau hai đợt 6 tháng, cả bốn phép so sánh hai chiều của flights và weather với bản chụp Full Load đều trả về 0 dòng.
- Khi sửa độ trễ một chuyến trong tháng 1, gói cập nhật 1 dòng, giữ nguyên 27.003 dòng và không thêm dòng mới. Đổi đồng thời tháng 1 và 12 cho kế hoạch 100000000001. Mỗi chữ số đại diện một tháng từ trái sang phải.
- Audit ghi 30 phép đạt, 5 cảnh báo, 0 thất bại. R4 đọc ngưỡng từ meta.dq_rule. [Truy vấn kiểm tra dữ liệu và nhật ký](../../sql/demo_etl_smart_load.sql) và [thử đổi ngưỡng R4](../../sql/demo_r4_threshold.sql) phục vụ hai tình huống riêng.

## Giới hạn cần giữ khi tổng hợp báo cáo

Nguồn là các tệp năm 2013. SHA-256 giúp chọn lại tháng đã chỉnh sửa. Việc đồng bộ dựa trên khóa có thể thêm và sửa dòng, chưa tự xóa khóa biến mất. Các mốc đối chiếu số dòng gắn với bộ dữ liệu này. Khóa phiên SQL ngăn chạy chồng trên cùng cơ sở dữ liệu. Ba danh mục đồng bộ riêng, còn mỗi tháng của flights và weather có một giao dịch chung.

Lần thử tập lệnh Scheduler dùng cơ sở dữ liệu thử trên cùng máy. Kết quả đó chưa xác nhận lịch tự kích hoạt trên máy khác hoặc tự động hóa dbt, data mining và Power BI. Khi kiểm thử trên máy thành viên, đối chiếu kết nối, quyền đọc tệp và kết quả truy vấn trước khi chạy các bước tiếp theo.
