
# Mô tả việc cho từng thành viên

Tài liệu này cụ thể hóa bảng phân công ở `docs/plan.md` (mục 3 và mục 5). Mỗi người một mảng làm từ đầu đến cuối: code, kiểm thử và chương báo cáo tương ứng. Chi tiết nội dung từng mục báo cáo và bằng chứng cần đưa vào nằm ở `docs/report_outline.md`; thiết kế đã chốt nằm trong báo cáo hiện hành bản Google Docs của nhóm (Chương 1–4).

**Điền tên:** TV1 = ______ · TV2 = ______ · TV3 = ______ · TV4 = ______

> **Cập nhật 30/11/2026.** Đồng bộ với báo cáo Chương 1–4 hiện hành và thêm phần data mining. Những điểm khác so với bản trước:
> - **Data mining (câu hỏi Q9, mục tiêu M7) do TV4 đảm nhận.** Làm ngay được trên CSV (đã có số, thư mục `mining/`); chỉ phải chờ TV2 và TV3 ở các bước nối vào dbt và Power BI.
> - **Fact và dimension đổi theo góp ý của cô** (xem mục TV2): bỏ cờ trạng thái, `flight_count`, giờ gốc, `tailnum`, `dest_code` khỏi `fact_flight`; thêm thành viên suy ra (`is_inferred`). **Code dbt chưa khớp**, TV2 cần căn chỉnh (mốc **M2c**).
> - **AI đọc số liệu từ Power BI** qua `executeQueries`: **đã kiểm chứng 07/12/2026** trên dataset nhóm bằng tài khoản TV4 (HTTP 200, 336.776 / 0,7553 / 0,0245); TV2 chuyển sang viết SQL đối chiếu độc lập thay vì "bộ truy vấn KPI cho AI"; TV3 đã publish dataset lên Power BI Service.
> - **Cập nhật 07/12/2026:** TV1 (Incremental Load cả 5 bảng, lịch SSIS), TV2 (căn chỉnh dbt M2c, `mart_day_features` trong dbt, audit dbt; commit `3ea6a20`), TV3 (mô hình Power BI trên kho mới, publish workspace nhóm) đã giao phần lớn việc ở các mục bên dưới. Phần "Trạng thái" của từng người đã được sửa theo đó; các bảng việc cũ còn lại giữ làm lịch sử.
> - **Báo cáo hiện hành là bản trên Google Docs của nhóm**; `report.md` không còn cập nhật. Link: **[CẦN BỔ SUNG: dán link Google Docs]**. Chương 1–4 chỉ nằm ở đó, không nằm trong repo.
> - Các bảng lịch theo tuần bên dưới là **lịch gốc**; việc mới sắp theo phụ thuộc ở mục "Việc mới" và `docs/plan.md` mục 5.2.

## Quy ước chung

- **Số liệu trong báo cáo phải do code hoặc truy vấn tính ra**, không ước lượng. Bằng chứng (ảnh chụp, bảng) lấy từ lần chạy thật.
- **Không sửa tệp trong `data/`.** Kết quả xử lý ghi ra nơi khác.
- **Không viết tay file `.dtsx` của SSIS**; làm bằng giao diện và ghi lại các bước.
- **Khóa API, chuỗi kết nối để trong `.env`**, không đưa lên git.
- **Đổi tên hoặc xóa cột của bảng đã chốt (Chương 4, mục 4.4.1)** phải báo cho các mảng dùng bảng đó. Thêm cột thì không ảnh hưởng.
- **Viết nháp chương của mình vào một file riêng** trong `docs/report/` (ví dụ `chuong_5.md`), rồi người điều phối chèn vào file Word hiện hành (sau mục lục, cập nhật mục lục), để không ai sửa đè lên nhau. *(Đề xuất, nhóm có thể chọn cách khác.)*
- **Người review** đọc chương và chạy lại phần code của mảng mình duyệt, rồi ghi ý kiến.

**Tiêu chí hoàn thành một mảng:** code chạy lại được từ đầu; số liệu kiểm tra được bằng truy vấn; chương báo cáo có đủ bằng chứng theo cột "Bằng chứng" của outline; người review đã duyệt.

---

## Thứ tự thực hiện và ai chờ ai

Lịch bám tuần học của lớp: tuần 6 nạp dữ liệu vào staging; tuần 7 nạp từ staging sang kho dữ liệu (DDS) và thiết kế metadata cho ETL và audit; tuần 8 có Test 2 nên chỉ làm việc nhẹ; tuần 9 làm báo cáo và dashboard.

### Ai làm độc lập được ngay

| Người | Bắt đầu ngay, không cần chờ ai                                                                          | Bắt đầu chờ ai                                                                          |
| ------- | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| TV1     | Cả mảng SSIS và staging: chỉ cần 5 tệp CSV                                                              | Không chờ ai                                                                              |
| TV2     | Dựng dự án dbt, thử audit dbt (tuần 6)                                                                   | Cần bảng staging đã Full Load của TV1 (M1a, cuối tuần 6) để viết model nạp thật |
| TV3     | Phân tích khám phá bằng pandas trên CSV (tuần 6–7)                                                    | Cần kho dữ liệu bản đầu của TV2 (M2a, cuối tuần 7) để dựng semantic model       |
| TV4     | Tạo key Gemini, thử prompt với KPI tính bằng pandas; thiết kế phần còn lại của `meta` ở tuần 7 | Cần kho dữ liệu của TV2 để lấy KPI thật (từ M2a)                                   |

**TV1 là người mở đường**: mọi mảng khác cuối cùng đều chờ dữ liệu đã nạp. TV3 và TV4 có việc làm sớm mà không phải chờ.

### Mốc bàn giao giữa các bạn

| Mốc | Ai giao   | Ai nhận  | Giao cái gì                                                                           | Hạn          |
| ---- | --------- | --------- | --------------------------------------------------------------------------------------- | ------------- |
| M1a  | TV1       | TV2       | Full Load đủ 5 bảng vào staging, tên bảng staging, bộ bảng `meta` tối thiểu | Cuối tuần 6 |
| M1b  | TV1       | TV2       | Incremental Load, đủ 12 batch, log                                                    | Giữa tuần 7 |
| M2a  | TV2       | TV3, TV4  | Kho dữ liệu bản đầu: dimension và fact (chưa tests)                              | Cuối tuần 7 |
| M2   | TV2       | TV3, TV4  | Kho dữ liệu hoàn chỉnh (tests, docs) và file `.bak`                              | Tuần 8       |
| M3   | TV3, TV4  | Cả nhóm | Dashboard chạy trên kho dữ liệu thật; AI chạy trên KPI thật                     | Cuối tuần 9 |
| M4   | Cả nhóm | Cả nhóm | Chạy lại toàn bộ từ đầu đến cuối trên một máy sạch, quay video            | Tuần 10      |
| M2c  | TV2       | TV3, TV4  | Code dbt và SQL khớp Chương 4 bản mới. **Đã giao** (commit `3ea6a20`, 04/12); còn đối chiếu số dòng bằng `COUNT(*)` trên DW | Xong (còn đối chiếu) |
| M3m  | TV4       | TV3, TV2  | Kết quả data mining sẵn sàng: bảng `mining.*` (đã ghi được từ CSV), số cho mục 8.6–8.9 (đã có). `mart_day_features` đã chạy trong dbt (TV2); còn đổi nguồn đọc sang `dw` bản mới (TV4) | Còn việc của TV4 |

### Việc mới (từ 30/11/2026), sắp theo phụ thuộc

Chưa gán tuần; nhóm chọn tuần. Chi tiết ở `docs/plan.md` mục 5.2.

| # | Việc | Ai | Chờ |
|---|---|---|---|
| N1 | ~~Căn chỉnh code dbt và SQL với Chương 4 bản mới (**M2c**)~~ **Xong** (`3ea6a20`); còn `COUNT(*)` và nhãn nhóm tuổi | TV2 | — |
| N2 | Data mining trên CSV, viết mục 8.6–8.9 (số đã có ở `mining/output/`) | TV4 | Không |
| N3 | ~~Model dbt `mart_day_features`~~ **Xong**: đã nằm ở `nyc_flights_dbt/models/marts/mining/` kèm test `assert_mart_day_features` | TV2 | — |
| N4 | Schema `mining` (`sql/23`) và script Python ghi `mining.*` + `meta.event_log` (`--write-sql`): **đã làm xong và kiểm chứng**. Còn lại: đổi nguồn đọc sang `mart_day_features` khi dbt xong (**M3m**) | TV4 | N3 (chỉ cho phần đổi nguồn đọc) |
| N5 | ~~Semantic model, DAX, dashboard 1 và 2~~ **Có bản Import đã publish** (07/12); TV3 còn rà soát | TV3 | — |
| N6 | Nối `mining.*` vào semantic model; trang 3 data mining (9.7) | TV3 hoặc TV4 dựng, người kia review | N4, N5 |
| N7 | ~~Publish dataset lên Power BI Service, cấp quyền cho TV4; TV4 thử `executeQueries`~~ **Xong, nghiệm thu 07/12/2026** | TV3, TV4 | — |
| N8 | ~~Viết lớp gọi Power BI trong `ai/`, chuyển mẫu sang DAX, bộ đánh giá 10.6~~ **Xong** (08/12/2026), không có dự phòng SQL. Còn: viết Chương 10 (3.2, 10.1, 10.6) | TV4 | — |
| N9 | SQL đối chiếu độc lập cho KPI (với DAX và với số AI); dbt tests, docs, bảng ngoại lệ | TV2 | N1 |
| N10 | Phần `meta` còn lại: `sql/19`, `sql/20` (phần CSV → staging) **đã xong**; còn ánh xạ staging → dw, ERD, mô tả cột; TV1 chạy lại `sql/17`, `18`, `21`, rồi `19`, `20` | TV4, TV1 | TV2 xác nhận `data_mapping` phần staging → dw |

### Thứ tự các bước (lịch gốc; ■ là tuần làm việc đó)

| #   | Việc                                                                                                                                                                  | Ai           | 6 |  7  | 8 | 9 | 10 | Chờ                                         |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | :-: | :--: | :-: | :-: | :-: | -------------------------------------------- |
| 1   | Đọc và kiểm tra chương đã có nháp của mình (Ch.1–4)                                                                                                       | Mỗi người | ■ |      |    |    |    | Không                                       |
| 2   | Dựng SQL Server; tạo schema `staging`, `dw`, `meta` và bộ bảng `meta` tối thiểu (`package`, `status`, `data_flow`, `event_type`, `event_log`) | TV1          | ■ |      |    |    |    | Không                                       |
| 3   | Tạo key Gemini, xem giới hạn thật                                                                                                                                  | TV4          | ■ |      |    |    |    | Không                                       |
| 4   | SSIS: Full Load 5 bảng vào staging, kiểm tra cơ bản, ghi log (5.1, 5.2, 5.4) (**mốc M1a**)                                                                 | TV1          | ■ |      |    |    |    | Bước 2                                     |
| 5   | Phân tích khám phá bằng pandas (Ch.8)                                                                                                                             | TV3          | ■ |  ■  |    |    |    | Không                                       |
| 6   | Dựng dự án dbt, thử audit dbt; viết model làm sạch trên staging                                                                                                | TV2          | ■ |  ■  |    |    |    | Bước 2; bảng staging từ bước 4         |
| 7   | SSIS: Incremental Load 12 batch, watermark, chạy lại không sinh trùng (5.3, 5.5) (**mốc M1b**)                                                              | TV1          |    |  ■  |    |    |    | Bước 4                                     |
| 8   | Thiết kế phần còn lại của `meta`: `ds_*`, `data_mapping`, `dq_rule`, `dq_reject`, `business_rule`; ERD; viết mục 5.6 phần thiết kế                                                | TV4          |    |  ■  |    |    |    | Tên bảng `meta` tối thiểu từ bước 2 |
| 9   | Ghi audit từ SSIS vào `meta` (5.6 phần SSIS)                                                                                                                      | TV1          |    |  ■  |    |    |    | Bước 7, 8                                  |
| 10  | dbt: model dimension, fact; nạp kho dữ liệu lần đầu (Ch.6) (**mốc M2a**)                                                                                  | TV2          |    |  ■  |    |    |    | Bước 4 (M1a)                               |
| 11  | Thử prompt với KPI tính bằng pandas                                                                                                                                | TV4          |    |  ■  |    |    |    | Bước 3                                     |
| 12  | Ghi audit dbt vào `meta` (5.6 phần dbt)                                                                                                                            | TV2          |    |  ■  | ■ |    |    | Bước 8, 10                                 |
| 13  | dbt tests và dbt docs; đối chiếu sau 12 batch; bảng ngoại lệ; phát hành `.bak` (6.4, Ch.7) (**mốc M2**)                                              | TV2          |    |      | ■ |    |    | Bước 7 (M1b), 10                           |
| 14  | Semantic model và DAX (9.1–9.2) trên kho bản đầu                                                                                                                 | TV3          |    | (■) | ■ |    |    | Bước 10 (M2a)                              |
| 15  | Kiến trúc AI và cơ chế bám số liệu (10.1–10.2)                                                                                                                | TV4          |    |      | ■ |    |    | Bước 11                                    |
| 16  | Hướng dẫn chạy phần SSIS và `meta` (Ch.12)                                                                                                                     | TV1          |    |      | ■ |    |    | Bước 9                                     |
| 17  | Dashboard 1 và 2, insight, khuyến nghị (9.3–9.6)                                                                                                                   | TV3          |    |      |    | ■ |    | Bước 14                                    |
| 17b | SQL đối chiếu độc lập cho KPI; kiểm tra measure DAX bằng SQL                                                                                                   | TV2          |    |      |    | ■ |    | Bước 13 (M2), 14                           |
| 18  | Tóm tắt, giải thích, hỏi đáp bằng AI (10.3–10.5)                                                                                                              | TV4          |    |      |    | ■ |    | Bước 13 (M2), 15, 17b                      |
| 19  | Đánh giá độ tin cậy của AI (10.6)                                                                                                                               | TV4          |    |      |    |    | ■ | Bước 18                                    |
| 20  | Viết Ch.11–13, chạy lại toàn bộ, quay video, ghép báo cáo (**mốc M4**)                                                                                 | Cả nhóm    |    |      |    |    | ■ | Bước 17, 18                                |

Tuần 8 có Test 2 nên chỉ giao việc nhẹ (tests, đối chiếu, thiết kế). Tuần 11 chỉ dự phòng: sửa theo góp ý, nộp. Bảng này là lịch gốc; các việc mới ở trên (M2c, data mining, Power BI Service) chưa có trong bảng.

**Đường găng** (việc nào trễ là cả nhóm trễ): bước 4 (M1a) → 10 (M2a) → 14 → 17 → 20.

---

## TV1 – SSIS, staging và metadata

**Người review:** TV2

### Trạng thái (theo repo, 07/12/2026)

- SSIS và staging: đã làm và kiểm chứng (audit v2: 30 PASS, 5 WARN, 0 FAIL; thử lỗi và chạy lại đã đạt).
- Đã giao thêm: Incremental Load cho cả 5 bảng staging, lịch chạy SSIS, `sql/22_sync_reference_data.sql`, đọc ngưỡng R4 từ metadata (commit `4a3afc5`, `docs/BAN_GIAO_DONG_BO_TV1.md`).
- Còn lại: chạy lại `sql/18`, `21`, rồi `19`, `20` trên DB của TV1; gắn `rule_key` vào `usp_quality_audit`; viết Chương 5; tổng hợp 11.3, 11.4, 12.1, 12.3 và viết Chương 13.

### Báo cáo

- **Chủ chương:** Chương 3 (kiến trúc) đã có bản nháp, TV1 đọc, kiểm tra và chịu trách nhiệm.
- **Viết:** Chương 5 (5.1–5.5: package, Full Load, Incremental Load, kiểm tra khi nạp, log và chạy lại; và audit phía SSIS trong 5.6), phần SSIS ở mục 12.2 (hướng dẫn chạy), hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của mảng mình. Phần thiết kế `meta` của mục 5.6 do TV4 viết. Ngoài ra TV1 tổng hợp mục 11.3, 11.4, 12.1 (yêu cầu môi trường) và 12.3 (xử lý sự cố) từ các bạn, viết Chương 13 (Kết luận), và là người điều phối (đề xuất, xem Việc chung).

### Đầu vào đã có

- 5 tệp CSV và `docs/data_profiling.md`.
- Bảng vấn đề dữ liệu ở Chương 2 (chữ `NA`, giờ HHMM, giá trị 2400, UTC và giờ New York…).
- `docs/plan.md` mục 4 (SQL Server dùng chung) và thiết kế sơ bộ schema `meta` trong `docs/report_outline.md` (dưới bảng Chương 5).

### Việc cần làm

1. **Tuần 6:** dựng SQL Server, tạo database với các schema `staging`, `dw`, `meta` và **bộ bảng `meta` tối thiểu** (`package`, `status`, `data_flow`, `event_type`, `event_log`) để SSIS có chỗ ghi log và watermark. Chốt quy ước đặt tên và tên bảng staging, báo TV2 và TV4.
2. **Tuần 6:** tạo bảng staging và package SSIS **Full Load** cả 5 tệp CSV; thực hiện 3 kiểm tra của pipeline (trước, trong, sau khi nạp) và chạy 5 quy tắc chất lượng R1–R5 ở mục 5.4 của `docs/report_outline.md` (chỉ dòng không ép được kiểu bị tách ra bảng lỗi; ở staging các quy tắc chỉ ghi nhận, không từ chối, việc từ chối do dbt); ghi log trạng thái, số dòng, lỗi. Bàn giao cho TV2 cuối tuần 6 (mốc **M1a**).
3. **Tuần 7:** **Incremental Load** cho flights và weather: batch theo tháng, watermark theo `year/month/day` (giờ New York), nạp weather trước flights; chạy lại không sinh dòng trùng; kiểm tra đủ 12 batch (mốc **M1b**, giữa tuần 7).
4. **Tuần 7:** ghi audit từ SSIS vào `meta` (mục 5.6 phần SSIS), dùng thiết kế `meta` đầy đủ của TV4.
5. **Tuần 8:** viết hướng dẫn chạy phần SSIS và `meta` (mục 12.2), hỗ trợ chạy lại.
6. **Tuần 9–10:** tổng hợp mục 11.3, 11.4, 12.1, 12.3 từ các bạn; viết Chương 13 (Kết luận); ghép báo cáo và kiểm tra danh sách sản phẩm nộp (xem Việc chung).

### Sản phẩm phải nộp

- Script SQL tạo staging và các bảng `meta` tối thiểu; project SSIS; hướng dẫn từng bước trên giao diện.
- Ảnh Control Flow, Data Flow; bảng 12 batch (khoảng thời gian, số dòng nạp); nội dung watermark trước và sau; ảnh `event_log` và `data_flow` sau một lần chạy.
- Số dòng staging khớp với nguồn (336.776, 26.115, 3.322, 1.458, 16).
- Bảng kiểm tra của pipeline và quy tắc R1–R5 ↔ kết quả, số dòng lỗi bị tách (dự kiến 0 dòng lỗi trên dữ liệu này).

### Cần chú ý

- **Đã chốt:** SSIS đổi `NA` thành NULL và ép kiểu khi nạp vào staging. Nếu giảng viên yêu cầu giữ chuỗi thô thì chuyển bước này sang dbt.
- Giá trị xấu giữ nguyên ở staging (`wind_speed` = 1.048,36, giờ 2400); dbt từ chối dòng weather có `wind_speed` bất thường (quy tắc R4, ghi vào `meta.dq_reject`), còn giờ HHMM giữ nguyên.
- LSET là mốc trích xuất thành công gần nhất, CET là mốc trích xuất hiện tại; dùng làm watermark ở bảng `data_flow`.
- Giữ nguyên tên bảng `meta` tối thiểu để TV4 mở rộng thêm các bảng còn lại.

### Giao cho người khác

- **TV2:** M1a (Full Load 5 bảng và tên bảng staging) cuối tuần 6; M1b (đủ 12 batch) giữa tuần 7.
- **TV4:** tên và cấu trúc các bảng `meta` tối thiểu đã tạo (từ tuần 6) để TV4 thiết kế phần còn lại.

---

## TV2 – dbt và Data Warehouse

**Người review:** TV3

### Trạng thái (theo repo, 07/12/2026)

**Đã giao (commit `3ea6a20`, 04/12):** căn chỉnh dbt với báo cáo (M2c): `fact_flight` bỏ cờ trạng thái và cột cũ, `dim_plane`/`dim_airport` có `is_inferred`, `dim_flight_status` có `is_departed`, hai view sân bay đã là model; **`mart_day_features` đã nằm trong dbt** (`models/marts/mining/`) kèm test `assert_mart_day_features`; thêm test mới (`nyc_flights_dbt/tests/`); audit dbt ở `scripts/run_dbt_audit.py`, `scripts/read_dbt_audit.py`; `sql/24_dbt_fact_test_failure.sql`.

**Còn lại / chưa kiểm:** nhãn nhóm tuổi (code New/Medium/Old, báo cáo "mới/trung bình/cũ"); đối chiếu số dòng bằng `COUNT(*)`; dbt docs và lineage; SQL KPI độc lập để đối chiếu DAX và số AI; gửi `dw` bản mới (`.bak` hoặc CSV từng bảng) cho TV4; Chương 6, 7. Chưa tự chạy lại `dbt run`/`dbt test` để xác nhận kết quả.

### Báo cáo

- **Chủ chương:** Chương 4 (thiết kế DW) đã có bản nháp, TV2 đọc, kiểm tra và chịu trách nhiệm; các quyết định thiết kế đã chốt.
- **Viết:** Chương 6 (dbt và nạp DW), Chương 7 (kiểm thử chất lượng dữ liệu), phần audit phía dbt trong mục 5.6, phần dbt ở mục 12.2, hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của mảng mình.

### Đầu vào đã có

- Thiết kế ở Chương 4: grain, 7 dimension, `fact_flight` (cột, kiểu dữ liệu, ràng buộc nhất quán, bảng kiểm tra sau khi nạp).
- Định nghĩa trạng thái chuyến và KPI ở Chương 1; bảng vấn đề dữ liệu ở Chương 2 (báo cáo: link ở đầu tài liệu).
- Staging từ TV1 (đã nạp xong: Full Load và Incremental Load).

### Việc cần làm ngay (theo thứ tự)

1. **Căn chỉnh code dbt với Chương 4 bản mới (mốc M2c):** bảng 9 việc ở mục "Căn chỉnh code dbt" bên dưới (việc 4 đã xong). Làm trước vì TV3 dựng semantic model theo tên bảng và cột này.
2. **Đưa `mart_day_features` vào dbt và chạy:** TV4 đã chuẩn bị sẵn, xem mục "Việc với data mining" bên dưới. **Không phải chờ việc 1.**
3. **Audit dbt:** ghi mỗi lần chạy vào `meta.event_log` (hook `on-run-end` đọc biến `results`; nếu adapter không hỗ trợ thì đọc `target/run_results.json`); ghi dòng weather bị từ chối vào `meta.dq_reject` (quy tắc R4; hiện `stg_weather.sql` mới chỉ lọc trong model); đọc ngưỡng nghiệp vụ (15 phút, nhóm tuổi) từ `meta.business_rule`. Cần các bảng `meta` của TV4 (`sql/17`, `18`). Thiết kế ở mục 5.6 của báo cáo (xem `docs/report_outline.md`). **Hiện chưa có trong code.**
4. **dbt tests và dbt docs:** test cho các ràng buộc ở mục 4.4.4 và cho các dimension mới; chạy `dbt docs generate` và chụp lineage. Đối chiếu số dòng bằng `COUNT(*)` (bảng ở mục 4.6) và lập bảng ngoại lệ.
5. **Xuất `dw` cho TV3 và TV4:** file `.bak`; thêm CSV từng bảng nếu `.bak` không khôi phục được trên máy khác (bản `.bak` của SQL Server 2022 từng không khôi phục được trên Azure SQL Edge của TV4). Báo TV3 và TV4 khi xong (mốc **M2**).
6. **SQL đối chiếu độc lập cho KPI** (theo bảng KPI ở mục 4.4.3): để so với measure DAX của TV3 và số AI lấy từ Power BI. Làm sau khi TV3 có measure.

### Căn chỉnh code dbt với Chương 4 bản mới (mốc M2c)

Chương 4 đã sửa theo góp ý của cô; code dbt cần sửa cho khớp. Danh sách đã được đối chiếu với code ngày 30/11/2026 (sau commit `e0102a9`); TV2 kiểm lại trước khi sửa. Trạng thái lúc đó: việc 4 **đã làm** (commit `58c9072`), các việc còn lại **chưa làm**:

| # | Việc | Căn cứ ở báo cáo |
|---|---|---|
| 1 | `fact_flight.sql`: bỏ `flight_count`, 4 cờ trạng thái, cột giờ gốc (`dep_time`, `arr_time`, `sched_arr_time`), `tailnum`, `dest_code`; giữ `flight_number`, `sched_dep_time` | 4.4.1 |
| 2 | `dim_plane`, `dim_airport`: thêm thành viên suy ra và cột `is_inferred` (721 số đăng ký, 4 mã sân bay); kỳ vọng 4.044 và 107 dòng | 4.3.5, 4.3.6, 4.3.10 |
| 3 | `dim_flight_status`: đổi tên cột theo báo cáo (`is_departed`, `has_arrival_data`) | 4.3.8 |
| 4 | **Đã làm** (commit `58c9072`): hai view `dim_origin_airport`, `dim_dest_airport` đã là model dbt. Còn thiếu: mô tả và test trong `schema.yml` | 4.5 |
| 5 | Viết lại test `assert_flight_consistency` (đã có trong `tests/`, nhưng đang dùng `flight_count`, `is_cancelled`, `is_late`... sắp bị bỏ) theo `dim_flight_status` và các ràng buộc ở 4.4.4 | 4.4.4 |
| 6 | Nhãn nhóm tuổi: báo cáo ghi "mới / trung bình / cũ", code đang là New/Medium/Old; thống nhất rồi sửa một bên | 4.3.6 |
| 7 | `stg_weather.sql`: hiện lọc `wind_speed` > 200 ngay trong model và chưa ghi `meta.dq_reject`; sửa theo quy tắc R4 | 5.4, 6.2 |
| 8 | Các script SQL liên quan (`sql/13`, `sql/07`) cập nhật cho khớp | — |
| 9 | Đối chiếu bằng `COUNT(*)`: `dim_airport` 107, `dim_plane` 4.044, `dim_weather` 26.115; trạng thái 247.246; 80.100; 1.175; 8.255; `weather_key` = −1 là 1.556; `plane_key` = −1 là 2.512 | 4.6 |

Khi xong, báo TV3 và TV4 (tên cột và bảng là cam kết ở Chương 4).

### Việc với data mining: TV4 đã chuẩn bị sẵn, TV2 chỉ làm phần dbt

**Bối cảnh (đọc phần này trước).** Nhóm làm thêm phần data mining để lấy điểm cộng của cô: chia 365 ngày vận hành thành các nhóm giống nhau, rồi xem nhóm "xấu" có trùng với ngày bất thường ở Q8 không (câu hỏi Q9, mục tiêu M7; báo cáo mục 8.6–8.9, đã có outline). Để làm được, Python cần **một bảng mỗi ngày một dòng** (số chuyến, tỷ lệ hủy, tỷ lệ trễ, thời tiết trung bình trong ngày). Theo quy ước "mọi bảng `dw` đều do dbt nạp", bảng này là một model dbt tên `mart_day_features`.

**TV4 đã làm sẵn** (thư mục `mining/dbt_draft/`, nằm ngoài dự án dbt của TV2):

| Tệp | Là gì |
|---|---|
| `README.md` | Hướng dẫn cho TV2: làm gì, kết quả mong đợi, đã kiểm chứng gì |
| `mart_day_features.sql` | Model (có chú thích từng định nghĩa ở đầu tệp) |
| `mart_day_features.yml` | Đoạn mô tả và test để dán vào `schema.yml` |
| `assert_mart_day_features.sql` | Test tùy chỉnh (đủ 365 ngày, tổng chuyến khớp `fact_flight`, tỷ lệ trong [0, 1]) |

TV4 đã chạy thử SQL này trên `dw` hiện tại: ra 365 dòng, tổng 336.776 chuyến, 364 ngày khớp từng ngày với số tính từ CSV; test đạt với dữ liệu đúng và bắt được lỗi khi cố tình làm hỏng. **Chưa chạy bằng chính dbt.**

**TV2 làm** (dự kiến ngắn nếu không phát sinh): chép ba tệp vào dự án theo bảng trong `README.md`, chạy `dbt run --select mart_day_features` và `dbt test --select mart_day_features assert_mart_day_features`, đối chiếu với kết quả mong đợi trong README, rồi review logic. Model chỉ dùng các cột không đổi giữa `dw` bản cũ và bản mới (kể cả sau khi TV2 bỏ các cờ khỏi `fact_flight`), nên **không phải chờ** xong M2c mới làm được. Nếu TV2 đổi tên `status_code` hoặc các cột `obs_*` thì báo TV4.

**TV2 không phải làm:** schema `mining` (`sql/23_mining_schema.sql`) và script Python; đó là phần của TV4.

### Sản phẩm phải nộp

- Dự án dbt; ảnh `dbt run`, `dbt test`, lineage và trang dbt docs.
- Bảng lớp model ↔ materialization, bảng biến đổi ↔ lý do, số dòng mỗi bảng DW, bảng test ↔ model ↔ kết quả, bảng ngoại lệ.
- File `.bak` của DW cho TV3 và TV4.
- Bộ truy vấn SQL KPI độc lập; bảng đối chiếu KPI giữa DAX, SQL và số AI lấy từ Power BI; bảng đối chiếu số dòng bằng `COUNT(*)` (mục 4.6).

### Cần chú ý

- Độ trễ NULL không đổi thành 0.
- `sched_dep_time` giữ nguyên dạng HHMM ở fact (không đổi 2400, không thêm cột đã đổi); fact không còn `dep_time`, `arr_time`, `sched_arr_time`.
- Khóa dimension sinh bằng `ROW_NUMBER`: nếu thành viên của một dimension đổi thì phải nạp lại toàn bộ fact.
- Tên và cột của bảng đã chốt là cam kết với TV3 và TV4: thay đổi phải báo.

### Cần từ người khác

- **TV1:** staging đã nạp xong (Full Load và Incremental Load); cách chạy lại ở `HUONG_DAN_SETUP_VA_CHAY.md`.
- **TV4:** các bảng `meta` để hook audit dbt ghi vào: `sql/17`, `18`, `21` đã có; `sql/19`, `20` (từ điển dữ liệu, ánh xạ CSV → staging) cũng đã có; ánh xạ staging → dw làm sau khi TV2 xong.
- **TV4:** bản nháp `mart_day_features` đã có ở `mining/dbt_draft/` (xem README ở đó); TV2 đưa vào dbt và review.

---

## TV3 – Phân tích khám phá và Power BI

**Người review:** TV4

### Trạng thái (theo repo, 07/12/2026)

- Đã giao (07/12): thích ứng mô hình Power BI với kho mới; `powerbi/dashboard_design/` (`.pbip`, `.pbix` snapshot Import, 44 measure); publish lên workspace **NYC Flights BI - Nhóm 2**, dataset ID `b85123da-a390-447f-a5f6-afe16153a0b7`, cấp Read + Build cho TV4 (`docs/BAN_GIAO_POWER_BI_TV4.md`, `docs/BAN_GIAO_TV3.md`).
- **Đã nghiệm thu API 07/12/2026** bằng tài khoản TV4: HTTP 200, 336.776 / 0,7553 / 0,0245.
- Còn lại: trang data mining 9.7 (chưa kiểm tra), insight và khuyến nghị, Chương 8.1–8.5 và 9, cấu hình refresh định kỳ trên Service (cần nguồn và gateway).

### Báo cáo

- **Chủ chương:** Chương 1 (KPI ở mục 1.5 và các ngưỡng ở mục 1.4) đã có bản nháp, TV3 đọc, kiểm tra và chịu trách nhiệm; cả nhóm cùng duyệt các mục còn lại của Chương 1.
- **Viết:** Chương 8 mục 8.1–8.5 (EDA; TV4 viết 8.6–8.9 về data mining), Chương 9 (Power BI: semantic model, DAX, hai dashboard, insight, khuyến nghị; trang 3 data mining ở 9.7 dựng cùng TV4), mục 11.1–11.2 (giả định và hạn chế của dữ liệu), phần Power BI ở mục 12.2 (cách mở file `.pbix` và nối với kho dữ liệu), hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của Power BI.
- **Nhớ đưa vào Chương 9:** bảng câu hỏi Q1–Q9 ↔ trang dashboard (cột "Trang" đã bỏ khỏi Chương 1, hiện còn ở `plan.md`).

### Đầu vào đã có

- 5 tệp CSV; Chương 1 (Q1–Q9, KPI, ngưỡng); Chương 4 (cột của bảng fact và các dimension).
- Kho dữ liệu `dw` từ TV2: hiện đã nạp đủ nhưng theo thiết kế cũ; bản đúng thiết kế mới sau mốc M2c; trước đó làm trên CSV bằng pandas.

### Việc cần làm ngay (theo thứ tự)

1. **Đọc Chương 1 (Q1–Q9, KPI, ngưỡng) và Chương 4 bản mới** (link báo cáo ở đầu tài liệu). Chương 4 đã đổi theo góp ý của cô: fact không còn cờ trạng thái; KPI tính qua `dim_flight_status`.
2. **EDA bằng pandas trên CSV** (mục 8.1–8.5): phân bố độ trễ, theo thời gian, hãng, sân bay, outlier; rút ra giả thuyết có mã (H1, H2…) cho phần chẩn đoán. Làm được ngay, không chờ ai; để script trong `scripts/`.
3. **Semantic model và DAX:** quan hệ fact–dimension, hierarchy, các measure khớp mục 1.5 và 4.4.3. Dựng theo tên bảng và cột ở Chương 4 bản mới; kết nối vào `dw` sau khi TV2 xong căn chỉnh dbt (mốc **M2c**). Chờ bản đó, đừng dựng measure dựa trên các cột cờ trạng thái của fact hiện tại vì sắp bị bỏ.
4. **Dashboard 1 (tổng quan) và Dashboard 2 (chẩn đoán):** Dashboard 1 gồm KPI, xu hướng, phân bố, bộ lọc. Dashboard 2 gồm drill-down, drill-through, các yếu tố đi kèm trễ (thời tiết, giờ bay, hãng, điểm đến, tuổi máy bay) kèm số liệu định lượng.
5. **Trang 3 data mining (mục 9.7):** **bắt đầu được ngay** với các tệp CSV trong `mining/output/` (cách nối với `dim_date` ở `mining/README.md` mục 5), không phải chờ TV2 hay TV4. TV4 cung cấp bảng và nội dung; TV3 hoặc TV4 dựng, người kia review. Khi `dw` bản mới xong, chuyển sang đọc bảng ở schema `mining` nếu nối được.
6. **Publish lên Power BI Service và cấp quyền cho TV4:** **xong** (07/12), TV4 đã nghiệm thu API. Nếu publish thành semantic model mới thì báo TV4 dataset ID mới.
7. **Insight và khuyến nghị:** theo mẫu giả thuyết, số liệu, kết luận, lưu ý tương quan không phải nhân quả; rồi khuyến nghị cho từng đối tượng.
8. **Review phương pháp data mining của TV4** (mục 8.6–8.9): cách chia huấn luyện/kiểm tra theo thời gian, cách chọn số nhóm, cách diễn giải (chỉ nói mối liên hệ).

### Sản phẩm phải nộp

- Script hoặc notebook EDA (để trong `scripts/`); file `.pbix`.
- Ảnh Model view, dashboard, drill-down; bảng measure ↔ DAX ↔ ý nghĩa; bảng yếu tố ↔ cách đo ↔ độ phủ ↔ kết quả; bảng insight ↔ câu hỏi ↔ số liệu; bảng khuyến nghị.

### Cần chú ý

- **Q6** so thời tiết với trễ cất cánh và hủy (thời tiết chỉ đo ở sân bay đi), không dùng độ trễ khi đến.
- **Q7** chỉ phân tích được cho 4 hãng (DL, UA, US, WN); khi báo cáo kèm số chuyến mỗi nhóm và khoảng tin cậy 95% của chênh lệch.
- Nhóm tuổi máy bay phủ 82,80% chuyến; tính tuổi và nhóm tuổi theo Chương 4.
- AI lấy số từ chính semantic model, nên DAX là định nghĩa gốc của KPI; TV2 đối chiếu measure DAX bằng SQL độc lập. Fact không còn các cột cờ trạng thái: KPI tính qua `dim_flight_status` (Chương 4).

### Cần từ người khác

- **TV2:** `dw` đúng thiết kế mới (M2c) và `.bak` hoặc CSV từng bảng (M2); tên cột đã chốt ở Chương 4 để làm song song.
- **TV2:** kiểm tra các measure DAX bằng truy vấn SQL độc lập để đối chiếu kết quả.
- **TV4:** bảng `mining.*` và nội dung trang 3 (từ mốc M3m).

---

## TV4 – Generative AI, metadata và data mining

**Người review:** TV1 (AI và `meta`); TV3 (phương pháp và trang Power BI của data mining); TV2 (model `mart_day_features`)

### Trạng thái (theo repo, 07/12/2026)

- `meta` mở rộng: `sql/17`, `18`, `19`, `20`, `21` đã xong và kiểm chứng; chưa có ánh xạ staging → dw, ERD, bảng mô tả cột.
- AI: **xong về code** (08/12/2026): đọc số liệu qua Power BI `executeQueries` (`ai/powerbi.py`, `ai/dax_templates.py`; T1–T8 và T10 data mining; đã xóa T9 và toàn bộ nguồn SQL); số DAX khớp CSV gốc (386 giá trị, 0 lệch; `docs/DOI_CHIEU_DAX_CSV.md`); 333 test đạt. Kết quả đánh giá 10.6 (chạy lại đầy đủ 08/12/2026 với prompt đã chốt, Gemini `gemini-3.5-flash-lite`): bộ chính 28/28, tập giữ lại 8/8 (cả hai **lạc quan**, đã dùng để sửa lỗi), bộ data mining 7/7 sau khi sửa prompt (lạc quan; lần đầu với mẫu T10 có mô tả nhóm đúng 5/7, hai câu sai do prompt làm Gemini bỏ lưu ý bắt buộc và đã sửa), **bộ 8 câu mới viết trước khi chạy 8/8 (khách quan)**; mọi số Gemini nêu đều khớp facts. Chi tiết: `ai/eval/TONG_HOP.md`. `ai/` đã bỏ khỏi `.gitignore` (chưa commit).
- Data mining: script chạy trên CSV có số (`mining/`), `sql/23` và ghi `mining.*` đã kiểm chứng; `mart_day_features` đã có trong dbt (TV2). Chưa đổi nguồn đọc của `day_clusters.py`, `threshold_sensitivity.py`; chưa viết mục 8.6–8.9.

### Báo cáo

- **Chủ chương:** Chương 2 (tổng quan dữ liệu) đã có bản nháp, TV4 đọc, kiểm tra và chịu trách nhiệm.
- **Viết:** Chương 10 (kiến trúc tích hợp, cơ chế bám số liệu, tóm tắt, giải thích, hỏi đáp, đánh giá độ tin cậy), **mục 8.6–8.9 (data mining) và phần nội dung trang 9.7**, **phần thiết kế `meta` của mục 5.6** (ERD, bảng mô tả cột), phần AI ở mục 12.2, hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của AI.

### Đầu vào đã có

- Thiết kế GenAI ở `docs/plan.md` mục 6.
- Định nghĩa KPI và Q1–Q9 ở Chương 1; kiến trúc ở Chương 3; thiết kế sơ bộ schema `meta` trong `docs/report_outline.md` (dưới bảng Chương 5).
- Kho dữ liệu từ TV2: bản đầu cuối tuần 7 (M2a), bản hoàn chỉnh tuần 8 (M2); trước đó dùng KPI tính bằng pandas.

### Việc cần làm

1. **Tuần 6:** tạo key Gemini và xem giới hạn thật trong Google AI Studio; trang tài liệu của Google không công bố số cụ thể. Báo nhóm kết quả.
2. **Tuần 7:** thiết kế phần còn lại của schema `meta` theo thiết kế sơ bộ ở outline: các bảng `ds_*` (cấu trúc), `data_mapping`, `dq_rule`; viết DDL, vẽ ERD, viết bảng mô tả cột cho mục 5.6. Nhập 5 quy tắc R1–R5 ở mục 5.4 của outline thành các dòng `dq_rule` (có `target_table`, `target_column`, `threshold`, `valid_from`, `valid_to`); thiết kế thêm bảng `dq_reject` (dòng bị từ chối) và `business_rule` (tham số nghiệp vụ như ngưỡng 15 phút). Giữ nguyên các bảng `meta` tối thiểu TV1 đã tạo; bàn giao DDL cho TV1 và TV2.
3. **Tuần 7–8:** viết hàm gọi mô hình với nhà cung cấp và tên model đặt qua biến môi trường; có cache và thử lại khi gặp lỗi 429; phương án dự phòng khi hết quota. Thử prompt với KPI tính bằng pandas.
4. **Tuần 8–9:** lấy số liệu từ Power BI qua API `executeQueries` (dataset nhóm `b85123da-a390-447f-a5f6-afe16153a0b7`). **Xong** (08/12/2026): lớp gọi `ai/powerbi.py` (token qua `az`; giới hạn API: 1 truy vấn mỗi lần gọi, 1 bảng mỗi truy vấn, 100.000 dòng, 15 MB, 120 lần mỗi phút; `INFO.*` không dùng được), mẫu DAX T1–T8, đối chiếu CSV. Không có dự phòng SQL. Không commit token.
5. **Tuần 9:** tóm tắt tự động, giải thích xu hướng và biến động; hỏi đáp bằng mẫu truy vấn có sẵn (text-to-SQL là tùy chọn).
6. **Tuần 10:** kiểm tra sau khi sinh: tách các số trong câu trả lời và đối chiếu với số thật; lập bảng đối chiếu cho mục 10.6.
7. **Data mining, bước 1 (đã có số trên CSV):** `mining/day_clusters.py` (phân cụm ngày) và `mining/delay_classifier.py` (phân loại chuyến trễ), kết quả ở `mining/output/`, chạy lại ra cùng kết quả. Viết mục 8.6–8.9 và nội dung 9.7 bằng số này; ghi rõ cấu trúc nhóm yếu (silhouette 0,36), quy tắc "nhóm trễ nhiều" đặt sau khi xem kết quả, và chỉ nói mối liên hệ.
8. **Data mining, bước 2 (đã viết bản nháp):** model dbt `mart_day_features` + test đã có ở `mining/dbt_draft/` (kèm README cho TV2), SQL đã chạy thử khớp kết quả từ CSV. Còn lại: hỗ trợ TV2 đưa vào dbt; sau khi dbt chạy xong thì chạy lại hai script trên `dw` và đối chiếu số với bản chạy trên CSV.
9. **Data mining, bước 3 (đã xong và kiểm chứng):** `sql/23_mining_schema.sql` (schema `mining`, 5 bảng, đăng ký 2 gói trong `meta.package`) đã chạy thật trên container; hai script ghi kết quả bằng `--write-sql` (module `mining/sql_writer.py`): truncate-and-load trong một giao dịch, ghi `meta.event_log` (START rồi END hoặc ERROR). Đã kiểm chứng: số dòng 364, 6, 7, 3, 13; nội dung khớp CSV; chạy lại lần 2 không trùng; cố tình gây lỗi thì hoàn tác và ghi ERROR. Cần biến môi trường `SQL_MINING_USER`, `SQL_MINING_PASSWORD` (xem `.env.example`). Còn lại: đổi nguồn đọc sang `mart_day_features` khi TV2 xong dbt. `scikit-learn` đã thêm vào `requirements.txt`. Hướng dẫn chạy (macOS/docker đã kiểm chứng; SSMS/Windows chưa chạy thử): `mining/README.md`.
10. Phối hợp TV3 nối `mining.*` vào semantic model và dựng trang 9.7.
11. ~~Cho AI đọc được kết quả mining qua semantic model~~ **Xong**: mẫu T10 đọc hai bảng `Cluster Profile` và `Classifier Metrics` của trang Data Mining (bảng được nhúng từ CSV của `mining/output`, không tự cập nhật); prompt chỉ dùng "liên quan/đi cùng", cấm "dự báo" và nhân quả; bộ câu hỏi `ai/eval/cases_mining.json`.
12. **Phần `meta` còn lại:** `sql/19` (`ds_table`, `ds_column`, nạp tự động từ danh mục SQL Server) và `sql/20` (`data_mapping`, phần CSV → staging) **đã xong và kiểm chứng** (40 bảng, 357 cột, 53 dòng ánh xạ; `sql/21` 24 PASS). `sql/18` và `sql/21` có đổi (thêm danh mục `Mining`, `result`; thêm kiểm tra) nên TV1 chạy lại 18, 21 rồi 19, 20; trong `sql/19` sửa hai dòng `@stage_db`, `@dw_db` nếu staging hoặc dw nằm ở database khác. Còn lại: ánh xạ staging → dw (sau khi TV2 xong M2c và xác nhận; chạy lại `sql/19` sau mỗi lần dbt đổi cấu trúc dw), ERD và bảng mô tả cột cho mục 5.6.

### Nguồn dữ liệu của script mining: hiện tại và đích

Báo cáo (mục 3.2 và 4.6) ghi mining đọc dữ liệu từ `dw`. **`delay_classifier.py` đã đọc được từ `dw`** (`--source dw`, đã kiểm chứng); **hai script còn lại hiện vẫn đọc CSV** trong `data/`, nên còn lệch với báo cáo. Việc chuyển nguồn đọc là việc của **TV4**; TV2 không sửa script Python.

| Script | Hiện đọc từ | Đích (theo báo cáo) | Điều kiện để chuyển |
|---|---|---|---|
| `day_clusters.py` | CSV | Bảng `mart_day_features` trong `dw` | TV2 chạy được model bằng dbt (bản nháp ở `mining/dbt_draft/`) |
| `threshold_sensitivity.py` | CSV | Cùng `mart_day_features` (đủ số chuyến, tỷ lệ hủy, tỷ lệ đúng giờ) | Như dòng trên |
| `delay_classifier.py` | CSV (mặc định) hoặc `dw` (`--source dw`) | `fact_flight` nối các dimension (mức từng chuyến; **không** qua `mart_day_features`) | **Đã làm và kiểm chứng** trên `dw` hiện tại: dữ liệu giống hệt CSV, kết quả giống hệt từng chữ số. Còn lại: chạy lại khi `dw` bản mới (mốc M2c) |

Phân biệt để khỏi nhầm:
- `mart_day_features` (SQL cho dbt) **đã đọc từ `dw`**; TV2 chỉ đưa vào dbt và chạy.
- `sql/23_mining_schema.sql` **không đọc dữ liệu**: chỉ tạo bảng trống chứa kết quả. Python ghi kết quả vào các bảng đó.
- Khi chuyển nguồn: chạy lại hai script với `--write-sql` và so với kết quả từ CSV (`mining/output/`). Kỳ vọng khớp; nếu lệch phải tìm nguyên nhân trước khi cập nhật số trong báo cáo.

### Sản phẩm phải nộp

- DDL và ERD của schema `meta`; bảng mô tả cột cho mục 5.6.
- Mã Python của thành phần AI; mẫu prompt; ví dụ đầu vào → đầu ra cho tóm tắt và giải thích; ảnh demo hỏi đáp.
- Mã nguồn `mining/` và kết quả `mining/output/`; `sql/23_mining_schema.sql`; bản nháp model dbt `mart_day_features` (`mining/dbt_draft/`); bảng cho mục 8.6–8.9 (số nhóm ↔ silhouette, hồ sơ nhóm, nhóm × ngày Q8, AUC theo nhóm đặc trưng, mức quan trọng).
- Bảng đối chiếu: số AI nêu so với số thật, đúng hay sai.

### Cần chú ý

- Không gửi thông tin cá nhân hay khóa lên dịch vụ; điều khoản gói miễn phí của Gemini cho phép Google dùng nội dung gửi lên để cải thiện sản phẩm.
- Khóa API chỉ ở `.env`.
- KPI AI dùng chính là measure DAX của TV3 (lấy qua `executeQueries`); đã đối chiếu với CSV gốc bằng pandas; SQL độc lập của TV2 là bổ sung (không bắt buộc).
- Data mining chỉ nêu mối liên hệ: không viết "do/gây ra", không gọi là dự báo. Không chỉnh số nhóm để kết quả đẹp hơn.
- AUC của mô hình phân loại dao động khoảng ±0,002 giữa các hạt giống (đo trên 6 hạt giống), nên **chỉ báo cáo đến 2 chữ số thập phân** (khoảng 0,62 / 0,64 / 0,69). Bản báo cáo hiện ghi 3 chữ số (0,625 / 0,639 / 0,686) cần sửa; số mức quan trọng cũng nên làm tròn 2 chữ số (khoảng 0,09 / 0,08 / 0,04).

### Cần từ người khác

- **TV1:** các bảng `meta` tối thiểu và quy ước đặt tên (tuần 6).
- **TV2:** kho dữ liệu bản mới (hoặc CSV từng bảng nếu `.bak` không khôi phục được trên máy của TV4), review `mart_day_features`, SQL đối chiếu độc lập.
- **TV3:** publish dataset lên Power BI Service và cấp quyền; nối `mining.*` vào semantic model.

---

## Việc chung và người điều phối

### Người điều phối (đề xuất TV1, vì rảnh hơn từ tuần 8; nhóm có thể đổi)

- Ghép báo cáo: gộp các chương mỗi người viết, chuyển sang Word, định dạng, mục lục, danh sách tài liệu tham khảo (mỗi người gửi tài liệu mình dùng).
- Viết **Chương 13 (Kết luận)**: đối chiếu kết quả với các mục tiêu M1–M7 ở mục 1.2, dựa trên kết quả của từng mảng.
- Kiểm tra danh sách sản phẩm nộp bên dưới trước khi nộp.
- Điều phối quay video demo (mốc M4) và ghi link, các mốc thời gian ở mục 12.4.

### Các mục báo cáo cuối do nhiều người đóng góp

| Mục                           | Người tổng hợp                                                                 | Mỗi người đóng góp                                      |
| ------------------------------ | ---------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 11.3 Hạn chế của hệ thống | TV1                                                                                | TV1, TV2, TV3, TV4 viết hạn chế của mảng mình           |
| 11.4 Hướng phát triển      | TV1 (người điều phối)                                                         | Mỗi người viết hướng phát triển của mảng mình      |
| 12.1 Yêu cầu môi trường   | TV1                                                                                | Mỗi người ghi phần mềm và phiên bản mảng mình dùng |
| 12.2 Các bước chạy         | Mỗi người một phần: TV1 (SSIS, `meta`), TV2 (dbt), TV3 (Power BI), TV4 (AI) | Người điều phối nối lại theo thứ tự chạy            |
| 12.3 Xử lý sự cố           | TV1                                                                                | Mỗi người ghi lỗi hay gặp của mảng mình               |
| 12.4 Video demo                | Người điều phối                                                               | Cả nhóm quay                                                |

### Danh sách sản phẩm nộp (theo mục 4 của đề)

| Sản phẩm                                                | Người chịu trách nhiệm | Ghi chú                                                                                                                         |
| --------------------------------------------------------- | --------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Báo cáo PDF                                             | Người điều phối        | Gộp từ các chương, xuất PDF                                                                                                |
| Mã nguồn SSIS và SQL tạo staging, `meta`            | TV1                         |                                                                                                                                  |
| Mã nguồn dbt và SQL của kho dữ liệu                 | TV2                         |                                                                                                                                  |
| Mã nguồn thành phần AI                                | TV4                         | Không đưa khóa API vào                                                                                                      |
| Mã nguồn data mining (`mining/`), SQL schema `mining` | TV4 | Kết quả mô hình ở `mining/output/` |
| File Power BI (`.pbix`)                                 | TV3                         |                                                                                                                                  |
| Link Kaggle, hướng dẫn cấu hình và chạy hệ thống | Người điều phối        | Gộp từ mục 12                                                                                                                 |
| Video demo                                                | Người điều phối        | Minh họa từ nạp dữ liệu, chuyển đổi, cập nhật kho dữ liệu đến phân tích trên Power BI và giải thích bằng AI |

### Khác

- **Tuần 10:** cả nhóm viết Chương 11–13, chạy lại toàn bộ từ đầu đến cuối trên một máy sạch, quay video demo, ghép báo cáo.
- **Báo cáo là file Word:** Chương 1–4 đã chuyển xong và đã sửa theo góp ý của cô. Chương 5–13 viết nháp riêng rồi người điều phối chèn vào Word (sau mục lục) và cập nhật mục lục; xuất PDF cuối từ Word.
- **Điền các chỗ `[CẦN BỔ SUNG]` còn lại** trong file Word (chữ đỏ; hiện Chương 1–4 không còn) và bỏ các dấu `[Đề xuất]` nếu còn.
