# Kế hoạch thực hiện – Mini Project BI (tuần 6–11)

Tài liệu này để cả nhóm duyệt. Chi tiết nội dung từng mục báo cáo xem `docs/report_outline.md`; số liệu dữ liệu xem `docs/data_profiling.md`.

## 1. Quyết định đã chốt

| # | Quyết định |
|---|---|
| 1 | Kiến trúc: SSIS làm ingestion (CSV → staging), dbt làm transform (staging → DDS/DW). **Giảng viên đã đồng ý** |
| 2 | Nhóm 4 người, tất cả dùng Windows: SSIS, SQL Server, Power BI Desktop không còn là rủi ro |
| 3 | Hiện là tuần 6, hạn nộp cuối tuần 11. **Mục tiêu xong ở tuần 10**, tuần 11 để dự phòng |
| 4 | GenAI dùng Google Gemini API (free tier), thiết kế để đổi model được |
| 5 | Dữ liệu: https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013 |
| 6 | EDA (tuần 6–7) làm trên CSV bằng Python (pandas), chưa cần DW |
| 7 | Thêm phần thiết kế metadata cho ETL và audit (mục 5.6 trong outline, bám bài giảng lesson 4) |
| 8 | Thiết kế Data Warehouse đã chốt ở Chương 4: thời tiết là dimension; chỉ 103 sân bay dùng đến; sân bay đi và đến là hai view; nhóm buổi đêm 0–4, sáng 5–11, chiều 12–17, tối 18–23; `flight_key` là hàm băm MD5, khóa dimension là số nguyên; giữ nguyên giờ HHMM; chuẩn hóa "AIRBUS INDUSTRIE" thành "AIRBUS" |
| 9 | SSIS đổi chữ `NA` thành NULL và ép kiểu khi nạp vào staging (nếu giảng viên yêu cầu giữ dữ liệu thô thì chuyển bước này sang dbt) |
| 10 | Quy tắc chất lượng: 5 quy tắc `dq_rule` (R1–R5); demo hai quy tắc: R4 từ chối dòng weather có `wind_speed` > 200 (1 dòng, không ảnh hưởng chuyến bay nào), R5 cảnh báo tham chiếu thiếu (ví dụ `tailnum` thiếu, 2.512 chuyến). Dòng bị từ chối ghi vào `meta.dq_reject`; staging bằng kho dữ liệu cộng dòng bị từ chối |

## 2. Bản nháp chủ đề, mục tiêu, đối tượng, câu hỏi (cần nhóm duyệt)

**Chủ đề:** hiệu suất đúng giờ của các chuyến bay cất cánh từ New York (EWR, JFK, LGA) năm 2013, và các yếu tố liên quan tới trễ và hủy chuyến.

**Đối tượng sử dụng:**

| Mã | Đối tượng | Cần ra quyết định gì |
|---|---|---|
| A | Điều hành sân bay | Sân bay, khung giờ, tháng nào cần tăng nguồn lực |
| B | Bộ phận khai thác của hãng bay | Tuyến, giờ bay, hãng nào kém so với mặt bằng chung |
| C | Công ty du lịch / hành khách doanh nghiệp | Chọn hãng và giờ bay ít rủi ro trễ |

**Mục tiêu phân tích:**

| Mã | Mục tiêu |
|---|---|
| M1 | Đo tỷ lệ đúng giờ, tỷ lệ hủy và độ trễ theo thời gian, hãng, sân bay |
| M2 | Tìm sân bay, khung giờ, tháng, điểm đến có rủi ro cao |
| M3 | Đánh giá mức liên quan của các yếu tố ngoài (thời tiết, tuổi máy bay) tới trễ và hủy |
| M4 | So sánh hãng trong cùng điều kiện (cùng sân bay, cùng giờ) |
| M5 | Tóm tắt và giải thích tự động bằng AI, dựa trên số liệu đã tính |

**Câu hỏi nghiệp vụ:**

| Mã | Câu hỏi | Đối tượng | Mục tiêu | Trang |
|---|---|---|---|---|
| Q1 | KPI cả năm và theo tháng là bao nhiêu? | A, B, C | M1 | Overview |
| Q2 | Hãng nào tốt/kém nhất trong cùng một sân bay đi? (chỉ xét hãng có ít nhất 500 chuyến tại sân bay đó) | B, C | M1, M4 | Overview, Diagnostic |
| Q3 | Sân bay và khung giờ (giờ cất cánh theo lịch) nào có tỷ lệ trễ/hủy cao? (chỉ xét ô sân bay–giờ có ít nhất 500 chuyến) | A, B, C | M1, M2 | Overview, Diagnostic |
| Q4 | Độ trễ thay đổi thế nào theo giờ trong ngày? | A, B, C | M2 | Diagnostic |
| Q5 | Điểm đến nào trễ nhiều (chỉ xét điểm đến có ít nhất 500 chuyến)? | B, C | M2 | Diagnostic |
| Q6 | Mưa, tầm nhìn, gió tại sân bay đi liên quan thế nào tới việc cất cánh trễ và hủy chuyến? | A, B | M3 | Diagnostic |
| Q7 | Máy bay càng cũ thì có càng hay trễ không? Chỉ so sánh trong từng hãng, mỗi nhóm tuổi ít nhất 500 chuyến; dữ liệu phủ 82,80% chuyến | B | M3 | Diagnostic |
| Q8 | Những ngày bất thường (hủy từ 10% hoặc đúng giờ dưới 50%, tính theo mục 1.5) là ngày nào và có yếu tố gì đi kèm? | A, B | M2, M5 | Overview, AI |

**KPI:** định nghĩa ở mục 1.5 của outline. Mẫu số tỷ lệ đúng giờ là 327.346 chuyến có `arr_delay`; tỷ lệ hủy tính trên 336.776 chuyến. Thêm KPI tỷ lệ trễ cất cánh (mẫu số 328.521 chuyến đã cất cánh) cho Q6. Lý do chọn các ngưỡng nằm ở mục 1.4 của `docs/report/report.md`.

## 3. Phân công (điền tên vào TV1–TV4)

Mỗi mảng làm từ đầu đến cuối: code, kiểm thử và chương báo cáo tương ứng. Người review là người dùng đầu ra của mảng đó, nên dễ phát hiện lỗi giao tiếp.

| Mảng | Người chính | Người review | Chương báo cáo |
|---|---|---|---|
| SSIS + staging | TV1 | TV2 | 3 (đã có nháp: đọc, kiểm tra), 5 (gồm audit phía SSIS trong 5.6), phần SSIS ở 12.2 |
| dbt + DW | TV2 | TV3 | 4 (đã có nháp: đọc, kiểm tra), 6, 7, audit phía dbt trong 5.6 |
| EDA + Power BI | TV3 | TV4 | 1 (đã có nháp; chủ mục 1.5 và các ngưỡng ở 1.4), 8, 9, 11.1–11.2 |
| GenAI + thiết kế metadata | TV4 | TV1 | 2 (đã có nháp: đọc, kiểm tra), 5.6 (phần thiết kế `meta`), 10 |

Chương 1–4 đã có bản nháp tại `docs/report/report.md`: mỗi người đọc, kiểm tra và chịu trách nhiệm chương của mảng mình (Ch.1 do TV3 phụ trách mục KPI, cả nhóm duyệt các mục còn lại). Chi tiết việc của từng người ở `docs/phan_cong.md`. Việc chung: người điều phối (đề xuất TV1) viết Ch.13 và ghép báo cáo; cả nhóm quay video; các mục 11.3–11.4 và 12.1–12.3 do nhiều người đóng góp (xem `docs/phan_cong.md`). Mỗi người viết mục hạn chế của mảng mình (cho 11.3) và hướng dẫn chạy mảng mình (cho 12).

**Tiêu chí hoàn thành một mảng:** code chạy lại được từ đầu; số liệu kiểm tra bằng truy vấn; chương báo cáo có đủ bằng chứng theo outline; người review đã duyệt.

## 4. SQL Server dùng chung

- Mỗi người cài SQL Server Developer trên máy mình. Không dùng một máy chung, vì kết nối qua mạng nhà khác nhau khó và phụ thuộc máy đó luôn bật.
- **Nguồn sự thật là code:** SQL DDL, project SSIS, project dbt. Ai cũng dựng lại được DB bằng cách chạy SSIS rồi `dbt run`.
- **TV1 giữ quy ước tên:** một database, các schema `staging`, `dw` và `meta` (metadata và audit, thay cho `control`).
- **TV2 phát hành file `.bak` của DW** mỗi khi DW đổi, để TV3 và TV4 không phải chạy lại pipeline.
- Chuỗi kết nối đặt trong `.env`, không commit.

## 5. Lịch tuần 6–11 (theo lịch học của lớp)

Lịch bám tuần học của lớp: tuần 6 nạp dữ liệu vào staging; tuần 7 nạp từ staging sang kho dữ liệu (DDS) và thiết kế metadata cho ETL và audit; tuần 8 có Test 2 nên chỉ làm việc nhẹ; tuần 9 làm báo cáo và dashboard; tuần 11 dự phòng.

| Tuần | TV1 (SSIS) | TV2 (dbt + DW) | TV3 (EDA + Power BI) | TV4 (GenAI) |
|---|---|---|---|---|
| 6 | Đọc, kiểm tra Ch.3; dựng SQL Server, schema `staging`, `dw`, `meta` và bộ bảng `meta` tối thiểu; **Full Load 5 bảng vào staging (M1a)** | Đọc, kiểm tra Ch.4; rà lại tên bảng/cột; chuẩn bị dự án dbt, thử audit dbt; bắt đầu model làm sạch | Đọc, kiểm tra Ch.1 (KPI, ngưỡng); bắt đầu EDA bằng pandas | Đọc, kiểm tra Ch.2; tạo key Gemini, xem giới hạn thật |
| 7 | **Incremental Load 12 batch, log, chạy lại (M1b)**; 5.6 phần SSIS (audit) | Ch.6: model dimension, fact; **nạp kho dữ liệu lần đầu (M2a, cuối tuần)**; audit dbt | Ch.8: EDA; bắt đầu semantic model khi có M2a | Thiết kế phần còn lại của `meta` (`ds_*`, `data_mapping`, `dq_rule`, ERD, mục 5.6 phần thiết kế); thử prompt với KPI pandas |
| 8 (Test 2, việc nhẹ) | Ch.12 phần SSIS và `meta`; hỗ trợ chạy lại | dbt tests, docs; đối chiếu 12 batch, bảng ngoại lệ (6.4, Ch.7); **phát hành `.bak` (M2)** | 9.1–9.2: semantic model, DAX | 10.1–10.2: kiến trúc, cơ chế bám số liệu |
| 9 | Hỗ trợ truy vấn audit | Viết bộ truy vấn KPI cố định cho AI; kiểm tra measure DAX bằng truy vấn SQL; hỗ trợ sửa kho | 9.3–9.6: dashboard, insight, khuyến nghị | 10.3–10.5: tóm tắt, giải thích, hỏi đáp |

**Tuần 10:** TV4 làm 10.6 (đánh giá độ tin cậy của AI). Cả nhóm viết Ch.11–13, chạy lại toàn bộ từ đầu đến cuối trên một máy sạch, quay video, ghép báo cáo.

**Tuần 11:** dự phòng, sửa theo góp ý, nộp.

Chương 1–4 đã có bản nháp, nên tuần 6 dùng để đọc, kiểm tra và bắt đầu làm thật thay vì viết chương. Chi tiết thứ tự các bước, mốc bàn giao M1a, M1b, M2a, M2, M3, M4 và việc của từng người ở `docs/phan_cong.md`.

**So với lịch trước:** dbt nạp kho dữ liệu kéo từ tuần 8 lên tuần 7 (theo lịch của lớp); tests, docs và đối chiếu lùi sang tuần 8 (việc nhẹ, hợp tuần có Test 2); Full Load vào staging xong ở cuối tuần 6 (M1a) để TV2 không phải chờ đủ 12 batch; thiết kế phần còn lại của `meta` giao TV4 ở tuần 7 để cân bằng việc.

**Đường găng:** Full Load vào staging (M1a, tuần 6) → kho dữ liệu bản đầu (M2a, tuần 7) → semantic model (tuần 8) → dashboard (tuần 9). Giảm rủi ro bằng tên bảng, cột đã chốt ở Chương 4: TV3 và TV4 làm song song với kho dữ liệu chưa xong.

## 6. Thiết kế GenAI

- **Dữ liệu vào:** truy vấn KPI cố định trên DW, xuất thành JSON "facts".
- **Prompt:** chỉ đưa facts và định nghĩa KPI (mục 1.5), yêu cầu chỉ dùng số có trong facts.
- **Kiểm tra sau khi sinh:** tách các số trong câu trả lời và đối chiếu với facts. Kết quả dùng cho mục 10.6.
- **Hỏi đáp:** LLM chọn mẫu truy vấn có sẵn. Text-to-SQL chỉ là tùy chọn, và nếu làm thì dùng tài khoản chỉ đọc trên schema `dw`.
- **Đổi model dễ:** một hàm `generate()`; provider và model đặt qua biến môi trường (`LLM_PROVIDER`, `LLM_MODEL`, `GEMINI_API_KEY`) trong `.env`.
- **Tiết kiệm quota:** lưu cache kết quả theo hash của facts; thử lại với thời gian chờ tăng dần khi gặp lỗi 429.

**Giới hạn free tier (đã kiểm tra):** trang giới hạn chính thức của Google không công bố số yêu cầu mỗi phút/ngày cho free tier. Giới hạn tính theo project, khác nhau theo model, và chỉ xem được trong Google AI Studio. Vì vậy **TV4 phải xem giới hạn thật ngay khi tạo key (tuần 6)** trước khi chốt thiết kế.

**Về dữ liệu gửi đi:** điều khoản dịch vụ không trả phí của Gemini ghi Google dùng nội dung gửi lên để cải thiện sản phẩm và người đánh giá có thể đọc dữ liệu này. Dữ liệu của project là số liệu tổng hợp công khai nên chấp nhận được; không gửi khóa, thông tin cá nhân hay dữ liệu nội bộ.

**Phương án dự phòng, theo thứ tự:**
1. Đổi sang model Gemini nhẹ hơn qua biến môi trường.
2. Dùng kết quả đã sinh sẵn và lưu cache cho các kịch bản demo.
3. Chạy model chạy cục bộ (ví dụ Ollama) qua cùng hàm `generate()`, không giới hạn quota nhưng chất lượng phụ thuộc máy.

Chưa đề xuất dịch vụ miễn phí khác thay Gemini, vì chưa xác minh được giới hạn của các bên khác.

## 7. Rủi ro còn lại

| Rủi ro | Cách giảm |
|---|---|
| Tuần 7 nặng: Incremental Load, dbt nạp kho dữ liệu và thiết kế metadata cùng lúc | Tách M1a (Full Load, tuần 6) để TV2 không chờ 12 batch; TV4 lo thiết kế `meta`; tuần 8 (Test 2) chỉ làm việc nhẹ |
| Giới hạn free tier Gemini thấp hơn dự kiến | Cache, model nhẹ hơn, kết quả sinh sẵn cho demo, Ollama |
| dbt trễ kéo trễ Power BI | Hợp đồng cột chốt từ tuần 6; file `.bak` của DW |
| Lệch phiên bản SQL Server giữa các máy | Thống nhất một phiên bản; nguồn sự thật là code |
| Audit dbt chưa kiểm chứng: hook `on-run-end` có chạy khi model lỗi không, adapter SQL Server có trả số dòng không | Thử khi làm dbt; dự phòng đọc `target/run_results.json` |
| Hỏi đáp tự nhiên nở phạm vi | Chỉ làm mẫu truy vấn có sẵn trước; text-to-SQL là tùy chọn |
| Giấy phép dữ liệu Kaggle ghi "Unknown" | Ghi rõ trong báo cáo; mở trang Kaggle xác nhận lại |

## 8. Việc cần nhóm quyết định ngay

1. Duyệt bản nháp chủ đề, đối tượng, mục tiêu, Q1–Q8 ở mục 2.
2. Điền tên vào TV1–TV4 và chốt người review ở mục 3.
3. Duyệt cách dùng SQL Server chung ở mục 4.
4. TV4 tạo key Gemini và báo lại giới hạn thật trong tuần 6.
5. Mỗi người đọc chương đã có nháp của mảng mình và góp ý (xem `docs/phan_cong.md`).
