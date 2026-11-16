
# Mô tả việc cho từng thành viên

Tài liệu này cụ thể hóa bảng phân công ở `docs/plan.md` (mục 3 và mục 5). Mỗi người một mảng làm từ đầu đến cuối: code, kiểm thử và chương báo cáo tương ứng. Chi tiết nội dung từng mục báo cáo và bằng chứng cần đưa vào nằm ở `docs/report_outline.md`; thiết kế đã chốt nằm ở `docs/report/report.md` (Chương 1–4).

**Điền tên:** TV1 = ______ · TV2 = ______ · TV3 = ______ · TV4 = ______

## Quy ước chung

- **Số liệu trong báo cáo phải do code hoặc truy vấn tính ra**, không ước lượng. Bằng chứng (ảnh chụp, bảng) lấy từ lần chạy thật.
- **Không sửa tệp trong `data/`.** Kết quả xử lý ghi ra nơi khác.
- **Không viết tay file `.dtsx` của SSIS**; làm bằng giao diện và ghi lại các bước.
- **Khóa API, chuỗi kết nối để trong `.env`**, không đưa lên git.
- **Đổi tên hoặc xóa cột của bảng đã chốt (Chương 4, mục 4.4.1)** phải báo cho các mảng dùng bảng đó. Thêm cột thì không ảnh hưởng.
- **Viết nháp chương của mình vào một file riêng** trong `docs/report/` (ví dụ `chuong_5.md`), rồi gộp vào `report.md` khi xong, để không ai sửa đè lên nhau. *(Đề xuất, nhóm có thể chọn cách khác.)*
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

### Thứ tự các bước (từ trên xuống, ■ là tuần làm việc đó)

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
| 17b | Bộ truy vấn KPI cố định cho AI; kiểm tra measure DAX bằng SQL                                                                                                   | TV2          |    |      |    | ■ |    | Bước 13 (M2), 14                           |
| 18  | Tóm tắt, giải thích, hỏi đáp bằng AI (10.3–10.5)                                                                                                              | TV4          |    |      |    | ■ |    | Bước 13 (M2), 15, 17b                      |
| 19  | Đánh giá độ tin cậy của AI (10.6)                                                                                                                               | TV4          |    |      |    |    | ■ | Bước 18                                    |
| 20  | Viết Ch.11–13, chạy lại toàn bộ, quay video, ghép báo cáo (**mốc M4**)                                                                                 | Cả nhóm    |    |      |    |    | ■ | Bước 17, 18                                |

Tuần 8 có Test 2 nên chỉ giao việc nhẹ (tests, đối chiếu, thiết kế). Tuần 11 chỉ dự phòng: sửa theo góp ý, nộp.

**Đường găng** (việc nào trễ là cả nhóm trễ): bước 4 (M1a) → 10 (M2a) → 14 → 17 → 20.

---

## TV1 – SSIS, staging và metadata

**Người review:** TV2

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

### Báo cáo

- **Chủ chương:** Chương 4 (thiết kế DW) đã có bản nháp, TV2 đọc, kiểm tra và chịu trách nhiệm; các quyết định thiết kế đã chốt.
- **Viết:** Chương 6 (dbt và nạp DW), Chương 7 (kiểm thử chất lượng dữ liệu), phần audit phía dbt trong mục 5.6, phần dbt ở mục 12.2, hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của mảng mình.

### Đầu vào đã có

- Thiết kế ở Chương 4: grain, 7 dimension, `fact_flight` (cột, kiểu dữ liệu, ràng buộc nhất quán, bảng kiểm tra sau khi nạp).
- Định nghĩa trạng thái chuyến và KPI ở Chương 1; bảng vấn đề dữ liệu ở Chương 2.
- Staging từ TV1.

### Việc cần làm

1. Rà lại thiết kế và tên bảng, cột đã chốt ở Chương 4 trước khi bắt đầu; nếu thấy vấn đề thì báo nhóm.
2. **Tuần 6:** dựng dự án dbt kết nối SQL Server. **Kiểm tra model ghi đúng vào schema `dw`**: dbt mặc định ghép tên schema đích với tên schema tùy chọn nên có thể phải ghi đè macro đặt tên schema. Thử audit dbt ngay: hook `on-run-end` có chạy khi model lỗi không, adapter SQL Server có trả số dòng không; nếu không được thì đọc `target/run_results.json`.
3. **Tuần 6–7:** khi có Full Load (M1a), viết các model làm sạch trên staging và các model dimension, fact. Xử lý các vấn đề dữ liệu đã nêu: từ chối dòng weather có `wind_speed` bất thường (quy tắc R4) và ghi vào `meta.dq_reject`; chuẩn hóa tên hãng sản xuất; thành viên Unknown (khóa −1); tính trạng thái chuyến; giữ `dest_code`, `tailnum` ở fact.
4. **Cuối tuần 7:** nạp kho dữ liệu lần đầu (dimension và fact, chưa cần tests) để TV3 và TV4 dùng (mốc **M2a**).
5. **Tuần 7–8:** ghi audit dbt vào `meta` (mục 5.6 phần dbt), dùng các bảng `meta` đầy đủ của TV4. Ghi dòng bị từ chối vào `meta.dq_reject` (kèm `rule_key`) và mã quy tắc vào `event_log`; đọc tham số nghiệp vụ (ngưỡng 15 phút, nhóm tuổi) từ `meta.business_rule`.
6. **Tuần 8 (việc nhẹ vì có Test 2):** viết dbt tests (khóa không trùng, quan hệ, các ràng buộc ở mục 4.4.4) và dbt docs; đối chiếu số dòng sau 12 batch với bảng kiểm tra ở Chương 4; lập bảng ngoại lệ; phát hành file `.bak` bản hoàn chỉnh (mốc **M2**).
7. **Tuần 9–10:** viết bộ truy vấn KPI cố định trên kho dữ liệu (theo bảng KPI ở mục 4.4.3) và bàn giao cho TV4 làm dữ liệu cho AI; kiểm tra các measure DAX của TV3 bằng truy vấn SQL tương ứng.

### Sản phẩm phải nộp

- Dự án dbt; ảnh `dbt run`, `dbt test`, lineage và trang dbt docs.
- Bảng lớp model ↔ materialization, bảng biến đổi ↔ lý do, số dòng mỗi bảng DW, bảng test ↔ model ↔ kết quả, bảng ngoại lệ.
- File `.bak` của DW cho TV3 và TV4.
- Bộ truy vấn KPI cố định (SQL) cho AI; bảng đối chiếu KPI trong DAX với KPI trong SQL.

### Cần chú ý

- Độ trễ NULL không đổi thành 0.
- Giờ HHMM giữ nguyên ở fact (không đổi 2400, không thêm cột đã đổi).
- Khóa dimension sinh bằng `ROW_NUMBER`: nếu thành viên của một dimension đổi thì phải nạp lại toàn bộ fact.
- Tên và cột của bảng đã chốt là cam kết với TV3 và TV4: thay đổi phải báo.

### Cần từ người khác

- **TV1:** Full Load 5 bảng và tên bảng staging (M1a, cuối tuần 6); đủ 12 batch (M1b, giữa tuần 7).
- **TV4:** các bảng `meta` đầy đủ (tuần 7) để hook audit dbt ghi vào.

---

## TV3 – Phân tích khám phá và Power BI

**Người review:** TV4

### Báo cáo

- **Chủ chương:** Chương 1 (KPI ở mục 1.5 và các ngưỡng ở mục 1.4) đã có bản nháp, TV3 đọc, kiểm tra và chịu trách nhiệm; cả nhóm cùng duyệt các mục còn lại của Chương 1.
- **Viết:** Chương 8 (EDA), Chương 9 (Power BI: semantic model, DAX, hai dashboard, insight, khuyến nghị), mục 11.1–11.2 (giả định và hạn chế của dữ liệu), phần Power BI ở mục 12.2 (cách mở file `.pbix` và nối với kho dữ liệu), hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của Power BI.
- **Nhớ đưa vào Chương 9:** bảng câu hỏi Q1–Q8 ↔ trang dashboard (cột "Trang" đã bỏ khỏi Chương 1, hiện còn ở `plan.md`).

### Đầu vào đã có

- 5 tệp CSV; Chương 1 (Q1–Q8, KPI, ngưỡng); Chương 4 (cột của bảng fact và các dimension).
- Kho dữ liệu từ TV2: bản đầu cuối tuần 7 (M2a), bản hoàn chỉnh tuần 8 (M2); trước đó làm trên CSV bằng pandas.

### Việc cần làm

1. **Tuần 6–7:** EDA bằng pandas trên CSV: phân bố độ trễ, theo thời gian, hãng, sân bay, outlier; rút ra giả thuyết có mã (H1, H2…) cho phần chẩn đoán.
2. **Tuần 8 (bắt đầu được từ cuối tuần 7):** dựng semantic model (quan hệ fact–dimension, hierarchy) và các measure DAX khớp với định nghĩa ở mục 1.5 và 4.4.3, trên kho bản đầu của TV2.
3. **Tuần 9:** Dashboard 1 (tổng quan): KPI, xu hướng, phân bố, bộ lọc.
4. **Tuần 9:** Dashboard 2 (chẩn đoán): drill-down, drill-through, các yếu tố đi kèm trễ (thời tiết, giờ bay, hãng, điểm đến, tuổi máy bay), kèm số liệu định lượng.
5. **Tuần 9:** viết insight theo mẫu (giả thuyết, số liệu, kết luận, lưu ý tương quan không phải nhân quả), rồi khuyến nghị cho từng đối tượng.

### Sản phẩm phải nộp

- Script hoặc notebook EDA (để trong `scripts/`); file `.pbix`.
- Ảnh Model view, dashboard, drill-down; bảng measure ↔ DAX ↔ ý nghĩa; bảng yếu tố ↔ cách đo ↔ độ phủ ↔ kết quả; bảng insight ↔ câu hỏi ↔ số liệu; bảng khuyến nghị.

### Cần chú ý

- **Q6** so thời tiết với trễ cất cánh và hủy (thời tiết chỉ đo ở sân bay đi), không dùng độ trễ khi đến.
- **Q7** chỉ phân tích được cho 4 hãng (DL, UA, US, WN); khi báo cáo kèm số chuyến mỗi nhóm và khoảng tin cậy 95% của chênh lệch.
- Nhóm tuổi máy bay phủ 82,80% chuyến; tính tuổi và nhóm tuổi theo Chương 4.
- KPI trong DAX phải khớp với KPI AI dùng (TV4); đối chiếu với nhau.

### Cần từ người khác

- **TV2:** kho dữ liệu bản đầu (M2a) và bản hoàn chỉnh kèm file `.bak` (M2); tên cột đã chốt ở Chương 4 để làm song song.
- **TV2:** kiểm tra các measure DAX bằng truy vấn SQL (tuần 9) để đối chiếu kết quả.

---

## TV4 – Generative AI

**Người review:** TV1

### Báo cáo

- **Chủ chương:** Chương 2 (tổng quan dữ liệu) đã có bản nháp, TV4 đọc, kiểm tra và chịu trách nhiệm.
- **Viết:** Chương 10 (kiến trúc tích hợp, cơ chế bám số liệu, tóm tắt, giải thích, hỏi đáp, đánh giá độ tin cậy), **phần thiết kế `meta` của mục 5.6** (ERD, bảng mô tả cột), phần AI ở mục 12.2, hạn chế (mục 11.3) và hướng phát triển (mục 11.4) của AI.

### Đầu vào đã có

- Thiết kế GenAI ở `docs/plan.md` mục 6.
- Định nghĩa KPI và Q1–Q8 ở Chương 1; kiến trúc ở Chương 3; thiết kế sơ bộ schema `meta` trong `docs/report_outline.md` (dưới bảng Chương 5).
- Kho dữ liệu từ TV2: bản đầu cuối tuần 7 (M2a), bản hoàn chỉnh tuần 8 (M2); trước đó dùng KPI tính bằng pandas.

### Việc cần làm

1. **Tuần 6:** tạo key Gemini và xem giới hạn thật trong Google AI Studio; trang tài liệu của Google không công bố số cụ thể. Báo nhóm kết quả.
2. **Tuần 7:** thiết kế phần còn lại của schema `meta` theo thiết kế sơ bộ ở outline: các bảng `ds_*` (cấu trúc), `data_mapping`, `dq_rule`; viết DDL, vẽ ERD, viết bảng mô tả cột cho mục 5.6. Nhập 5 quy tắc R1–R5 ở mục 5.4 của outline thành các dòng `dq_rule` (có `target_table`, `target_column`, `threshold`, `valid_from`, `valid_to`); thiết kế thêm bảng `dq_reject` (dòng bị từ chối) và `business_rule` (tham số nghiệp vụ như ngưỡng 15 phút). Giữ nguyên các bảng `meta` tối thiểu TV1 đã tạo; bàn giao DDL cho TV1 và TV2.
3. **Tuần 7–8:** viết hàm gọi mô hình với nhà cung cấp và tên model đặt qua biến môi trường; có cache và thử lại khi gặp lỗi 429; phương án dự phòng khi hết quota. Thử prompt với KPI tính bằng pandas.
4. **Tuần 8–9:** nhận bộ truy vấn KPI cố định do TV2 viết và dùng kết quả làm dữ liệu cho AI; prompt chỉ đưa các số này và định nghĩa KPI, yêu cầu chỉ dùng số có trong đó.
5. **Tuần 9:** tóm tắt tự động, giải thích xu hướng và biến động; hỏi đáp bằng mẫu truy vấn có sẵn (text-to-SQL là tùy chọn).
6. **Tuần 10:** kiểm tra sau khi sinh: tách các số trong câu trả lời và đối chiếu với số thật; lập bảng đối chiếu cho mục 10.6.

### Sản phẩm phải nộp

- DDL và ERD của schema `meta`; bảng mô tả cột cho mục 5.6.
- Mã Python của thành phần AI; mẫu prompt; ví dụ đầu vào → đầu ra cho tóm tắt và giải thích; ảnh demo hỏi đáp.
- Bảng đối chiếu: số AI nêu so với số thật, đúng hay sai.

### Cần chú ý

- Không gửi thông tin cá nhân hay khóa lên dịch vụ; điều khoản gói miễn phí của Gemini cho phép Google dùng nội dung gửi lên để cải thiện sản phẩm.
- Khóa API chỉ ở `.env`.
- KPI AI dùng phải khớp với DAX của TV3.

### Cần từ người khác

- **TV1:** các bảng `meta` tối thiểu và quy ước đặt tên (tuần 6).
- **TV2:** kho dữ liệu (hoặc file `.bak`) và bộ truy vấn KPI cố định (tuần 9).
- **TV3:** thống nhất công thức KPI giữa DAX và truy vấn SQL cho AI.

---

## Việc chung và người điều phối

### Người điều phối (đề xuất TV1, vì rảnh hơn từ tuần 8; nhóm có thể đổi)

- Ghép báo cáo: gộp các chương mỗi người viết, chuyển sang Word, định dạng, mục lục, danh sách tài liệu tham khảo (mỗi người gửi tài liệu mình dùng).
- Viết **Chương 13 (Kết luận)**: đối chiếu kết quả với các mục tiêu ở mục 1.2, dựa trên kết quả của từng mảng.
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
| File Power BI (`.pbix`)                                 | TV3                         |                                                                                                                                  |
| Link Kaggle, hướng dẫn cấu hình và chạy hệ thống | Người điều phối        | Gộp từ mục 12                                                                                                                 |
| Video demo                                                | Người điều phối        | Minh họa từ nạp dữ liệu, chuyển đổi, cập nhật kho dữ liệu đến phân tích trên Power BI và giải thích bằng AI |

### Khác

- **Tuần 10:** cả nhóm viết Chương 11–13, chạy lại toàn bộ từ đầu đến cuối trên một máy sạch, quay video demo, ghép báo cáo.
- **Chuyển sang Word:** khi nội dung đã chốt, chuyển một lần từ Markdown sang Word, chèn ảnh chụp, vẽ lại sơ đồ bằng draw.io, xuất PDF; từ đó chỉ sửa trong Word.
- **Điền các chỗ `[CẦN BỔ SUNG]`** (trang bìa, nguồn ngưỡng 15 phút, nguồn việc sáp nhập US Airways và American Airlines) và bỏ các dấu `[Đề xuất]` sau khi duyệt.
