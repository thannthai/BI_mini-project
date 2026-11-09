# NYC Flights BI — phần TV1

Đọc [Hướng dẫn setup và chạy](HUONG_DAN_SETUP_VA_CHAY.md) trước khi dựng máy mới.

Nhận file lần đầu: [Bắt đầu bàn giao TV1](docs/BAT_DAU_BAN_GIAO_TV1.md). Repo đã có đủ năm CSV trong `data/`.

Audit v2 đã đúng mã/ngưỡng R1–R5 của outline; [bộ kiểm thử lỗi và retry](docs/KIEM_THU_LOI_VA_AUDIT_V2.md) đã chạy thành công trên clone. [Đối chiếu metadata với nhóm](docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md) vẫn cần TV4 tích hợp rule_key/schema mở rộng và TV2 review.

- [Tình hình và việc còn mở](TOM_TAT_HIEN_TRANG.md)
- [Nháp chương 5 TV1](docs/report/chuong_5_tv1.md)
- `sql/`: setup, kiểm tra, procedures và demo Incremental
- `ssis/`: hai package SSIS, cấu hình trên giao diện Visual Studio
- `scripts/`: setup, chạy package, kiểm tra cấu hình và thu bằng chứng
- `evidence/`: số liệu SQL và log chạy thật

Phạm vi hiện tại là staging/metadata/SSIS. Các mảng dbt/DW, Power BI và AI do các thành viên tương ứng thực hiện.
