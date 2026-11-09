# NYC Flights BI — phần TV1

Đọc [Hướng dẫn setup và chạy](HUONG_DAN_SETUP_VA_CHAY.md) trước khi dựng máy mới.

Nhận file lần đầu: [Bắt đầu bàn giao TV1](docs/BAT_DAU_BAN_GIAO_TV1.md). Repo đã có đủ năm CSV trong `data/`.

Lưu ý tích hợp: [Đối chiếu với outline nhóm](docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md). Mã quy tắc/ngưỡng audit baseline TV1 và metadata hiện tại có khác thiết kế nhóm; chưa đánh dấu phần tích hợp này hoàn tất.

- [Tình hình và việc còn mở](TOM_TAT_HIEN_TRANG.md)
- [Nháp chương 5 TV1](docs/report/chuong_5_tv1.md)
- `sql/`: setup, kiểm tra, procedures và demo Incremental
- `ssis/`: hai package SSIS, cấu hình trên giao diện Visual Studio
- `scripts/`: setup, chạy package, kiểm tra cấu hình và thu bằng chứng
- `evidence/`: số liệu SQL và log chạy thật

Phạm vi hiện tại là staging/metadata/SSIS. Các mảng dbt/DW, Power BI và AI do các thành viên tương ứng thực hiện.
