# Hệ thống Business Intelligence tích hợp AI: dữ liệu chuyến bay New York năm 2013

Mini project môn Business Intelligence (lớp 23HTTT2, nhóm 2). Hệ thống đi từ năm tệp CSV của bộ dữ liệu [NYC Flights 2013](https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013) (336.776 chuyến bay cất cánh từ EWR, JFK, LGA) đến dashboard Power BI và một trợ lý AI tóm tắt, giải thích số liệu có kiểm chứng.

```
CSV ──SSIS──▶ staging ──dbt──▶ dw (star schema) ──▶ Power BI (semantic model, dashboard)
                │                  │                          │
                └──── meta (metadata, nhật ký, audit) ◀───────┤
                                                              └──▶ AI (Gemini): tóm tắt, giải thích, hỏi đáp
Python (pandas, scikit-learn): data mining (phân cụm ngày, phân loại chuyến trễ)
```

| Lớp | Công cụ | Thư mục |
|---|---|---|
| Nạp dữ liệu (Full Load, Incremental Load) | SSIS, SQL Server | `ssis/`, `sql/`, `scripts/` |
| Biến đổi và kho dữ liệu | dbt (16 model, 65 test) | `nyc_flights_dbt/` |
| Data mining | Python | `mining/` |
| Semantic model và dashboard | Power BI | `powerbi/` |
| Generative AI | Streamlit, Google Gemini | `ai/` |

Báo cáo đầy đủ nằm trong tệp PDF nộp kèm. Tài liệu chi tiết từng bước: [Hướng dẫn cài đặt và chạy hệ thống](docs/HUONG_DAN_CHAY_HE_THONG.md) và [Cấu hình SSIS, demo Incremental](HUONG_DAN_SETUP_VA_CHAY.md).

## Yêu cầu môi trường

| Bước | Cần có |
|---|---|
| 1, 2, 3, 5 (database, SSIS, dbt, Power BI) | Windows 10/11, SQL Server (đã thử 2022 và 2025), SSMS hoặc `sqlcmd`, Visual Studio với SQL Server Integration Services Projects, Power BI Desktop |
| 3 (dbt) | Python 3.12, `dbt-core==1.12.6`, `dbt-sqlserver==1.12.2`, ODBC Driver 18 for SQL Server |
| 4, 6 (data mining, AI) | Python 3.13 (Windows, macOS hoặc Linux), `pip install -r requirements.txt`; không cần SQL Server |
| 6 (AI) | Khóa Gemini API (Google AI Studio, gói miễn phí), Azure CLI (`az`), tài khoản Power BI Service |

Năm tệp CSV gốc đã có trong `data/` (không sửa). Sao chép `.env.example` thành `.env` rồi điền `GEMINI_API_KEY` và `POWERBI_DATASET_ID`; **không commit `.env`**.

## Chạy hệ thống từ đầu đến cuối

Chạy lần lượt từ thư mục gốc của repo; thay `.\BI_LAB` bằng instance SQL Server của bạn.

**Bước 1. Tạo database `NYCFlightsBI`, schema `staging`, `dw`, `meta`**

```powershell
.\scripts\setup_db.ps1 -Server '.\BI_LAB'
```

**Bước 2. SSIS nạp CSV vào staging**

```powershell
.\scripts\run_tv1.ps1 -Mode Full -Server '.\BI_LAB'                      # nạp đủ cả năm
.\scripts\run_incremental_etl.ps1 -Server '.\BI_LAB' -ThroughMonth 12    # nạp tăng dần theo tháng
.\scripts\register_incremental_schedule.ps1 -At '07:00'                  # (tùy chọn) đặt lịch chạy hằng ngày
```

Kết quả mong đợi: `staging.airlines` 16 dòng, `airports` 1.458, `planes` 3.322, `weather` 26.115, `flights` 336.776.

**Bước 3. dbt dựng kho dữ liệu (staging → `dw`)**

```powershell
python -m pip install "dbt-core==1.12.6" "dbt-sqlserver==1.12.2" pyodbc
cd nyc_flights_dbt
dbt build --full-refresh --vars '{full_2013: true}'
dbt docs generate --vars '{full_2013: true}' ; dbt docs serve
```

Cần profile `nyc_flights_dbt` trong `%USERPROFILE%\.dbt\profiles.yml` (cách tạo: mục "Bước 3" của hướng dẫn chạy hệ thống). Kết quả mong đợi: 16 model và 65 test đạt; `fact_flight` 336.776 dòng.

**Bước 4. Data mining**

```bash
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python
.venv/bin/python mining/day_clusters.py             # phân cụm 364 ngày (k-means)
.venv/bin/python mining/delay_classifier.py         # phân loại chuyến trễ, mức quan trọng của yếu tố
.venv/bin/python mining/threshold_sensitivity.py    # độ nhạy ngưỡng ngày bất thường
```

Kết quả mong đợi: 6 nhóm ngày (silhouette 0,36); AUC 0,62 → 0,64 → 0,69 khi thêm hãng, sân bay đi rồi thời tiết.

**Bước 5. Power BI**

1. Mở `powerbi/dashboard_design/NYC_Flights_TV3.pbip` (hoặc `NYC_Flights_TV3_Snapshot.pbix`) trong Power BI Desktop.
2. Đổi hai tham số `SqlServerName` và `SqlDatabaseName` sang máy chủ và database của bạn rồi **Refresh**.
3. Muốn AI dùng được: **Publish** lên workspace của bạn, chép mã semantic model vào `POWERBI_DATASET_ID` trong `.env`.

Kết quả mong đợi (cả năm): đúng giờ 75,53%, trễ đến 24,47%, hủy 2,45%, trễ cất cánh 22,19%; bảng ngày bất thường có 36 ngày.

**Bước 6. Trợ lý AI**

```bash
az login --allow-no-subscriptions        # lấy token Power BI, chạy lại khi hết hạn (khoảng 1 giờ)
.venv/bin/streamlit run ai/app.py        # mở http://localhost:8501
.venv/bin/python -m pytest ai/tests -q   # kiểm thử (test gọi Power BI thật tự bỏ qua nếu chưa az login)
```

Bấm "Tóm tắt KPI cả năm" hoặc hỏi tự do (ví dụ "Hãng nào đúng giờ nhất ở JFK?"). Mỗi câu trả lời kèm "Kiểm chứng từng con số", "Facts đã dùng" và "DAX đã chạy". Gemini chỉ diễn đạt lại các số do code tính; nhà cung cấp và model đổi được qua biến môi trường `LLM_PROVIDER`, `LLM_MODEL`. Lệnh `python -m ai.evaluate chay ...` gọi Gemini thật và tốn lượt của gói miễn phí.

## Cấu trúc thư mục

```
data/                 5 tệp CSV gốc (không sửa)
sql/                  file SQL đánh số theo thứ tự chạy: staging, meta, audit, procedure Incremental, mining
ssis/NYCFlights_ETL/  hai package: 01_FullLoad.dtsx, 02_IncrementalLoad.dtsx
scripts/              PowerShell và Python: setup, chạy package, đặt lịch, audit dbt, đối chiếu số liệu
nyc_flights_dbt/      dự án dbt: models/staging, models/marts, tests, tài liệu mô hình
mining/               phân cụm và phân loại; kết quả ở mining/output/
powerbi/              dashboard_design/: .pbip, .pbix (semantic model, ba trang báo cáo)
ai/                   ứng dụng AI (app.py), mẫu DAX, bộ kiểm chứng, bộ đánh giá ai/eval/
docs/                 tài liệu hướng dẫn và các chương báo cáo
evidence/             số liệu SQL và log của các lần chạy thật
```

## Liên kết

- Dữ liệu nguồn: https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013
- Video demo: **[CẦN BỔ SUNG: đường dẫn video demo]**
- Xử lý sự cố thường gặp: mục 3 của [hướng dẫn chạy hệ thống](docs/HUONG_DAN_CHAY_HE_THONG.md)

## Nhóm thực hiện (nhóm 2, giảng viên Hồ Thị Hoàng Vy)

| MSSV | Họ và tên | Phụ trách |
|---|---|---|
| 23127346 | Vũ Thành Đạt | SSIS, staging, nhật ký nạp |
| 23127349 | Hà Minh Đức | Phân tích khám phá, Power BI |
| 23127468 | Bùi Quang Sơn | dbt, Data Warehouse |
| 23127479 | Thái Chí Thạnh | Generative AI, metadata, data mining |
