# Đối chiếu độc lập: DAX (Power BI) so với pandas trên CSV gốc

Sinh tự động bởi `scripts/doi_chieu_dax_csv.py` lúc 2026-12-08 03:49 UTC; không có số nào gõ tay.
Nguồn DAX: dataset `b85123da-a390-447f-a5f6-afe16153a0b7` (bản Import của TV3). Nguồn đối chứng: 5 CSV trong `data/`, tính bằng pandas, không qua dw hay dbt.
Dung sai: tỷ lệ 1e-09, độ trễ trung bình 1e-06; số đếm phải bằng nhau tuyệt đối.

| Mẫu | Số giá trị đã so | Lệch | pandas có, DAX không | Kết luận |
|---|---:|---:|---:|---|
| T1 | 12 | 0 | 0 | khớp |
| T2 | 96 | 0 | 0 | khớp |
| T3 | 54 | 0 | 0 | khớp |
| T4 | 133 | 0 | 0 | khớp |
| T5 | 11 | 0 | 0 | khớp |
| T6 | 25 | 0 | 0 | khớp |
| T7 | 31 | 0 | 0 | khớp |
| T8 | 24 | 0 | 0 | khớp |
