# NYC Flights BI — phần TV1

**[Cập nhật và chạy hai package TV1](docs/BAT_DAU_BAN_GIAO_TV1.md)** · [Cấu hình và demo chi tiết](HUONG_DAN_SETUP_VA_CHAY.md) · [Chạy toàn hệ thống](docs/HUONG_DAN_CHAY_HE_THONG.md)

Sau khi pull, chạy lại `scripts/setup_db.ps1` trên instance của bạn. Repo có đủ năm CSV trong `data/`. Full Load kiểm tra bảng đệm rồi công bố cả năm bảng trong một transaction. Incremental nhận diện tháng thay đổi bằng SHA-256, cập nhật theo khóa và giữ tiến độ đã hoàn tất. Xem [truy vấn kiểm tra trên SSMS](sql/demo_etl_smart_load.sql).

- [Tình hình và việc còn mở](TOM_TAT_HIEN_TRANG.md)
- [Nháp chương 5 TV1](docs/report/chuong_5_tv1.md)
- `sql/`: setup, kiểm tra, procedures và demo Incremental
- `ssis/`: hai package SSIS, cấu hình trên giao diện Visual Studio
- `scripts/`: setup, chạy package, kiểm tra cấu hình và thu bằng chứng
- `evidence/`: số liệu SQL và log chạy thật

Phạm vi hiện tại là staging/metadata/SSIS. Các mảng dbt/DW, Power BI và AI do các thành viên tương ứng thực hiện.
