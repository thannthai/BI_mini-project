# Mục lục khung – Báo cáo cuối kỳ Mini Project BI

**Đề tài:** Hệ thống BI tích hợp AI trên dữ liệu chuyến bay NYC 2013 (`nycflights13`)
**Công nghệ:** SSIS → SQL Server (Staging + DW) → dbt → Power BI → Generative AI

Mỗi mục gồm: **Nội dung** (cần viết gì) · **Bằng chứng** (bảng, ảnh chụp, số liệu) · **Tuần** dự kiến hoàn thành.
Cột "Yêu cầu" cho biết mục đó đáp ứng phần nào của đề `2627.Yêu cầu.pdf`.

---

## Bảng ánh xạ yêu cầu → chương

| Yêu cầu của đề                                                                  | Chương |
| ------------------------------------------------------------------------------------ | -------- |
| Mục 2 – Dataset, bối cảnh, mục tiêu, đối tượng, câu hỏi nghiệp vụ, KPI | 1, 2     |
| 3.1 Data Ingestion (đề ghi Mage.ai, nhóm dùng SSIS)                              | 3, 5, 7  |
| 3.2 Data Transformation – dbt                                                       | 6, 7     |
| 3.3 Data Warehouse – SQL Server                                                     | 4, 6     |
| 3.4 Power BI – xu hướng, phân bố, biến động (EDA)                            | 8        |
| 3.4 Power BI – Semantic Model, Dashboard, insight, khuyến nghị                    | 9        |
| 3.5 Generative AI                                                                    | 10       |
| Giả định và hạn chế của phân tích                                           | 11       |
| Mục 4 – Sản phẩm nộp (Kaggle link, hướng dẫn chạy, video)                   | 2, 12    |

---

## Chương 1. Giới thiệu đề tài

*Yêu cầu: Mục 2 (bối cảnh, mục tiêu, đối tượng, câu hỏi nghiệp vụ)*

| Mục                                     | Nội dung                                                                                                                                                                                                                                                                                                                                                            | Bằng chứng                                                          | Tuần |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ----- |
| 1.1 Bối cảnh và chủ đề phân tích | Bối cảnh ứng dụng và chủ đề (dự kiến: hiệu suất đúng giờ và nguyên nhân trễ/hủy chuyến).                                                                                                                                                                                                                                                        | —                                                                    | 6     |
| 1.2 Mục tiêu phân tích               | 3–5 mục tiêu đo được, mỗi mục tiêu gắn với KPI ở 1.5.                                                                                                                                                                                                                                                                                                   | Bảng mục tiêu ↔ KPI                                               | 6     |
| 1.3 Đối tượng sử dụng              | Ai dùng hệ thống, cần ra quyết định gì.                                                                                                                                                                                                                                                                                                                      | Bảng đối tượng ↔ nhu cầu ↔ dashboard dùng                    | 6     |
| 1.4 Câu hỏi nghiệp vụ                | Danh sách câu hỏi hệ thống BI phải trả lời.                                                                                                                                                                                                                                                                                                                  | Bảng câu hỏi có mã (Q1, Q2…) để các chương sau tham chiếu | 6     |
| 1.5 Định nghĩa KPI                    | Phân loại mỗi chuyến vào đúng 1 trong 4 trạng thái: hủy (`dep_time` = NA), không có dữ liệu đến (đã cất cánh, `arr_delay` = NA), trễ (`arr_delay` ≥ 15 phút), đúng giờ (`arr_delay` < 15 phút). Mẫu số tỷ lệ đúng giờ là chuyến có `arr_delay` (327.346 chuyến), tỷ lệ hủy tính trên toàn bộ 336.776 chuyến; KPI độ trễ báo cáo trung vị và P95 bên cạnh trung bình vì phân bố lệch mạnh. Ngưỡng chỉ dùng để phân loại, không đặt mục tiêu khi chưa có nguồn. | Bảng KPI ↔ công thức ↔ mẫu số ↔ ngưỡng phân loại          | 6     |
| 1.6 Phạm vi và kết quả hướng đến | Phạm vi dữ liệu, công cụ, những gì làm và không làm.                                                                                                                                                                                                                                                                                                      | —                                                                    | 6     |

## Chương 2. Tổng quan dữ liệu

*Yêu cầu: Mục 2 (nguồn dữ liệu rõ ràng, link Kaggle), Mục 4.4*

| Mục                                          | Nội dung                                                                                                                              | Bằng chứng                                                       | Tuần |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----- |
| 2.1 Nguồn dữ liệu                          | NYC Flights 2013, tác giả `aephidayatuloh`, link https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013, giấy phép "Unknown" (theo metadata Kaggle API, cập nhật lần cuối 2019-05-15; cần mở trang Kaggle để xác nhận lại).                                                                            | Link Kaggle                                                        | 6     |
| 2.2 Profiling dữ liệu nguồn                | Số dòng, số cột, tỷ lệ thiếu, khoảng thời gian của 5 tệp CSV.                                                               | Bảng profiling (số liệu chạy từ script, không ước lượng) | 6     |
| 2.3 Mô tả các tệp                         | Grain và ý nghĩa cột chính của từng tệp.                                                                                       | Bảng mô tả cột cho mỗi tệp                                   | 6     |
| 2.4 Quan hệ dữ liệu và lưu ý thiết kế | Khóa nối giữa các tệp; các vấn đề: `NA`, giờ dạng HHMM, `time_hour` UTC, trùng tên cột `year`, `arr_time` là giờ địa phương nơi đến, giá trị `2400`, khóa weather chỉ đúng với `time_hour` (giờ đổi mùa 3/11 bị lặp). 3 chỗ không khớp: 50.094 chuyến (14,87%) không có trong planes; 7.602 chuyến (2,26%) có 4 điểm đến (BQN, PSE, SJU, STT) thiếu trong airports; 1.556 chuyến (0,46%) không ghép được weather. | Sơ đồ quan hệ nguồn; bảng vấn đề → cách xử lý         | 6     |

## Chương 3. Kiến trúc hệ thống

*Yêu cầu: 3.1–3.5 (tổng quan), báo cáo mục "kiến trúc hệ thống"*

| Mục                                            | Nội dung                                                                         | Bằng chứng                             | Tuần |
| ----------------------------------------------- | --------------------------------------------------------------------------------- | ---------------------------------------- | ----- |
| 3.1 Thành phần của hệ thống              | Vai trò từng công cụ; một câu nêu việc dùng SSIS thay Mage.ai.              | Bảng công cụ ↔ vai trò           | 6     |
| 3.2 Kiến trúc tổng thể, luồng dữ liệu và tổ chức cơ sở dữ liệu | CSV → Staging → dbt → DW → Power BI → GenAI; các schema `staging`, `dw`, `meta` (metadata/audit, xem 5.6). | Sơ đồ kiến trúc; bảng schema ↔ nội dung ↔ do ai ghi | 6     |

## Chương 4. Thiết kế Data Warehouse

*Yêu cầu: 3.3*

| Mục                        | Nội dung                                                                                                                                                                                                                                                             | Bằng chứng                                                        | Tuần |
| --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ----- |
| 4.1 Business process        | Quy trình nghiệp vụ được phân tích và lý do chọn.                                                                                                                                                                                                          | —                                                                  | 6     |
| 4.2 Grain của bảng Fact   | Một dòng fact đại diện cho gì; kiểm tra grain không trùng.                                                                                                                                                                                                   | Truy vấn kiểm tra trùng khóa grain                              | 6     |
| 4.3 Dimensions              | Từng dimension: thuộc tính, khóa, hierarchy, thành viên "Unknown" (sân bay và máy bay gán khóa "Unknown" khi không khớp, nhưng `dest` và `tailnum` vẫn giữ ở fact làm degenerate attribute để phân tích theo điểm đến), loại SCD và lý do (Type 1 vì chưa có thay đổi cần lưu lịch sử; nêu trường hợp cần Type 2, vd. US và AA, cả hai có trong airlines, và cách mở rộng bằng `valid_from`/`valid_to`). | Bảng dimension ↔ thuộc tính ↔ hierarchy ↔ loại SCD ↔ lý do | 6     |
| 4.4 Fact và measures       | Các measure, loại tổng hợp (additive/semi/non-additive), loại fact table.                                                                                                                                                                                        | Bảng measure ↔ công thức ↔ tính tổng hợp                    | 6     |
| 4.5 Lược đồ Star Schema | Sơ đồ quan hệ Fact–Dimension.                                                                                                                                                                                                                                    | Sơ đồ ERD                                                        | 6     |
| 4.6 Kiểm chứng thiết kế | Mỗi câu hỏi nghiệp vụ (Q1…) trả lời được bằng những bảng nào.                                                                                                                                                                                          | Bảng câu hỏi ↔ fact/dimension                                   | 6     |

## Chương 5. Data Ingestion với SSIS

*Yêu cầu: 3.1*

| Mục                                                | Nội dung                                                                                            | Bằng chứng                                                                                | Tuần |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- | ----- |
| 5.1 Thiết kế package                              | Cấu trúc Control Flow / Data Flow, mỗi tệp nguồn → bảng staging.                              | Ảnh chụp Control Flow và Data Flow                                                       | 6     |
| 5.2 Full Load                                       | Cách nạp toàn bộ, cách chống trùng khi chạy lại.                                            | Ảnh chạy thành công; số dòng nguồn vs staging                                        | 6     |
| 5.3 Incremental Load                                | Batch theo tháng, watermark theo `year/month/day` (giờ New York). flights và weather nạp tăng dần, trong mỗi lần chạy nạp weather TRƯỚC flights; airlines, airports, planes nạp full. Chia theo giờ New York cho cả hai bảng nên chuyến và weather của nó luôn cùng tháng; nếu chia theo `time_hour` (UTC) thì 1.218 chuyến rơi sang tháng khác. Việc ghép weather nằm ở dbt (left join). Watermark lưu ở `meta.data_flow` (cột LSET/CET), xem 5.6.                                | Bảng các batch: khoảng thời gian, số dòng nạp; nội dung bảng watermark trước/sau | 7     |
| 5.4 Kiểm tra cấu trúc và chất lượng khi nạp | Ba kiểm tra của pipeline (trước, trong và sau khi nạp) và 5 quy tắc chất lượng `dq_rule` theo bảng bên dưới; ở staging chỉ ghi nhận, việc từ chối do dbt (data firewall) và ghi vào `meta.dq_reject`.               | Bảng kiểm tra ↔ kết quả; số dòng lỗi bị tách                                      | 6     |
| 5.5 Ghi log và chạy lại                          | Bảng log: trạng thái, số dòng, lỗi (ghi vào `meta.event_log` và `meta.data_flow`, thiết kế ở 5.6); kịch bản chạy lại và kịch bản lỗi có chủ đích; kịch bản demo từ chối: quy tắc R4 loại 1 dòng weather và ghi vào `meta.dq_reject`, đối chiếu staging bằng kho dữ liệu cộng dòng bị từ chối. | Ảnh/truy vấn bảng log; kết quả chạy lại không sinh trùng                           | 7     |
| 5.6 Thiết kế metadata ETL và audit | Thiết kế schema `meta` bám bài giảng lesson 4, phần Meta data (slide 88–111). Slide 89 chia metadata thành 7 loại; làm 5 loại có thiết kế bảng trong slide: data definition & mapping (91–94), data structure (95–98), ETL process (99–101), data quality (102–109), audit (110). Loại source system (slide 89 có nêu, không có slide chi tiết) gộp vào `data_flow` và `ds_data_store`; loại usage không làm (nêu ở 11.3). Gộp watermark ở 5.3 vào `data_flow` (LSET/CET) và log ở 5.5 vào `event_log`. Audit bao cả SSIS (staging) lẫn dbt (DDS), mỗi lần chạy dbt ghi run_id, model, trạng thái, số dòng, thời gian vào cùng `event_log`. Bảng chi tiết và phương án audit cho dbt ở dưới bảng này. | ERD metadata; bảng mô tả cột; truy vấn ví dụ (lần chạy gần nhất, tổng số dòng theo batch, lỗi); ảnh `event_log` và `data_flow` sau một lần chạy đủ SSIS và dbt | 7   |

**Kiểm tra cấu trúc và chất lượng khi nạp (5.4).** Yêu cầu 3.1 của đề: kiểm tra cấu trúc và chất lượng dữ liệu cơ bản. Theo bài giảng, staging giữ dữ liệu gần như nguồn, không đặt ràng buộc, để bắt và báo cáo dữ liệu xấu; việc từ chối, cho qua hoặc sửa (data firewall) nằm giữa staging và kho dữ liệu, tức ở dbt. Vì vậy có hai nhóm:

*Kiểm tra của pipeline (SSIS):*

| # | Khi nào | Kiểm tra | Không đạt thì | Dự kiến trên dữ liệu này |
|---|---|---|---|---|
| 1 | Trước khi nạp | Tệp đọc được; đúng tên cột và số cột (19, 15, 9, 8, 2) | Dừng, ghi lỗi, không nạp | Đạt |
| 2 | Trong lúc nạp | Giá trị ép được kiểu của cột (số, thời điểm) | Tách dòng không ép được ra bảng lỗi | 0 dòng lỗi |
| 3 | Sau khi nạp | Số dòng đọc bằng số dòng nạp cộng số dòng lỗi | Đánh dấu lần chạy thất bại, ghi lỗi | 336.776; 26.115; 3.322; 1.458; 16 |

*Quy tắc chất lượng (`dq_rule`, năm quy tắc):*

| Mã | Quy tắc | Áp dụng cho | Loại | Nhóm | Rủi ro | Hành động | Dự kiến trên dữ liệu này |
|---|---|---|---|---|---|---|---|
| R1 | Cột khóa không NULL | Các cột thuộc khóa tự nhiên | E | I | 5 | R | 0 dòng |
| R2 | Khóa không trùng | flights (bộ 7 cột), weather (`origin`, `time_hour`), planes, airports, airlines | E | I | 5 | R | 0 dòng |
| R3 | Phạm vi giá trị: tháng 1–12, ngày 1–31, giờ HHMM hợp lệ, độ ẩm không quá 100, hướng gió 0–360 | flights, weather | W | I | 2 | A | 0 giá trị sai |
| R4 | **`wind_speed` vượt 200 dặm/giờ** (demo từ chối) | weather | E | I | 3 | **R** | 1 dòng (1.048,36, EWR, 12/02/2013 lúc 3 giờ); 0 chuyến bay bị ảnh hưởng vì không có chuyến cất cánh lúc 3 giờ |
| R5 | **Tham chiếu thiếu** (demo cảnh báo): `tailnum` bị thiếu hoặc không có trong planes, `dest` không có trong airports, chuyến không ghép được thời tiết | flights | W | C | 1 | **A** | 2.512 và 50.094; 7.602; 1.556 chuyến |

(Loại: E lỗi, W cảnh báo. Nhóm: I kiểm tra dữ liệu đầu vào, C đối chiếu chéo. Hành động: R từ chối, A cho qua. Mức rủi ro là đề xuất.)

Cô cho demo một hoặc hai quy tắc: demo R4 (từ chối) và R5 (cảnh báo), cả hai chạy trên dữ liệu thật. Các quy tắc chạy sau khi nạp bằng truy vấn SQL trên staging (Execute SQL Task cuối package) để ghi nhận kết quả. Dòng vi phạm quy tắc có hành động R **không vào bảng của kho dữ liệu** mà ghi vào `meta.dq_reject` kèm `rule_key`; staging vẫn giữ đủ dòng. Đối chiếu số dòng: staging bằng kho dữ liệu cộng dòng bị từ chối (ví dụ weather: 26.115 = 26.114 + 1, chưa tính dòng Unknown). Cột "dự kiến" lấy từ `docs/data_profiling.md`, cần chạy lại khi làm thật. Nếu cần demo thêm với dòng sai cố ý, làm trên một bản sao đặt ngoài `data/` (không sửa dữ liệu gốc).

**Thiết kế sơ bộ schema `meta` (5.6).** Tên bảng và cột theo bài giảng; chỗ nào thêm hoặc bỏ so với slide đều ghi ở phần "Khác slide" bên dưới. Dòng ví dụ chỉ minh họa dạng dữ liệu, số liệu thật lấy sau khi chạy.

| Loại metadata (slide) | Bảng | Cột chính (khóa) | Ví dụ dòng |
|---|---|---|---|
| Data structure (95–98) | `ds_data_store` | `key` (PK), `data_store`, `description` | `2, DDS, Kho dữ liệu đa chiều` |
| | `ds_table_type` | `key` (PK), `table_type`, `description` | `1, dimension` · `2, fact` · `5, stage` |
| | `ds_table` | `key` (PK), `name`, `table_type_key` (FK), `data_store_key` (FK), `description` | `7, stg_flights, 5, 1, Bảng stage chuyến bay` |
| | `ds_column_type` | `key` (PK), `column_type` (surrogate key, natural key, measure, attribute…) | `3, measure` |
| | `ds_column` | `column_key` (PK), `table_key` (FK), `column_name`, `data_type`, `is_PK`, `is_FK`, `is_null`, `is_identity`, `column_type_key` (FK) | `126, 21, dep_delay, int, N, N, Y, N, 3` |
| Data definition & mapping (91–94) | `data_mapping` | `data_mapping_key` (PK), `column_key` (FK, cột đích), `source_column_key` (FK, cột nguồn), `create_timestamp`, `update_timestamp`; các dòng nối thành chuỗi CSV → staging → DDS (slide 93) | `1, (dw.fact_flight.dep_delay), (staging.flights.dep_delay), …` |
| ETL process (99–101) | `package` | `key` (PK), `name`, `description`, `schedule` | `1, SSIS stage_flights, Nạp flights từ CSV vào staging theo batch tháng, Chạy tay` · `2, dbt build_dw, dbt run và dbt test, Chạy tay sau mỗi lần nạp` |
| | `status` | `key` (PK), `status` | `0 Unknown` · `1 Success` · `2 Failed` · `3 In progress` (slide 100) |
| | `data_flow` | `key` (PK), `name`, `description`, `source`, `target`, `transformation`, `package_key` (FK), `status_key` (FK), `LSET`, `CET` | `8, stg_flights, CSV nyc_flights → staging.flights, NA → NULL, 1, 1, LSET, CET` |
| Data quality (102–109) | `dq_rule` | `rule_key` (PK), `rule_name`, `description`, `rule_type` (E lỗi / W cảnh báo), `rule_category` (I dữ liệu đầu vào / C đối chiếu chéo), `risk_level` (1–5), `status` (A / D), `action` (R từ chối / A cho qua / F sửa), `create_timestamp`, `update_timestamp`; thêm `target_table`, `target_column`, `threshold`, `valid_from`, `valid_to` | `4, wind_speed_max, wind_speed vượt 200 dặm/giờ, E, I, 3, A, R, weather, wind_speed, 200` |
| | `dq_reject` | `reject_key` (PK), `rule_key` (FK), `table_name`, `row_key` (khóa tự nhiên của dòng), `row_content` (nội dung dòng), `event_key` (FK, lần chạy), `rejected_at` | `1, 4, weather, (EWR, 2013-02-12T08:00:00Z), …` |
| Audit (110) | `event_type` | `key` (PK), `event_type` | `26, Load Stage flights` · `41, dbt run model fact_flight` · `42, dbt test` · `60, Run DQ rule 7` |
| | `event_log` | `key` (PK), `event_type_key` (FK), `event_category`, `timestamp`, `object`, `data_flow_key` (FK), `rows`, `note` (cột theo slide); thêm `run_id`, `status_key` (FK), `duration_ms`, `rule_key` (FK, cho sự kiện DQ) | `12418, 26, ETL, …, staging.flights, 8, 27004, …, Success` |
| Quy tắc nghiệp vụ (mở rộng) | `business_rule` | `key` (PK), `rule_name`, `rule_value`, `description`, `valid_from`, `valid_to` | `1, late_threshold_min, 15, Ngưỡng chuyến trễ (phút), …, NULL` |

**Khác slide, cần giải thích trong báo cáo:**
- Không có NDS (vùng chuẩn hóa) như kiến trúc source → stage → NDS → DDS trong bài giảng, vì đề yêu cầu đi thẳng từ staging sang DW và lịch học ghi Staging → DDS. `ds_data_store` chỉ có Source, Stage, DDS, Meta (thêm Source cho 5 tệp CSV để `data_mapping` nối được từ cột nguồn).
- Năm bảng tra cứu của `dq_rule` (rule type, category, risk level, status, action) thay bằng cột mã có ràng buộc CHECK, vì mỗi loại chỉ có vài giá trị. Hai bảng `dq_notification` và `dw_user` không làm, vì project không có người nhận thông báo; kết quả vi phạm quy tắc ghi vào `event_log` (slide 110 cũng xếp "DQ rule validation" vào audit).
- `event_log` thêm 3 cột (`run_id` gom các dòng cùng một lần chạy, `status_key`, `duration_ms`); thông báo lỗi để trong `note`. Slide có cột `event_category` nhưng không cho bảng tra cứu; đề xuất 4 giá trị theo mô tả ở slide 110: ETL, DQ, mart (dbt), manual.
- `batch_control` (12 batch theo tháng, số dòng dự kiến) và `ingest_error` (lỗi chuyển đổi lúc nạp) do TV1 thêm để điều khiển Incremental Load và ghi lỗi ở mức thao tác; không có trong slide. `ingest_error` khác `dq_reject` ở chỗ nó ghi lỗi nạp, còn `dq_reject` ghi dòng bị từ chối do quy tắc chất lượng.
- Bảng `dq_reject` và `business_rule` không có trong slide. `dq_reject` ứng với "cơ sở dữ liệu lưu dữ liệu xấu" ở slide data firewall; `business_rule` chứa tham số nghiệp vụ (ngưỡng 15 phút, nhóm tuổi máy bay) để đổi mà không sửa mô hình. Bảng `dq_rule` thêm `target_table`, `target_column`, `threshold` (đổi ngưỡng bằng dữ liệu) và `valid_from`, `valid_to`; mỗi phiên bản quy tắc là một dòng mới với `rule_key` mới. `event_log` và `dq_reject` ghi `rule_key` để biết batch nào chạy theo phiên bản quy tắc nào.
- LSET/CET là tên cột trong slide 100 (slide không giải thích). Nhóm hiểu LSET là mốc trích xuất thành công gần nhất, CET là mốc trích xuất hiện tại; với dữ liệu tĩnh thì mô phỏng bằng ngày cuối của batch, và dùng chúng làm watermark ở 5.3.

**Audit cho dbt (chốt khi làm dbt).**
- **Đề xuất: hook `on-run-end` đọc biến `results` của dbt** và ghi mỗi model, mỗi test một dòng vào `meta.event_log` (`run_id` lấy từ mã lần chạy của dbt, `object` là tên model, kèm trạng thái, số dòng, thời gian). Lý do: nằm trong dbt, không thêm bước chạy ngoài, và dùng chung bảng audit với SSIS. Hai điều chưa kiểm chứng: hook có chạy khi có model lỗi không, và adapter SQL Server có trả số dòng không. Nếu thiếu số dòng thì thêm `count(*)` ở post-hook.
- **Dự phòng:** script đọc `target/run_results.json` sau mỗi lần chạy và ghi vào `event_log`. Không phụ thuộc adapter, nhưng thêm một bước chạy.
- **Không chọn:** gói bên thứ ba (ví dụ dbt_artifacts). Thêm phụ thuộc, chưa biết hỗ trợ SQL Server.

**Audit cho SSIS:** Execute SQL Task ở đầu và cuối mỗi package cập nhật `data_flow` (trạng thái, LSET/CET) và ghi `event_log`; bộ xử lý sự kiện OnError ghi lỗi vào `note`; thành phần Row Count đưa số dòng vào biến rồi ghi vào `rows`.
**Khi quy tắc ở nguồn thay đổi.** Quy tắc nằm trong metadata chứ không nằm cứng trong code, nên đổi quy tắc là đổi dữ liệu ở bảng `meta`, không phải sửa và triển khai lại pipeline:
- **Quy tắc kiểm tra (`dq_rule`):** thay đổi dạng tham số (ngưỡng, hành động, bật hoặc tắt) làm bằng dữ liệu: thêm một dòng mới (`rule_key` mới, `valid_from` mới), tắt dòng cũ (`valid_to`, trạng thái D), không ghi đè để giữ lịch sử. Thay đổi cần logic mới vẫn phải sửa mô hình dbt (quản lý bằng version control).
- **Quy tắc nghiệp vụ (`business_rule`):** ngưỡng 15 phút và các nhóm tuổi nằm ở bảng này, có `valid_from` và `valid_to`; dbt đọc từ đây. Bảng fact lưu các cờ `is_late`, `is_on_time` tính từ ngưỡng, nên khi ngưỡng đổi thì nạp lại bảng fact (336.776 dòng); không mất dữ liệu vì độ trễ gốc vẫn được giữ.
- **Phép biến đổi:** mô tả ở `data_flow.transformation` và `data_mapping` để truy vết "thời điểm nào dùng cách tính nào" (đây là tài liệu, không điều khiển pipeline).
- **Thuộc tính của dimension:** dùng SCD (Chương 4, mục 4.3.9); hiện Type 1, chuyển Type 2 khi cần giữ lịch sử.
- **Không ảnh hưởng hoạt động đang chạy:** quy tắc mới chỉ áp dụng cho các batch sau; batch cũ giữ nguyên, nhờ `event_log` và `dq_reject` ghi `rule_key` mà biết batch nào chạy theo phiên bản quy tắc nào. Fact cũ không bị tính lại trừ khi chủ động chạy lại.

## Chương 6. Data Transformation với dbt và nạp Data Warehouse

*Yêu cầu: 3.2, 3.3 (nạp DW qua dbt)*

| Mục                                    | Nội dung                                                                                                               | Bằng chứng                                           | Tuần |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | ----- |
| 6.1 Tổ chức các lớp model           | Các lớp (staging → intermediate → mart) và quy ước.                                                              | Bảng lớp ↔ model ↔ materialization                 | 7     |
| 6.2 Logic làm sạch và chuẩn hóa    | Các phép biến đổi chính (xử lý `NA` nếu chưa xử lý ở staging, từ chối dòng weather có `wind_speed` bất thường (quy tắc R4), chuẩn hóa tên hãng sản xuất, cột trạng thái chuyến theo 1.5, khóa thay thế…). | Bảng biến đổi ↔ lý do                            | 7     |
| 6.3 Nạp Fact và Dimension             | Các model tạo bảng DW trên SQL Server. Nối dimension bằng left join để chuyến không ghép được rơi vào Unknown; fact nạp tăng dần theo tháng, `flight_key` sinh bằng hàm băm xác định nên chạy lại cùng batch không sinh dòng trùng; nạp weather trước flights; không lưu tỷ lệ ở fact, không đổi NULL của độ trễ thành 0.                                                                              | Ảnh `dbt run` thành công; số dòng mỗi bảng DW | 7     |
| 6.4 Quan hệ phụ thuộc và tài liệu | Lineage và mô tả model bằng dbt docs.                                                                               | Ảnh lineage graph; ảnh trang dbt docs                | 7–8   |

## Chương 7. Kiểm thử chất lượng dữ liệu

*Yêu cầu: 3.1 (kiểm tra chất lượng), 3.2 (dbt tests)*

| Mục                                        | Nội dung                                                                             | Bằng chứng                                        | Tuần |
| ------------------------------------------- | ------------------------------------------------------------------------------------- | --------------------------------------------------- | ----- |
| 7.1 Phạm vi và tiêu chí kiểm thử      | Kiểm thử gì, ở tầng nào, tiêu chí đạt.                                      | Bảng tiêu chí                                    | 7–8   |
| 7.2 dbt tests                               | Test generic (unique, not_null, relationships, accepted_values) và test tùy chỉnh. | Bảng test ↔ model ↔ kết quả; ảnh `dbt test` | 7–8   |
| 7.3 Đối chiếu số liệu giữa các tầng | Số dòng và tổng chính: CSV → staging → DW, đối chiếu với số dòng ghi trong `meta.event_log` (5.6). Sau khi nạp đủ 12 batch, số chuyến không ghép được weather phải bằng 1.556.                                     | Bảng đối chiếu số dòng                        | 8     |
| 7.4 Ngoại lệ còn tồn tại               | Các bản ghi lỗi chưa xử lý và cách ghi nhận.                                 | Bảng ngoại lệ ↔ số dòng ↔ cách xử lý      | 8     |

## Chương 8. Phân tích khám phá (EDA)

*Yêu cầu: 3.4 (xu hướng, phân bố, biến động đáng chú ý)*

| Mục                                          | Nội dung                                                                               | Bằng chứng                                                         | Tuần |
| --------------------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ----- |
| 8.1 Phân bố độ trễ                       | Hình dạng phân bố độ trễ cất cánh/đến; tỷ lệ 4 trạng thái chuyến (1.5). | Histogram; bảng trung bình, trung vị, phân vị                   | 7     |
| 8.2 Theo thời gian                           | Biến động theo tháng, ngày trong tuần, giờ cất cánh.                           | Biểu đồ đường/cột theo thời gian                             | 7     |
| 8.3 Theo hãng và sân bay                   | So sánh theo hãng, sân bay đi, điểm đến.                                        | Bảng xếp hạng kèm số chuyến (tránh kết luận từ nhóm nhỏ) | 7     |
| 8.4 Outlier                                   | Chuyến trễ cực lớn (dùng ngưỡng cố định ≥ 180 phút thay cho quy tắc IQR, vì IQR đánh dấu 13,15% `dep_delay` và 8,49% `arr_delay`), giá trị âm (đến sớm), outlier thời tiết (`wind_speed` = 1.048,36, 1 dòng); giữ hay loại và lý do.          | Boxplot; bảng outlier ↔ số dòng ↔ cách xử lý                 | 7     |
| 8.5 Giả thuyết cho phân tích chẩn đoán | Các giả thuyết rút ra từ EDA, được kiểm tra ở 9.4.                            | Danh sách giả thuyết có mã (H1, H2…)                           | 7     |

## Chương 9. Semantic Model và Dashboard Power BI

*Yêu cầu: 3.4*

| Mục                          | Nội dung                                                                                                                                                                                                                                                                                                                                                                                                                                                 | Bằng chứng                                                                                   | Tuần |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | ----- |
| 9.1 Semantic Model            | Relationships, hierarchies (vd. thời gian, địa lý).                                                                                                                                                                                                                                                                                                                                                                                                   | Ảnh Model view                                                                                | 8     |
| 9.2 DAX measures              | Danh sách measure và công thức, khớp định nghĩa KPI ở 1.5.                                                                                                                                                                                                                                                                                                                                                                                       | Bảng measure ↔ DAX ↔ ý nghĩa                                                              | 8     |
| 9.3 Dashboard 1 – Overview   | KPI, xu hướng, phân bố, bộ lọc; điểm bất thường cần chú ý.                                                                                                                                                                                                                                                                                                                                                                                  | Ảnh dashboard; giải thích mỗi visual trả lời câu hỏi nào                              | 9     |
| 9.4 Dashboard 2 – Diagnostic | Kiểm tra các yếu tố: thời tiết (`precip`, `visib`, `wind_speed`, `temp`; bỏ `wind_gust` vì thiếu 79,56%; `pressure` thiếu 10,45% nên ghi độ phủ), giờ bay, hãng, điểm đến, tuổi máy bay (phủ 82,80% chuyến; thiếu 96,20% ở MQ và 68,67% ở AA, nên chỉ so sánh theo tuổi trong phạm vi từng hãng). Dữ liệu không có cột nguyên nhân trễ nên đo đóng góp gián tiếp: chênh lệch tỷ lệ trễ của nhóm so với mức chung, tỷ trọng số phút trễ theo nhóm, lọc chéo để loại nhiễu (vd. hãng × sân bay). | Ảnh drill-down/drill-through; bảng yếu tố ↔ cách đo ↔ độ phủ dữ liệu ↔ kết quả | 9     |
| 9.5 Insight chính            | Mỗi insight gồm: giả thuyết (H… ở 8.5) → số liệu → kết luận → lưu ý tương quan không phải nhân quả.                                                                                                                                                                                                                                                                                                                                  | Bảng insight ↔ câu hỏi Q… ↔ số liệu                                                    | 9     |
| 9.6 Khuyến nghị             | Khuyến nghị cho từng đối tượng ở 1.3, mỗi khuyến nghị dẫn về một insight ở 9.5.                                                                                                                                                                                                                                                                                                                                                            | Bảng đối tượng ↔ khuyến nghị ↔ insight căn cứ                                       | 9     |

## Chương 10. Generative AI hỗ trợ phân tích

*Yêu cầu: 3.5*

| Mục                                                   | Nội dung                                                                                                   | Bằng chứng                                                | Tuần |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ----- |
| 10.1 Kiến trúc tích hợp                            | Mô hình LLM, cách kết nối với dữ liệu, luồng xử lý.                                              | Sơ đồ luồng                                             | 8     |
| 10.2 Cơ chế đảm bảo dựa trên dữ liệu          | Chỉ đưa số liệu đã tính sẵn và định nghĩa KPI (1.5) vào prompt; ràng buộc chống suy diễn. | Mẫu prompt; ví dụ dữ liệu đầu vào                   | 8     |
| 10.3 Tóm tắt tự động (AI Summary)                 | Tóm tắt từ KPI.                                                                                          | Ví dụ đầu vào → đầu ra                              | 9     |
| 10.4 Giải thích xu hướng/biến động              | Giải thích các bất thường đã thấy trên dashboard.                                                 | Ví dụ đầu vào → đầu ra                              | 9     |
| 10.5 Hỏi đáp ngôn ngữ tự nhiên (khuyến khích) | Người dùng đặt câu hỏi, hệ thống truy vấn và trả lời.                                          | Ảnh demo; câu hỏi ↔ truy vấn sinh ra ↔ câu trả lời | 9     |
| 10.6 Đánh giá độ tin cậy                         | Đối chiếu số trong câu trả lời AI với kết quả truy vấn.                                          | Bảng đối chiếu: số AI nêu vs số thực, đúng/sai    | 10    |

## Chương 11. Giả định, hạn chế và hướng phát triển

| Mục                              | Nội dung                                                                                                                                                                                                                                                        | Bằng chứng                                                               | Tuần |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ----- |
| 11.1 Giả định của phân tích | Hủy chuyến suy ra từ `dep_time` = NA; chuyến đã cất cánh nhưng thiếu `arr_delay` (1.175 chuyến) xếp nhóm riêng và coi là giả định: 717 chuyến có `arr_time`, 0 chuyến có `air_time`, dữ liệu không có cột xác nhận nguyên nhân nên không gọi là chuyển hướng; ngưỡng trễ 15 phút theo `arr_delay`; ghép thời tiết theo (`origin`, `time_hour`). | Bảng giả định ↔ số chuyến bị ảnh hưởng ↔ tác động đến KPI | 10    |
| 11.2 Hạn chế của dữ liệu     | Chỉ có chuyến cất cánh từ 3 sân bay NYC (EWR, JFK, LGA), chỉ năm 2013, không có chuyến đến NYC; không có cột nguyên nhân trễ; weather thiếu 29 giờ cuối năm (932 chuyến cuối năm không có thời tiết) và 24–27 giờ rải rác giữa năm, `wind_gust` thiếu 79,56%, `pressure` thiếu 10,45%, 1 giá trị `wind_speed` bất thường; 50.094 chuyến (14,87%) không ghép được bảng planes.   | Bảng hạn chế ↔ tỷ lệ dữ liệu bị ảnh hưởng (số từ truy vấn)  | 10    |
| 11.3 Hạn chế của hệ thống    | Hạn chế của pipeline, mô hình và AI.                                                                                                                                                                                                                       | —                                                                         | 10    |
| 11.4 Hướng phát triển         | Các cải tiến cụ thể, khả thi.                                                                                                                                                                                                                              | —                                                                         | 10    |

## Chương 12. Hướng dẫn cài đặt và chạy hệ thống

*Yêu cầu: Mục 4.4, 4.5*

| Mục                               | Nội dung                                                                          | Bằng chứng                                     | Tuần |
| ---------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------ | ----- |
| 12.1 Yêu cầu môi trường       | Phần mềm, phiên bản, cấu trúc thư mục, biến môi trường.                | Bảng phần mềm ↔ phiên bản                  | 10    |
| 12.2 Các bước chạy             | Theo thứ tự: tạo DB → chạy SSIS → `dbt run/test` → mở .pbix → chạy AI. | Lệnh cụ thể; kết quả mong đợi mỗi bước | 10    |
| 12.3 Xử lý sự cố thường gặp | Lỗi hay gặp và cách khắc phục.                                               | —                                               | 10    |
| 12.4 Video demo                    | Link video và các mốc thời gian chính.                                        | Link                                             | 10    |

## Chương 13. Kết luận

| Mục       | Nội dung                                      | Bằng chứng                               | Tuần |
| ---------- | ---------------------------------------------- | ------------------------------------------ | ----- |
| Kết luận | Đối chiếu kết quả với mục tiêu ở 1.2. | Bảng mục tiêu ↔ mức độ hoàn thành | 10    |

**Phụ lục:** Tài liệu tham khảo; danh sách file nộp (code, .pbix, video).

---

## Giải thích các thay đổi so với đề xuất ban đầu

- **Gộp "chủ đề phân tích" + "mục tiêu" + "đối tượng sử dụng" vào Chương 1.** Ba ý này cùng trả lời yêu cầu ở mục 2 của đề. Để chung một chương thì giáo viên đọc là thấy ngay. Riêng "tổng quan dữ liệu" tách thành Chương 2 vì có nhiều bảng profiling.
- **Thêm mục "Câu hỏi nghiệp vụ" (1.4).** Đề yêu cầu rõ phần này. Đánh mã Q1, Q2… để các chương DW, dashboard và AI tham chiếu lại, chứng minh hệ thống trả lời đúng câu hỏi đặt ra.
- **Thêm "Định nghĩa KPI" (1.5) với 4 trạng thái chuyến.** Chốt định nghĩa từ đầu để dbt (6.2), DAX (9.2) và prompt AI (10.2) dùng cùng một cách tính. Tách riêng nhóm "không có dữ liệu đến" để mẫu số tỷ lệ đúng giờ không bị sai.
- **Tách "quy trình ETL" thành Chương 5 (SSIS) và Chương 6 (dbt).** Đề chấm riêng 3.1 và 3.2, và mỗi phần có nhiều bằng chứng riêng.
- **Đặt thiết kế DW (Ch.4) trước ETL.** Phải chốt grain và dimension trước thì mới biết cần nạp và biến đổi gì. Báo cáo mẫu đặt thiết kế DW sau dbt, nhưng thứ tự đó khó theo dõi.
- **Gộp chiến lược SCD vào mục 4.3, không tách mục riêng.** Dữ liệu tĩnh nên dimension không thay đổi giữa các batch, chỉ cần nêu loại SCD, lý do và cách mở rộng sang Type 2. Phần này trả lời trước câu hỏi về Incremental Load ở Ch.5.
- **Giữ Chương 7 riêng cho kiểm thử.** Kết quả kiểm thử của cả SSIS lẫn dbt nằm cùng một chỗ, giáo viên dễ đánh giá chất lượng dữ liệu.
- **Thêm Chương 8 (EDA) trước Power BI, làm ở tuần 7.** EDA cung cấp giả thuyết (H1, H2…) cho phần chẩn đoán, nên cần làm sớm, trước khi dựng dashboard.
- **Mở rộng 9.4–9.6 thành chuỗi giả thuyết → bằng chứng → insight → khuyến nghị.** Dữ liệu không có cột nguyên nhân trễ, nên phải nói rõ cách đo đóng góp gián tiếp, độ phủ dữ liệu của từng yếu tố, và lưu ý tương quan không phải nhân quả.
- **Thêm mục 10.6 (đánh giá độ tin cậy của AI).** Đề yêu cầu kết quả AI "có khả năng kiểm chứng", nên cần bảng đối chiếu làm bằng chứng.
- **Tách giả định (11.1) khỏi hạn chế (11.2).** Giả định là lựa chọn của nhóm khi xử lý dữ liệu, còn hạn chế là giới hạn của bản thân dữ liệu. Tách ra để người đọc biết KPI phụ thuộc vào những lựa chọn nào.
- **Thêm Chương 13 (Kết luận) và Phụ lục.** Hai phần này ngắn nhưng cần để khép lại báo cáo.
- **Không tách chương "Staging" riêng như báo cáo mẫu.** Nội dung staging đã nằm trong Ch.5 (nạp) và Ch.7 (kiểm tra).
- **Điều chỉnh theo số liệu profiling (`docs/data_profiling.md`).** Các mục 1.5, 2.4, 4.3, 5.3, 7.3, 8.4, 9.4, 11.1, 11.2 thay cụm chung chung bằng số liệu thật. Batch theo tháng giờ New York vì cho 12 batch đều nhau và giữ chuyến cùng weather trong một tháng; sân bay, máy bay gán khóa "Unknown" nhưng giữ `dest`, `tailnum` ở fact; nhóm 1.175 chuyến thiếu dữ liệu đến ghi là giả định, không gọi là chuyển hướng.
- **Lịch theo lớp.** Tuần 6: Ch.1–4 và Full Load vào staging (5.1, 5.2, 5.4); tuần 7: Incremental Load, log, metadata (5.3, 5.5, 5.6) và dbt nạp kho dữ liệu (Ch.6); tuần 8 (Test 2, việc nhẹ): tests, đối chiếu (7.3–7.4), semantic model, kiến trúc AI; tuần 9: dashboard, AI; tuần 10: Ch.11–13 và video; tuần 11 dự phòng. Chi tiết ở `docs/plan.md` và `docs/phan_cong.md`.
- **Thêm mục 5.6 (metadata ETL và audit) trong Chương 5.** Lớp học yêu cầu thiết kế metadata cho ETL và audit, nên đặt cùng chương với phần nạp dữ liệu. Thiết kế bám phân loại của bài giảng lesson 4 (slide 88–111) và tái dùng watermark (5.3), log (5.5) thay vì tạo bảng riêng. Phần audit bao cả dbt để cả hai công cụ ghi vào một chỗ. Đề PDF không nhắc metadata hay audit; mục này đến từ yêu cầu của lớp, và đáp ứng thêm yêu cầu "ghi nhận trạng thái thực thi, số bản ghi, lỗi" của mục 3.1.
- **Kiến trúc đã chốt:** SSIS làm ingestion (CSV → staging), dbt làm transform (staging → DDS/DW); giảng viên đã đồng ý. Đề bài ghi Mage.ai cho phần ingestion, nên mục 3.1 chỉ cần nêu lý do chọn SSIS.
