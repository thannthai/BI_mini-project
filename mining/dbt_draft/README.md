# Hướng dẫn cho TV2: đưa `mart_day_features` vào dbt

TV4 viết logic và đã kiểm chứng bằng SQL thuần. TV2 làm phần dbt (đặt vào dự án, chạy bằng dbt, review). Thư mục này **nằm ngoài** `nyc_flights_dbt/` nên không ảnh hưởng dự án của TV2 cho tới khi TV2 chép vào.

## 1. Đây là gì, để làm gì

Nhóm làm thêm phần **data mining** (điểm cộng của cô): chia 365 ngày vận hành thành các nhóm giống nhau (phân cụm). Để phân cụm cần một bảng **mỗi ngày một dòng**, gồm: số chuyến, tỷ lệ hủy, tỷ lệ trễ, và thời tiết trung bình trong ngày (tỷ lệ giờ có mưa, tầm nhìn, gió).

Theo báo cáo (mục 3.2), bảng này do **dbt dựng trong schema `dw`** (đúng quy ước: mọi bảng `dw` do dbt nạp). Script Python của TV4 đọc bảng này, phân cụm, rồi ghi kết quả vào schema riêng `mining` (do `sql/23_mining_schema.sql` tạo, TV2 không phải làm).

## 2. Ba tệp trong thư mục này

| Tệp | Chép vào đâu | Vai trò |
|---|---|---|
| `mart_day_features.sql` | `nyc_flights_dbt/models/marts/mining/mart_day_features.sql` (hoặc thư mục khác theo quy ước của TV2) | Model: tính bảng đặc trưng theo ngày |
| `mart_day_features.yml` | Dán vào `models/marts/schema.yml` | Mô tả và test cơ bản (`unique`, `not_null`) |
| `assert_mart_day_features.sql` | `nyc_flights_dbt/tests/assert_mart_day_features.sql` | Test tùy chỉnh: đủ 365 ngày, tổng chuyến khớp `fact_flight`, tỷ lệ trong [0, 1], đúng 1 ngày thiếu thời tiết |

`dbt_project.yml` đã đặt `marts` là `table`, nên model này tự thành bảng.

## 3. TV2 cần làm gì

1. Chép ba tệp vào đúng chỗ (bảng trên).
2. `dbt run --select mart_day_features`
3. `dbt test --select mart_day_features assert_mart_day_features`
4. Đối chiếu kết quả với mục 4 bên dưới; nếu khác thì báo TV4.
5. Đọc logic ở `mart_day_features.sql` (phần chú thích đầu tệp giải thích từng định nghĩa) và review; nếu muốn đổi tên cột, quy ước đặt tên model, thì báo TV4 để Python đọc đúng.

## 4. Kết quả mong đợi

- **365 dòng**; tổng cột `flights` = **336.776** (bằng số dòng `fact_flight`).
- Đúng **1 ngày** `has_weather = 0`: **31/12/2013** (file thời tiết không có ngày đó); 3 cột thời tiết của ngày này là `NULL`.
- Vài dòng mẫu để đối chiếu bằng mắt:

| full_date | flights | cancel_rate | late_rate | rain_share | visib_mean | wind_mean |
|---|---|---|---|---|---|---|
| 2013-01-01 | 842 | 0,0048 | 0,3057 | 0,0 | 9,985 | 14,703 |
| 2013-02-08 | 930 | 0,5075 | 0,4901 | 0,6806 | 4,830 | 18,668 |
| 2013-07-04 | 737 | 0,0041 | 0,0873 | 0,0 | 9,847 | 11,086 |

(Số trên tính từ CSV bằng `mining/day_clusters.py`, lưu ở `mining/output/day_cluster.csv`; làm tròn.)

## 5. Đã kiểm chứng gì, chưa kiểm chứng gì

- **Đã:** chạy SQL của model (thay `{{ ref('x') }}` bằng `dw.x`) trên DW trong container của TV4 (bản `dw` nạp từ CSV TV2 xuất). Ra 365 dòng, tổng 336.776 chuyến, 364 ngày có thời tiết **khớp từng ngày** với kết quả tính từ CSV (chênh lệch lớn nhất khoảng 1e-14). Test `assert_mart_day_features` trả về 0 dòng với dữ liệu đúng, và có bắt được lỗi khi cố tình làm hỏng (xóa 1 ngày, đặt tỷ lệ 1,5).
- **Chưa:** chạy bằng chính `dbt` (TV4 không chạy dbt). Chưa chạy trên `dw` bản mới theo Chương 4 (sau khi TV2 căn chỉnh).

## 6. Lưu ý quan trọng

- Model **chỉ dùng các cột không đổi** giữa `dw` bản cũ và bản mới của Chương 4: `fact_flight.date_key`, `fact_flight.flight_status_key`, `dim_flight_status.status_code` (`on_time`, `late`, `departed_no_arrival`, `cancelled`), `dim_date.full_date`, `dim_weather.obs_year/obs_month/obs_day/precip_in/visib_mi/wind_speed_mph/weather_key`. Vì vậy **không bị ảnh hưởng** khi TV2 bỏ các cờ (`is_late`, `is_cancelled`, `flight_count`...) khỏi `fact_flight`. Nếu TV2 đổi tên các cột trên (đặc biệt `status_code` hoặc `obs_*`), báo TV4.
- **Định nghĩa** (khớp Mục 1.5 báo cáo): tỷ lệ hủy = chuyến hủy / **mọi** chuyến; tỷ lệ trễ = chuyến trễ / chuyến **có `arr_delay`** (trễ + đúng giờ). Không đổi mẫu số.
- Thời tiết tính theo **ngày giờ New York** (`obs_year/obs_month/obs_day` vốn là giờ New York), không theo ngày UTC.
- Việc cần **cùng làm** ở nhiệm vụ M2c của TV2 (xem `docs/phan_cong.md`): test hiện có `tests/assert_flight_consistency.sql` đang dùng các cột sắp bị bỏ (`flight_count`, `is_cancelled`, `is_late`...), cần viết lại theo `dim_flight_status`. Test mới trong thư mục này **không** dùng các cột đó.
