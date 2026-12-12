# Hướng dẫn cài đặt và chạy hệ thống

Tệp này thay Chương 12 của báo cáo. Nó dẫn người đọc từ máy trống đến khi chạy được toàn bộ hệ thống theo thứ tự: tạo database → SSIS nạp staging → dbt dựng kho dữ liệu → data mining → Power BI → trợ lý AI. Mỗi bước có lệnh cụ thể và **kết quả mong đợi** để tự kiểm tra. Chi tiết sâu của từng phần nằm ở các hướng dẫn riêng được trỏ tới ở từng bước.

**Cách đọc.** Các bước 1 đến 3 và 5 cần Windows (SSIS, SQL Server, Power BI Desktop). Bước 4 (data mining) và bước 6 (AI) chạy trên Windows, macOS hoặc Linux và **không cần SQL Server**: data mining đọc thẳng các tệp CSV, AI đọc số liệu từ Power BI Service. Có thể chạy riêng bước 4 và 6 nếu chỉ muốn xem phần phân tích và AI.

**Trạng thái kiểm chứng.** Lệnh và số liệu mong đợi lấy từ các hướng dẫn của từng thành viên và từ các lần chạy đã ghi lại (hướng dẫn SSIS, hướng dẫn dbt, `mining/README.md`, `ai/README.md`). Khi soạn tệp này, nhóm đã chạy lại trực tiếp hai phần không cần SQL Server: ba script data mining (ra đúng các tệp kết quả đã lưu) và 333 test của `ai/` (đạt cả 333, ngày 09/12/2026). Chưa chạy lại toàn bộ chuỗi trên một máy mới từ đầu.

## 1. Yêu cầu môi trường

### 1.1 Phần mềm

| Thành phần | Dùng cho | Phiên bản đã dùng | Ghi chú |
|---|---|---|---|
| Windows 10 hoặc 11 | Bước 1 đến 3, 5 | — | SSIS và Power BI Desktop chỉ có trên Windows |
| SQL Server (Database Engine) | Database `NYCFlightsBI` | SQL Server 2025 `17.0.1000.7` (máy TV1); thử thêm SQL Server 2022 Express | Windows Authentication, quyền tạo database |
| SSMS hoặc `sqlcmd` | Chạy file SQL | bản mới | |
| Visual Studio + SQL Server Integration Services Projects | Mở và chạy package SSIS | Visual Studio Community 18 | Hoặc chạy bằng `DTExec` qua script |
| Microsoft OLE DB Driver for SQL Server | Package SSIS | `MSOLEDBSQL.1` | |
| ODBC Driver for SQL Server | dbt | 18 (đã thử cả 17) | |
| Python | dbt, data mining, AI | 3.12 (dbt, hướng dẫn TV2), 3.13 (mining và AI) | |
| `dbt-core`, `dbt-sqlserver`, `pyodbc` | Bước 3 | `dbt-core==1.12.6`, `dbt-sqlserver==1.12.2` | |
| Thư viện của `requirements.txt` | Bước 4 và 6 | `pymssql>=2.4`, `google-genai>=3.5`, `python-dotenv>=1.2`, `streamlit>=1.67`, `pytest>=9.2`, `pandas>=3.0`, `scikit-learn>=1.9` | Đã chạy với pandas 3.1.1, scikit-learn 1.9.1, streamlit 1.67.0 |
| Power BI Desktop | Bước 5 | bản mới (hỗ trợ định dạng `.pbip`) | Tài khoản Power BI để publish |
| Azure CLI (`az`) | Bước 6 | bản mới | Để AI lấy token gọi Power BI |
| Khóa Gemini API (Google AI Studio) | Bước 6 | gói miễn phí | Hạn mức lượt gọi thấp, xem Google AI Studio |

### 1.2 Cấu trúc thư mục

```
mini_project/
├── data/                  5 tệp CSV gốc (không sửa): nyc_flights, nyc_weather, nyc_planes, nyc_airports, nyc_airlines
├── sql/                   file SQL đánh số theo thứ tự chạy (staging, meta, audit, mining)
├── ssis/NYCFlights_ETL/   solution SSIS: 01_FullLoad.dtsx, 02_IncrementalLoad.dtsx
├── scripts/               script PowerShell và Python (setup_db.ps1, run_tv1.ps1, run_dbt_audit.py, ...)
├── nyc_flights_dbt/       dự án dbt (16 model, 65 test)
├── mining/                data mining: day_clusters.py, delay_classifier.py, threshold_sensitivity.py; kết quả ở mining/output/
├── powerbi/dashboard_design/   NYC_Flights_TV3.pbip (+ thư mục Report, SemanticModel) và NYC_Flights_TV3_Snapshot.pbix
├── ai/                    ứng dụng AI (Streamlit) và bộ đánh giá ai/eval/
├── docs/                  báo cáo và tài liệu; docs/report/ chứa các chương
└── .env.example           mẫu cấu hình (sao chép thành .env, không commit)
```

Tải 5 tệp CSV từ Kaggle (https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013) và đặt vào `data/` đúng tên trên. Repo nhóm đã có sẵn 5 tệp này; không sửa chúng.

### 1.3 Biến môi trường (`.env`)

Sao chép `.env.example` thành `.env` rồi điền. `.env` không bao giờ được commit.

| Biến | Dùng cho | Ý nghĩa |
|---|---|---|
| `GEMINI_API_KEY` | AI | Khóa Gemini lấy từ Google AI Studio (bí mật) |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_FALLBACK_MODEL`, `LLM_TIMEOUT_GIAY` | AI | Nhà cung cấp, model chính, model dự phòng, thời gian chờ; đổi model chỉ cần sửa các biến này |
| `POWERBI_DATASET_ID` | AI | Mã semantic model trên Power BI Service (đổi khi publish thành mô hình mới; không phải bí mật) |
| `SQL_SERVER`, `SQL_DATABASE`, `SQL_META_DATABASE` | Mining (tùy chọn) | Máy chủ và database, chỉ cần khi dùng `--source dw` hoặc `--write-sql` |
| `SQL_MINING_USER`, `SQL_MINING_PASSWORD` | Mining (tùy chọn) | Tài khoản có quyền ghi schema `mining` và `meta`; chỉ cần khi dùng `--write-sql` |

Phần AI (`ai/`) không dùng SQL; các biến `SQL_*` chỉ dành cho data mining và nạp kho dữ liệu.

## 2. Các bước chạy

### Bước 1. Tạo database, staging và metadata

Mở PowerShell tại thư mục gốc, thay `.\BI_LAB` bằng instance SQL Server của máy bạn:

```powershell
.\scripts\setup_db.ps1 -Server '.\BI_LAB' -SqlcmdPath 'C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\180\Tools\Binn\SQLCMD.EXE'
```

Bỏ `-SqlcmdPath` nếu `sqlcmd` đã nằm trong PATH. Script chạy lần lượt `sql/01`, `03`, `09`, `17`, `18`, `12`, `25`, `04`, `22` (staging và metadata nền, bảng đệm batch, procedure Incremental và ghi lỗi, metadata mở rộng và quy tắc R1 đến R5, procedure audit, đồng bộ bảng danh mục). Có thể mở từng file trong SSMS và chạy theo đúng thứ tự đó.

**Kết quả mong đợi:** database `NYCFlightsBI` có các schema `staging`, `dw`, `meta`; chạy `sql/21_check_meta_extension.sql` không báo lỗi. Chi tiết: `HUONG_DAN_SETUP_VA_CHAY.md`, mục 2.

### Bước 2. SSIS nạp CSV vào staging

Sau khi chạy lại setup ở bước 1, chọn lệnh phù hợp. Đổi tên instance mẫu thành tên trên máy bạn. Các lệnh PowerShell tự truyền đường dẫn và kết nối cho SSIS.

**Máy mới cần dữ liệu cả năm** chạy Full Load. Lượt thành công thay cả năm bảng staging.

```powershell
.\scripts\run_tv1.ps1 -Mode Full -Server '.\BI_LAB'
```

**Máy đã nạp dữ liệu** chạy Incremental để cập nhật các tháng còn thiếu hoặc thay đổi. Lần đầu sau nâng cấp có thể xử lý lại các tháng đã nạp để lưu SHA-256.

```powershell
.\scripts\run_incremental_etl.ps1 -Server '.\BI_LAB' -ThroughMonth 12
```

Nếu chạy trực tiếp trong Visual Studio, xem [hướng dẫn cấu hình SSIS](../HUONG_DAN_SETUP_VA_CHAY.md#3-cấu-hình-ssis-trên-máy-mới).

Trong SSMS, chọn `NYCFlightsBI` và chạy [truy vấn kiểm tra ETL](../sql/demo_etl_smart_load.sql). Khi đã nạp đủ năm, có thể chạy thêm audit chất lượng.

```sql
USE NYCFlightsBI;
EXEC meta.usp_quality_audit @PackageName = '01_FullLoad.dtsx', @EmitJson = 1;
```

**Kết quả mong đợi:** `staging.airlines` 16 dòng, `airports` 1.458, `planes` 3.322, `weather` 26.115, `flights` 336.776; exit code của package là 0 (log Full ở `evidence/runs/latest_run.json`, log Incremental qua runner riêng ở `logs/incremental/NYCFlightsBI/latest.json`); audit R1 đến R5 cùng P1, P2 ghi 7 sự kiện vào `meta.event_log`. Sau tháng 12, mốc LSET/CET là `2014-01-01` và lượt Incremental tiếp theo chạy thành công mà không nạp thêm (đó không phải lỗi). Muốn chứng minh nạp đủ 12 tháng thì làm theo quy trình demo ở `HUONG_DAN_SETUP_VA_CHAY.md`, mục 6 (chỉ trên database demo riêng, không chạy `sql/06` trên database đang dùng).

Có thể đặt lịch chạy Incremental hằng ngày bằng `.\scripts\register_incremental_schedule.ps1 -At '07:00'` (xem mục 4 của hướng dẫn TV1).

### Bước 3. dbt dựng kho dữ liệu (staging → `dw`)

Cài dbt trong môi trường Python (PowerShell tại thư mục gốc):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = '1'
python -m pip install "dbt-core==1.12.6" "dbt-sqlserver==1.12.2" pyodbc
dbt --version
```

Tạo profile `nyc_flights_dbt` trong `%USERPROFILE%\.dbt\profiles.yml` (ngoài repo) với `type: sqlserver`, `driver: "ODBC Driver 18 for SQL Server"`, `database: NYCFlightsBI` (hoặc database thử), `schema: dw`, `windows_login: true`, `trust_cert: true`, `threads: 1`; host và port lấy từ biến môi trường `NYC_DBT_HOST`, `NYC_DBT_PORT`. Mẫu đầy đủ ở `HUONG_DAN_CHAY_THU_DBT_TV2.md`, mục 1. **Kiểm tra tên database trong profile trước mọi lệnh ghi**; nên thử trên một database riêng đã sao lưu.

```powershell
Set-Location .\nyc_flights_dbt
dbt debug --target sandbox
dbt build --target sandbox --full-refresh --vars '{full_2013: true}'
dbt test  --target sandbox --vars '{full_2013: true}'
dbt docs generate --target sandbox --vars '{full_2013: true}'
dbt docs serve --target sandbox
```

`full_2013: true` bật các kiểm tra số cố định của cả năm; bỏ biến này nếu staging mới có vài tháng. Để nạp tăng dần từng tháng sau lần dựng đầu:

```powershell
$Batch = "{batch_start: '2013-02-01', batch_end: '2013-03-01'}"
dbt build --target sandbox --vars $Batch
```

Ghi audit dbt vào `meta.event_log`: dùng wrapper `python .\scripts\run_dbt_audit.py build --target sandbox --expect-database <tên database> --vars ...` (xem mục 4 của hướng dẫn TV2).

**Kết quả mong đợi:** 16 model và 65 test đạt; số dòng các bảng:

| Bảng | Số dòng |
|---|---:|
| `fact_flight` | 336.776 |
| `dim_date` / `dim_time_of_day` / `dim_airline` | 365 / 24 / 16 |
| `dim_airport` / `dim_plane` / `dim_weather` | 107 / 4.044 / 26.115 |
| `dim_flight_status` | 4 |
| `mart_day_features` | 365 |

Số chuyến theo trạng thái: đúng giờ 247.246; trễ 80.100; cất cánh không có dữ liệu đến 1.175; hủy 8.255. Nếu SQL Server báo lỗi **51010** (một khóa dimension đổi) hoặc **51011** (lượt đổi khóa bị gián đoạn), xem mục 3 ở dưới.

### Bước 4. Data mining

Chạy tại thư mục gốc (không cần SQL Server; chỉ đọc `data/`, ghi `mining/output/`):

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt        # Windows: .venv\Scripts\python
.venv/bin/python mining/day_clusters.py                    # phân cụm 364 ngày (k-means)
.venv/bin/python mining/delay_classifier.py                # phân loại chuyến trễ + permutation importance
.venv/bin/python mining/threshold_sensitivity.py           # độ nhạy ngưỡng ngày bất thường Q8 (chạy sau day_clusters.py)
```

**Kết quả mong đợi** (mỗi script vài giây đến khoảng 20 giây; chạy lại ra đúng cùng kết quả): 6 nhóm ngày, silhouette 0,36; 74 ngày thuộc các nhóm trễ nhiều, trong đó 32 trên 36 ngày bất thường của Q8; AUC 0,62 → 0,64 → 0,69 (báo cáo đến 2 chữ số vì AUC dao động khoảng ±0,002 giữa các hạt giống); tệp `model_metrics.csv`, `feature_importance.csv`, `cluster_profile.csv`, `day_cluster.csv`, `k_selection.csv`, `threshold_sensitivity.csv`, `day_clusters.json`, `delay_classifier.json` trong `mining/output/`. Khi chạy từ CSV, trường `source` trong `delay_classifier.json` là `csv`.

Tùy chọn: `--source dw` (mô hình phân loại đọc từ kho dữ liệu) và `--write-sql` (ghi vào schema `mining` và `meta.event_log`; cần chạy `sql/23_mining_schema.sql` và điền `SQL_MINING_*` trong `.env`). Chi tiết: `mining/README.md`.

### Bước 5. Power BI

1. Mở `powerbi/dashboard_design/NYC_Flights_TV3.pbip` trong Power BI Desktop, giữ hai thư mục `NYC_Flights_TV3.Report` và `NYC_Flights_TV3.SemanticModel` đúng vị trí.
2. **Transform data → Manage parameters**: đổi `SqlServerName` và `SqlDatabaseName` sang máy chủ và database chứa `dw` (mặc định trong tệp là `PC\SQLEXPRESS01` và `NYCFlightsBI`, của máy tác giả). **Close & Apply** rồi **Refresh** (Windows Authentication). Nếu muốn xem không cần kết nối SQL, mở `NYC_Flights_TV3_Snapshot.pbix` (dữ liệu Import đã chụp sẵn).
3. Kiểm tra trang Overview, rồi nhấp phải ngày 16/01/2013 trong bảng ngày bất thường → **Drill through → Diagnostic**.
4. Hai bảng data mining (`Cluster Profile`, `Classifier Metrics`) nhúng từ CSV của bước 4; nếu chạy lại bước 4 và muốn cập nhật, nhúng lại các CSV trong `mining/output/` (không tự cập nhật).
5. Để AI dùng được: **Publish** lên workspace của bạn, mở trang chi tiết semantic model, chép mã giữa `/datasets/` và `/details` trên thanh địa chỉ vào `POWERBI_DATASET_ID` trong `.env`. Tài khoản chạy AI phải có quyền **Read** và **Build** trên semantic model.

**Kết quả mong đợi** (cả năm, chưa lọc): 336.776 chuyến (thẻ hiển thị 337K); tỷ lệ đúng giờ 75,53%; trễ đến 24,47%; hủy 2,45%; trễ cất cánh 22,19%. Bảng ngày bất thường có 36 ngày. Ngày 16/01/2013: 901 chuyến, đúng giờ 43,02%, hủy 5,11%. Nếu lần refresh đầu báo thiếu bộ nhớ, đóng các cửa sổ Power BI khác rồi refresh lại (mục 3).

### Bước 6. Trợ lý AI

```bash
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env                       # Windows: copy .env.example .env ; rồi điền GEMINI_API_KEY và POWERBI_DATASET_ID
az login --allow-no-subscriptions          # lấy token Power BI; chạy lại khi hết hạn (khoảng 1 giờ)
.venv/bin/streamlit run ai/app.py          # mở http://localhost:8501
```

Trong giao diện: bấm "Tóm tắt KPI cả năm" hoặc "Giải thích các ngày bất thường", hoặc hỏi tự do (ví dụ "Hãng nào đúng giờ nhất ở JFK?"). Công tắc ở thanh bên "Chỉ dùng câu trả lời đã lưu" cho phép demo mà không gọi Gemini.

Kiểm thử và đánh giá:

```bash
.venv/bin/python -m pytest ai/tests -q                 # 333 test; test gọi Power BI thật tự bỏ qua nếu chưa az login
.venv/bin/python scripts/doi_chieu_dax_csv.py          # đối chiếu số DAX với CSV bằng pandas (cần az login)
.venv/bin/python -m ai.evaluate tong-hop               # dựng bảng các vòng đánh giá từ kết quả đã lưu (không gọi Gemini)
```

Lệnh `python -m ai.evaluate chay ...` chạy lại bộ câu hỏi chuẩn qua Gemini và **tốn lượt gọi của gói miễn phí**; chỉ chạy khi cần (xem `ai/README.md`).

**Kết quả mong đợi:** câu trả lời tiếng Việt có kèm "Kiểm chứng từng con số", "Facts đã dùng" và "DAX đã chạy"; nút tóm tắt nêu 75,53% đúng giờ, 24,47% trễ, 2,45% hủy trên mẫu số 327.346; 333 test đạt; đối chiếu DAX với CSV: 386 giá trị, 0 lệch (`docs/DOI_CHIEU_DAX_CSV.md`).

### Bước 7. Dựng lại số liệu của báo cáo (tùy chọn)

Số liệu và hình của Chương 8 đến 11 sinh từ mã, không gõ tay:

```bash
.venv/bin/python scripts/so_lieu_bao_cao_chuong_8.py      # tính số EDA và hình từ CSV
.venv/bin/python scripts/dung_chuong_8.py
.venv/bin/python scripts/dung_chuong_9.py                  # đọc model.bim và các trang báo cáo
PYTHONPATH=. .venv/bin/python scripts/dung_chuong_10.py    # đọc kết quả đánh giá AI đã lưu
.venv/bin/python scripts/dung_chuong_11.py
```

## 3. Xử lý sự cố thường gặp

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Package SSIS báo lỗi kết nối hoặc không tìm thấy CSV | Connection Manager còn trỏ máy tác giả | Đổi **cả hai** SQL Connection Manager và các biến đường dẫn (bước 2); Save All |
| SSIS: `OLE DB Destination` đỏ | Sai mapping cột | Xem Error List và Mappings; ở Load flights, map `year_num`, `month_num`, `day_num` vào `year`, `month`, `day` |
| SSIS: login timeout hoặc `0xC000F427` khi chạy bằng `DTExec` trên SQL Server Express | Lỗi kết nối hoặc runtime của máy thử | Kiểm tra lại kết nối trước khi chạy; chạy bằng Execute Package trong Visual Studio; nếu `DTExec` ở đường dẫn khác, truyền `-DtexecPath` |
| Incremental xanh nhưng không thêm dòng | Mốc LSET đã là `2014-01-01` (đã xong năm 2013) | Bình thường; muốn nạp lại thì dùng database demo riêng (hướng dẫn TV1, mục 6) |
| `dbt debug` lỗi kết nối | Sai driver, host, port, hoặc chứng chỉ | Kiểm tra `ODBC Driver 18`, biến `NYC_DBT_HOST`/`NYC_DBT_PORT`, `trust_cert: true` với chứng chỉ tự ký |
| dbt báo SQL Server **51010** | Một khóa dimension (do `ROW_NUMBER`) đã đổi hoặc mất | Hook hoàn tác dimension đó và bỏ qua fact. Sao lưu, giữ database ngoài luồng đọc, rồi `dbt build --full-refresh --vars '{allow_dimension_rekey: true}'` |
| dbt báo **51011** | Lượt đổi khóa trước bị gián đoạn, fact cũ còn | Giữ database ngoài luồng đọc đến khi full build và test chạy lại thành công, hoặc khôi phục backup |
| dbt test số dòng sai | Staging chưa đủ năm mà bật `full_2013` | Bỏ `full_2013: true` khi staging chưa nạp đủ 12 tháng |
| Power BI báo thiếu bộ nhớ khi refresh fact | SQL Server thiếu buffer pool | Đóng các cửa sổ Power BI khác, giữ một cửa sổ, refresh lại |
| Power BI không đọc được SQL | Sai hai tham số hoặc quyền | Đổi `SqlServerName`, `SqlDatabaseName`; chọn Windows Authentication; kiểm tra quyền đọc schema `dw` |
| AI báo lỗi 401 từ Power BI | Token hết hạn (khoảng 1 giờ) hoặc sai tài nguyên | Chạy lại `az login --allow-no-subscriptions` |
| AI báo lỗi 403 từ Power BI | Tài khoản chưa có quyền Read + Build, hoặc tenant chưa bật API Execute Queries | Xin quyền trên semantic model; nhờ quản trị viên bật thiết lập; không chia sẻ token |
| AI báo lỗi 400 | Sai tên measure DAX hoặc `POWERBI_DATASET_ID` của mô hình khác | Kiểm tra `POWERBI_DATASET_ID`; mô hình phải có các measure ở mục 9.2 |
| AI báo hết lượt Gemini (429) | Hết hạn mức gói miễn phí | Đợi sang ngày; đặt `LLM_FALLBACK_MODEL`; bật "Chỉ dùng câu trả lời đã lưu" |
| `pytest` bỏ qua vài test | Chưa `az login` | Bình thường: test gọi Power BI thật tự bỏ qua |
| Script mining báo thiếu `pandas` hoặc `sklearn` | Chưa cài thư viện | `python -m pip install -r requirements.txt` |

Nguyên tắc chung: không sửa dữ liệu để che lỗi; với batch thất bại, giữ log, sửa nguồn lỗi rồi chạy lại; chỉ batch commit thành công mới được tiến mốc LSET.

## 4. Video demo

**[CẦN BỔ SUNG: đường dẫn video demo]**

Gợi ý các mốc thời gian để người xem nhảy đến (điền số phút:giây sau khi quay):

| Mốc | Nội dung |
|---|---|
| ... | Giới thiệu đề tài và kiến trúc (Chương 1 đến 3) |
| ... | SSIS: Full Load và Incremental, `meta.event_log` |
| ... | dbt: `dbt build`, `dbt test`, dbt docs và đồ thị lineage |
| ... | Data mining: chạy script, nhóm ngày và AUC |
| ... | Power BI: Overview, drill-through ngày bất thường, Diagnostic, Data Mining |
| ... | AI: tóm tắt, giải thích, hỏi đáp, phần kiểm chứng từng con số, câu bị từ chối |
