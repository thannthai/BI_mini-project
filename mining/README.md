# Data mining (câu hỏi Q9, mục tiêu M7)

Hướng dẫn chạy phần data mining và lấy kết quả. Đây cũng là nền cho mục 12.2 của báo cáo (chạy lại toàn bộ).

## 1. Phần này làm gì

Hai script đọc dữ liệu chuyến bay và thời tiết, tính kết quả rồi ghi ra tệp CSV, và (nếu bạn bật) ghi thêm vào SQL Server:

| Script | Việc | Kết quả (CSV) | Bảng SQL (schema `mining`) |
|---|---|---|---|
| `day_clusters.py` | Chia 364 ngày thành 6 nhóm giống nhau (k-means), so với ngày bất thường Q8 | `day_cluster.csv`, `cluster_profile.csv`, `k_selection.csv`, `day_clusters.json` | `day_cluster`, `cluster_profile`, `k_selection` |
| `delay_classifier.py` | Xem yếu tố nào (lịch bay, hãng, thời tiết) liên quan nhiều nhất đến chuyến trễ | `model_metrics.csv`, `feature_importance.csv`, `delay_classifier.json` | `model_metrics`, `feature_importance` |

Kết quả chỉ nói về **mức liên quan**, không phải nguyên nhân, và không dùng để dự báo.

Có thêm `threshold_sensitivity.py` (chạy sau `day_clusters.py`): đổi ngưỡng của quy tắc "ngày bất thường" Q8 và xem số ngày thay đổi ra sao; kết quả ở `output/threshold_sensitivity.csv`. Script này chỉ đọc CSV, không ghi vào SQL.

**Bạn cần phần nào?**

| Bạn là | Cần làm gì |
|---|---|
| TV3 (Power BI) | Chỉ cần các tệp CSV (mục 5). **Không** cần cài Python hay SQL |
| TV2 (dbt) | Không cần chạy gì ở thư mục này. Xem `mining/dbt_draft/README.md` |
| Người chạy lại toàn bộ hệ thống (mốc M4) | Làm theo mục 2 đến 4 |

## 2. Chuẩn bị

1. Có 5 tệp CSV nguồn trong thư mục `data/` (link Kaggle ở báo cáo mục 2.1). Script chỉ **đọc** `data/`, không ghi vào đó.
2. Cài Python (đã dùng 3.13) và các thư viện trong `requirements.txt` (cần `pandas`, `scikit-learn`; thêm `pymssql`, `python-dotenv` nếu ghi vào SQL):

```
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt        # macOS/Linux
.venv\Scripts\python -m pip install -r requirements.txt    # Windows
```

## 3. Chạy chỉ để lấy CSV (không cần SQL Server)

Chạy tại **gốc repo**:

```
python mining/day_clusters.py
python mining/delay_classifier.py
```

Mỗi script mất khoảng vài giây đến 20 giây. Kết quả nằm ở `mining/output/`. Chạy lại ra **đúng cùng kết quả** (đã kiểm chứng bằng mã băm tệp JSON). Kết quả mong đợi: 6 nhóm ngày (silhouette 0,36), AUC khoảng 0,62 → 0,64 → 0,69.

**Về độ chính xác của AUC:** mô hình phân loại có yếu tố ngẫu nhiên, và AUC dao động khoảng ±0,002 giữa các hạt giống (đã thử 6 hạt giống: mô hình đầy đủ từ 0,686 đến 0,689). Vì vậy chỉ nên báo cáo AUC **đến 2 chữ số thập phân**; chữ số thứ 3 không có ý nghĩa. Dữ liệu luôn được sắp theo khóa tự nhiên của chuyến trước khi huấn luyện, nên cùng nguồn và cùng hạt giống thì chạy lại ra đúng cùng kết quả (kể cả khi đổi nguồn CSV sang dw).

### Đọc từ kho dữ liệu dw thay vì CSV (`--source dw`)

Báo cáo (mục 4.6) ghi Q9 dùng `fact_flight` nối các dimension. Mô hình phân loại hỗ trợ việc này:

```
python mining/delay_classifier.py --source dw
```

Cần SQL Server có schema `dw` đã nạp, và các biến `SQL_SERVER`, `SQL_DATABASE` (database chứa `dw`), `SQL_MINING_USER`, `SQL_MINING_PASSWORD` (tài khoản này cần thêm quyền `SELECT` trên schema `dw`; xem mục 4). Đã kiểm chứng trên `dw` hiện tại: dữ liệu giống hệt CSV (327.346 chuyến, mọi đặc trưng bằng nhau, 80.100 chuyến trễ, 1.544 chuyến không có thời tiết) và kết quả mô hình giống hệt từng chữ số. **Chưa chạy trên `dw` bản mới** theo Chương 4 (sau khi TV2 căn chỉnh); câu truy vấn chỉ dùng các cột không đổi giữa bản cũ và bản mới. Hai script còn lại (`day_clusters.py`, `threshold_sensitivity.py`) hiện vẫn đọc CSV, sẽ chuyển sang `mart_day_features` khi TV2 chạy được model bằng dbt.

## 4. Ghi thêm vào SQL Server (`--write-sql`)

### Bước A: tạo schema và 5 bảng

Chạy `sql/23_mining_schema.sql` trên database chung của nhóm (mặc định `NYCFlightsBI`, cùng database với schema `meta`). Tệp này chạy lại được nhiều lần. Nó cũng đăng ký 2 gói trong `meta.package` để ghi nhật ký.

- **SSMS (Windows): chưa chạy thử trên máy thật.** Mở tệp, chọn đúng database, bấm *Execute* (F5). SSMS hiểu `GO` và `USE`. Nếu database của bạn tên khác, **đổi dòng `USE NYCFlightsBI;`** ở đầu tệp.
- **Docker (macOS, đã kiểm chứng):** `sqlcmd` bản Go từng báo lỗi chứng chỉ TLS với container Azure SQL Edge (`x509: negative serial number`). Cách đã dùng: chạy qua Python `pymssql`, hoặc mở tệp bằng công cụ SQL khác.
- Cần schema `meta` đã có (chạy `sql/01`, `sql/17`, `sql/18` trước). Nếu chưa có thì phần đăng ký gói bị bỏ qua và `--write-sql` sẽ báo "Chưa đăng ký gói", khi đó chạy lại `sql/23` sau khi có `meta`.

### Bước B: khai báo kết nối

Copy `.env.example` thành `.env` (không commit) và điền:

| Biến | Ý nghĩa |
|---|---|
| `SQL_SERVER` | Máy chủ, dạng `host,cổng` (mặc định `localhost,1433`) |
| `SQL_META_DATABASE` | Database chứa schema `mining` và `meta` (nếu bỏ trống sẽ dùng `SQL_DATABASE`) |
| `SQL_DATABASE` | Database chứa schema `dw` (chỉ cần khi dùng `--source dw`; nếu bỏ trống sẽ dùng `SQL_META_DATABASE`) |
| `SQL_MINING_USER`, `SQL_MINING_PASSWORD` | Tài khoản **có quyền ghi** (khác tài khoản chỉ đọc `SQL_READONLY_*` của phần AI) |

Quyền cần cho tài khoản này (theo code, chưa kiểm tra riêng từng quyền): `SELECT`, `INSERT`, `DELETE` trên schema `mining`; `INSERT` trên `meta.event_log`; `SELECT` trên `meta.package`, `meta.event_type`, `meta.status`. Mật khẩu **không được in ra** và không được commit.

**Lưu ý cho SSMS/Windows (chưa kiểm chứng):** thư viện `pymssql` đăng nhập bằng tài khoản SQL (user và mật khẩu), **không phải Windows Authentication**. Máy cần bật chế độ đăng nhập SQL Server (Mixed Mode) và cho phép kết nối TCP/IP trên cổng 1433. Nếu máy dùng instance có tên (ví dụ `SQLEXPRESS`), cần biết cổng của instance đó và ghi `SQL_SERVER=localhost,<cổng>`. Người đầu tiên chạy trên Windows hãy báo lại để cập nhật mục này.

### Bước C: chạy

```
python mining/day_clusters.py --write-sql
python mining/delay_classifier.py --write-sql
```

Mỗi lần chạy: ghi sự kiện bắt đầu vào `meta.event_log`; xóa hết rồi nạp lại các bảng của script đó **trong một giao dịch** (chạy lại không sinh dòng trùng, lỗi giữa chừng thì hoàn tác); rồi ghi sự kiện kết thúc (thành công) hoặc lỗi. `event_category` là `manual` vì ràng buộc của `event_log` chỉ nhận `ETL`, `DQ`, `mart`, `manual`.

### Bước D: kiểm tra

```sql
SELECT 'day_cluster' AS bang, COUNT(*) AS so_dong FROM mining.day_cluster          -- 364
UNION ALL SELECT 'cluster_profile', COUNT(*) FROM mining.cluster_profile             -- 6
UNION ALL SELECT 'k_selection', COUNT(*) FROM mining.k_selection                     -- 7
UNION ALL SELECT 'model_metrics', COUNT(*) FROM mining.model_metrics                 -- 3
UNION ALL SELECT 'feature_importance', COUNT(*) FROM mining.feature_importance;      -- 13

SELECT p.package_name, t.event_code, s.status_code, e.rows_inserted, e.event_at_utc
FROM meta.event_log e
JOIN meta.package p ON p.package_key = e.package_key
JOIN meta.event_type t ON t.event_type_key = e.event_type_key
JOIN meta.status s ON s.status_key = e.status_key
WHERE p.package_name LIKE 'mining%' ORDER BY e.event_log_key;
```

Đã kiểm chứng trên container Azure SQL Edge (macOS): số dòng đúng như trên; nội dung khớp CSV; chạy lại lần 2 không trùng; cố tình gây lỗi thì hoàn tác và ghi `ERROR` vào nhật ký. **Chưa kiểm chứng:** SQL Server thật/SSMS trên Windows.

## 5. Dành cho TV3: dùng kết quả trong Power BI

**Cách 1 (không cần SQL):** nhập các tệp CSV trong `mining/output/` vào Power BI.

| Tệp | Cột chính | Nối với |
|---|---|---|
| `day_cluster.csv` | `date` (ngày), `cluster` (nhóm 0 đến 5; 5 = hủy nhiều nhất), `flights`, `cancel_rate`, `late_rate`, `rain_share`, `visib_mean`, `wind_mean`, `q8_anomaly` | **`dim_date[full_date]`** theo ngày (nhiều-một) |
| `cluster_profile.csv` | `cluster`, `days`, `flights`, `cancel_rate`, `late_rate`, `ontime_rate`, `rain_share_mean`, `q8_anomaly_days` | `day_cluster.cluster` |
| `k_selection.csv` | `k`, `inertia`, `silhouette` | không nối |
| `model_metrics.csv` | `model`, `auc_test`, `avg_precision_test` | không nối |
| `feature_importance.csv` | `feature`, `group`, `auc_drop` | không nối |

**Cách 2 (từ SQL Server):** cùng các bảng và cột ở schema `mining` (tên cột đổi nhẹ: `date` → `full_date`, `cluster` → `cluster_id`, `model` → `model_name`, `group` → `feature_group`; thêm `is_heavy_cluster`, `is_chosen`, `run_id`, `loaded_at`). Nối `mining.day_cluster.full_date` với `dw.dim_date.full_date`.

Cách đọc kết quả (nên ghi cạnh biểu đồ): các nhóm chỉ cho thấy **các ngày giống nhau** và **yếu tố đi cùng**; không phải nguyên nhân. Cấu trúc nhóm yếu (silhouette 0,36).

## 6. Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `Thiếu cấu hình kết nối: SQL_MINING_USER...` | Điền `.env` (bước B) hoặc đặt biến môi trường |
| `Chưa đăng ký gói ... trong meta.package` | Chạy `sql/23` (bước A) sau khi đã có schema `meta` |
| `Invalid object name 'mining....'` | Chưa chạy `sql/23` trên **đúng database** (kiểm tra `SQL_META_DATABASE`) |
| Lỗi đăng nhập | Dùng tài khoản SQL (không phải Windows Authentication); kiểm tra cổng và Mixed Mode |
| Muốn chạy mà không đụng SQL | Bỏ `--write-sql` (mục 3) |
