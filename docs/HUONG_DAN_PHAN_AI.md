# Phần AI: giải thích dễ hiểu và kịch bản test

Cập nhật 08/12/2026. Tệp này viết cho người trong nhóm đọc để hiểu và tự thử phần AI (thư mục `ai/`). Mọi con số trong tệp đều lấy từ lần chạy thật trên dataset nhóm, không ước lượng. (Tệp `docs/GIAI_THICH_PHAN_AI.md` là bản cũ từ thời AI còn đọc SQL, đã lỗi thời.)

---

## 0. Tóm tắt trong 1 phút

- Đây là một ứng dụng web nhỏ (Streamlit) cho bạn **hỏi về chuyến bay New York 2013 bằng tiếng Việt** và nhận câu trả lời do AI (Gemini) viết.
- **Mọi con số không phải do AI nghĩ ra.** Chương trình đọc số từ **chính mô hình dữ liệu Power BI** của nhóm (qua một API của Microsoft), rồi mới đưa cho Gemini để "kể lại bằng lời". Sau đó chương trình **tự kiểm tra** xem câu Gemini viết có đúng số không.
- AI chỉ **diễn giải những gì dashboard đang thể hiện** (đúng ý cô). Nó không dự đoán tương lai, không nói nguyên nhân, không trả lời điều dashboard không có.
- Có thêm phần **data mining** (Q9): AI giải thích các "nhóm ngày" và độ tốt của mô hình phân loại chuyến trễ, chỉ nói ở mức "đi kèm".

Câu khẩu hiệu của cả phần này: **"Code tính, AI kể."**

---

## 1. Bức tranh tổng thể

```
Bạn gõ câu hỏi
      │
      ▼
[1] Bộ hiểu câu hỏi (router)  ── luật từ khóa trước; chỉ hỏi Gemini khi luật không chắc
      │  chọn 1 "mẫu truy vấn" (T1..T8, T10) và tham số (ví dụ sân bay JFK)
      ▼
[2] Lấy số từ Power BI        ── gửi câu truy vấn DAX tới Power BI, nhận về các con số
      │
      ▼
[3] Đóng gói thành "facts"    ── mỗi số kèm tên, mẫu số, định nghĩa, lưu ý bắt buộc
      │
      ▼
[4] Gemini viết câu trả lời   ── chỉ được dùng các facts, mỗi câu phải ghi dẫn fact nào
      │
      ▼
[5] Bộ kiểm chứng             ── tự soát số, mã, từ chỉ nguyên nhân, so sánh thiếu căn cứ...
      │
      ▼
Hiển thị: câu trả lời + khung xanh/vàng + bằng chứng (facts, DAX đã chạy, nguồn, giờ truy vấn)
```

Chỉ bước [1] (khi luật không chắc) và bước [4] gọi Gemini. Bước [2], [3], [5] là code thuần, luôn cho cùng kết quả với cùng dữ liệu.

---

## 2. AI đọc từ Power BI bằng cách nào?

### 2.1 Power BI ở đây là gì

Nhóm đã dựng một **semantic model** (mô hình ngữ nghĩa) trong Power BI: các bảng (chuyến bay, hãng, sân bay, thời tiết...), quan hệ giữa chúng, và hơn 40 **measure** (công thức tính sẵn, viết bằng ngôn ngữ **DAX**), ví dụ `Total Flights`, `On-Time Rate`, `Cancellation Rate`. TV3 đã **publish** mô hình này lên Power BI Service (workspace "NYC Flights BI - Nhóm 2"). Dashboard chính là các biểu đồ vẽ từ các measure đó.

AI dùng **cùng các measure đó**, nên số AI nói **trùng với số trên dashboard** (không có hai định nghĩa khác nhau).

### 2.2 Khi gọi API, chương trình làm gì (từng bước)

1. **Lấy "chìa khóa" (token).** Chương trình chạy lệnh `az account get-access-token` của Azure CLI. Lệnh này dùng phiên đăng nhập `az login` của bạn để xin Microsoft một token có hiệu lực khoảng 1 giờ. Token chỉ nằm trong bộ nhớ, **không in ra, không ghi tệp, không ghi log**.
2. **Gửi câu hỏi tới Power BI.** Gửi một yêu cầu `POST` tới địa chỉ
   `https://api.powerbi.com/v1.0/myorg/datasets/<ID mô hình>/executeQueries`
   kèm token và một **câu truy vấn DAX**. Ví dụ thật cho câu "KPI cả năm":

   ```
   EVALUATE ROW("n_all", [Total Flights], "n_arr", [Valid Arrivals], "n_ontime", [On-Time Flights], ...)
   ```

   và cho câu "hãng nào đúng giờ nhất ở JFK" (đã rút gọn):
   ```
   EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier], dim_airline[airline_name],
       TREATAS({"JFK"}, dim_origin_airport[origin_faa]),
       "n", [Total Flights], "n_ontime", [On-Time Flights], "n_arr", [Valid Arrivals], ...)
   ```

   Hiểu nôm na: "gom theo hãng, chỉ xét chuyến xuất phát từ JFK, với mỗi hãng cho tôi số chuyến, số chuyến đúng giờ...".
3. **Power BI tự chạy truy vấn** trên mô hình đã publish (bản dữ liệu nằm sẵn trong mô hình) và **chỉ trả về kết quả đã gom**, dạng JSON, ví dụ:

   ```json
   {"results":[{"tables":[{"rows":[{"[TotalFlights]":336776,"[OnTimeRate]":0.7553047845399058}]}]}]}
   ```

   Không tải về cả 336.776 dòng chuyến bay; chỉ nhận vài chục dòng đã tổng hợp.
4. **Chương trình dọn kết quả**: bỏ ngoặc `[...]` ở tên cột, đổi chỗ trống thành 0 khi hợp lý, rồi tính các tỷ lệ từ số đếm (đúng công thức `DIVIDE` của measure).
5. **Gắn dấu vết**: ghi lại câu DAX đã chạy, ID mô hình và **giờ truy vấn (UTC)** để hiện dưới câu trả lời.

### 2.3 Những điều chương trình tự bảo vệ

- Chỉ cho phép **đúng một câu `EVALUATE`** mỗi lần gọi (không cho chạy gì khác). Giá trị người dùng chọn (ví dụ "JFK") chỉ được đi qua **danh sách cho phép** rồi mới vào DAX, nên không "tiêm" lệnh lạ vào được.
- Gặp **429** (gọi quá nhiều) thì chờ rồi thử lại; gặp **401** (token hết hạn) thì xin token mới một lần; kết quả chạm **100.000 dòng** (giới hạn của API) thì báo lỗi thay vì dùng số bị cắt.
- Lỗi được dịch ra tiếng Việt: 401 "chạy lại `az login`", 403 "thiếu quyền Read + Build", 404 "sai `POWERBI_DATASET_ID`".
- **Không có đường dự phòng**: nếu Power BI lỗi thì ứng dụng báo lỗi rõ ràng, không lén đọc nơi khác.

### 2.4 Điều cần nói thật

- Dữ liệu trong mô hình là **bản Import (snapshot)**: là bản sao dữ liệu tại lúc TV3 publish, **không tự cập nhật** khi kho dữ liệu đổi. Mỗi câu trả lời ghi giờ truy vấn, nhưng đó là giờ **gọi API**, không phải giờ dữ liệu được làm mới.
- Dataset ID sẽ đổi nếu TV3 publish thành mô hình mới; khi đó sửa `POWERBI_DATASET_ID` trong `.env`.

---

## 3. Chuyện gì xảy ra khi bạn hỏi một câu? (ví dụ "Hãng nào đúng giờ nhất ở JFK?")

| Bước             | Làm gì                                                                                                                      | Kết quả với ví dụ                                                                                                           |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| 1. Hiểu câu hỏi | Luật từ khóa thấy "hãng" (so sánh hãng) và "JFK" (sân bay)                                                           | Chọn mẫu **T3**, tham số `san_bay_di = JFK`. Không cần gọi Gemini                                                  |
| 2. Lấy số        | Chạy câu DAX ở trên                                                                                                       | Danh sách các hãng tại JFK, mỗi hãng có số chuyến, số chuyến đúng giờ...                                           |
| 3. Dựng facts     | Tính tỷ lệ đúng giờ từng hãng; **code tự chọn** hãng cao nhất và thấp nhất; bỏ hãng dưới 500 chuyến | `jfk_otp_cuc_tri_cao`: hãng DL, 82,73%; thấp nhất: MQ 71,99%; mức chung 76,27%                                             |
| 4. Gemini viết    | Nhận facts, viết 1 đến vài câu, ghi dẫn fact nào                                                                      | "Hãng DL (Delta Air Lines Inc.) đúng giờ nhất ở JFK với tỷ lệ 82,73%, chỉ tính các nhóm từ 500 chuyến trở lên." |
| 5. Kiểm chứng    | Số 82,73% có đúng bằng fact không? Có từ chỉ nguyên nhân không? Có nhắc lại lưu ý "500 chuyến" không?      | Khung xanh "Đã kiểm tra số liệu và ngôn từ"                                                                              |

Nếu câu hỏi **thiếu thông tin** (ví dụ "Hãng nào đúng giờ nhất?" không nêu sân bay), hệ thống **hỏi lại**: "Bạn muốn so sánh các hãng ở sân bay nào (EWR, JFK hay LGA)?". Câu nối tiếp như "Còn LGA thì sao?" được hiểu theo câu trước.

### Các mẫu truy vấn (mỗi mẫu tương ứng một phần dashboard)

| Mẫu | Trả lời câu hỏi kiểu                                                                | Phần dashboard              |
| ---- | ---------------------------------------------------------------------------------------- | ---------------------------- |
| T1  | KPI cả năm (đúng giờ, trễ, hủy, độ trễ trung bình, trung vị, P95)            | Overview: thẻ KPI           |
| T2   | Theo tháng                                                                              | Overview: xu hướng tháng  |
| T3   | So sánh các hãng tại một sân bay                                                   | Diagnostic: Q2               |
| T4   | Theo giờ / buổi trong ngày (có thể kèm sân bay)                                   | Diagnostic: Q3, H1           |
| T5   | Điểm đến trễ nhiều nhất                                                           | Diagnostic: Q5               |
| T6   | Thời tiết (mưa, tầm nhìn thấp, gió mạnh) đi kèm trễ và hủy                  | Diagnostic: H2, H4           |
| T7   | Tuổi máy bay (chỉ so mới với cũ trong từng hãng, có khoảng tin cậy)           | Diagnostic: H3               |
| T8   | Ngày bất thường (hủy từ 10% hoặc đúng giờ dưới 50%) và thời tiết đi kèm | Overview: Q8, Diagnostic: H4 |
| T10  | Data mining (nhóm ngày, mô hình phân loại)                                         | Trang Data Mining            |

Các câu **dashboard không có** (so sánh theo thứ trong tuần, kết hợp nhiều điều kiện như "hãng nào hủy nhiều nhất vào tháng 12") bị **từ chối kèm lời giải thích**, vì AI chỉ diễn giải những gì dashboard thể hiện.

---

## 4. Gemini làm gì và không làm gì

| Gemini LÀM                                                                              | Gemini KHÔNG làm                                                                 |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| Đoán ý định khi luật từ khóa không chắc (chỉ trả về "mẫu nào + tham số") | Không viết truy vấn DAX hay SQL                                                 |
| Viết câu trả lời tiếng Việt từ facts đã cho                                     | Không tính toán, không cộng trừ nhân chia số                               |
| Dẫn fact cho từng câu                                                                 | Không dùng kiến thức bên ngoài, không dự đoán, không nêu nguyên nhân |

Mọi quy tắc này nằm trong `ai/prompts/system_vi.txt` (đọc được bằng mắt) và được **kiểm lại bằng code** ở bước 5, vì Gemini có thể vẫn "lỡ miệng".

---

## 5. "Facts" là gì

Một fact là một con số đã được tính, kèm "hộ chiếu" của nó. Ví dụ (rút gọn):

| Trường           | Ví dụ                                                              |
| ------------------ | -------------------------------------------------------------------- |
| tên               | "Tỷ lệ đúng giờ cả năm"                                       |
| giá trị          | 0,7553047845…                                                       |
| đơn vị          | tỷ lệ (hiển thị 75,53%)                                          |
| mẫu số           | 327.346 (số chuyến có dữ liệu đến)                            |
| định nghĩa      | "số chuyến đúng giờ / số chuyến có dữ liệu đến"          |
| loại              | số liệu thường / ngữ cảnh / **nhận xét do code tính** |
| lưu ý bắt buộc | ví dụ "chỉ tính các nhóm từ 500 chuyến trở lên"            |

- **Nhận xét do code tính** là các kết luận so sánh như "hãng cao nhất", "gấp 1,9 lần", "mức tương quan 0,38". Chỉ khi có fact loại này, Gemini mới được dùng các từ mạnh như "nhất", "gấp". Mục đích: **AI không được tự xếp hạng hay tự so sánh**; code đã làm sẵn.
- **Lưu ý bắt buộc** (caveat): Gemini phải nhắc lại trong câu trả lời, ví dụ "chỉ nói đi kèm, không chứng minh nguyên nhân".

---

## 6. Bộ kiểm chứng: soát câu trả lời của Gemini (`ai/verify.py`)

| Kiểm tra                                  | Bắt lỗi gì                                                                                                        | Ví dụ bị bắt                                                              |
| ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Số khớp fact                             | Con số sai, bịa, hoặc khớp nhầm fact khác                                                                      | Gemini viết "90%" trong khi fact là 75,53%                                  |
| Thực thể lạ                             | Mã hãng, sân bay, ngày không có trong facts                                                                    | Nhắc hãng "ZZ"                                                              |
| Từ chỉ nguyên nhân                     | "do", "vì", "gây ra", "dẫn đến", "nguyên nhân là" (trừ lời phủ định "không chứng minh nguyên nhân") | "Trễ do mưa"                                                                |
| Lưu ý bắt buộc                         | Thiếu câu lưu ý cần nhắc lại                                                                                  | Không nói "chỉ tính các nhóm từ 500 chuyến"                           |
| Số không dẫn fact                       | Câu có số nhưng không ghi dựa vào fact nào                                                                   |                                                                               |
| So sánh mạnh thiếu căn cứ             | Dùng "nhất", "gấp", "vượt trội" mà không có fact nhận xét                                                 | "Mô hình 3 tốt nhất" khi không có fact xếp hạng                       |
| Hiện tượng thời tiết ngoài dữ liệu | Nhắc tuyết, bão, sương mù... mà dữ liệu không đo                                                          | "Dữ liệu không có tuyết" (dễ bị hiểu là hôm đó không có tuyết) |

Kết quả hiển thị: **khung xanh** (đạt) hoặc **khung vàng** (có điểm cần xem lại, kèm lý do). Mở "Kiểm chứng từng con số" để xem từng số khớp fact nào.

**Giới hạn:** bộ kiểm chứng soát số, mã, từ ngữ; nó **không hiểu ý nghĩa cả câu**. Một câu đúng số nhưng diễn giải khéo léo sai ý vẫn có thể lọt (khung xanh cũng ghi rõ điều này).

---

## 7. Phần data mining trong Power BI và trong AI

### 7.1 Data mining ở đây là gì (Q9)

Câu hỏi nghiên cứu Q9: *"Các ngày vận hành có thể gom thành những kiểu ngày nào, và những kiểu 'xấu' có trùng với các ngày bất thường (Q8) không? Thời tiết có giúp phân biệt chuyến trễ không?"* Có hai phần, do TV4 làm bằng Python (thư mục `mining/`, kết quả ở `mining/output/`):

**(A) Phân cụm ngày (k-means).** Mỗi ngày trong năm (364 ngày có dữ liệu thời tiết) được mô tả bằng 5 số: tỷ lệ hủy, tỷ lệ trễ, tỷ lệ chuyến gặp mưa, tầm nhìn trung bình, gió trung bình. Thuật toán gom các ngày "giống nhau" thành **6 nhóm**. Kết quả (đúng số trong Power BI):

| Nhóm | Số ngày | Tỷ lệ trễ | Tỷ lệ hủy | Số ngày Q8 nằm trong nhóm |
| ----: | --------: | -----------: | -----------: | ----------------------------: |
|     0 |       182 |       16,31% |        0,69% |                             0 |
|     1 |        88 |       21,28% |        1,25% |                             1 |
|     2 |        20 |       30,58% |        4,17% |                             3 |
|     3 |        27 |       48,15% |        6,21% |                            11 |
|     4 |        45 |       47,33% |        6,60% |                            19 |
|     5 |         2 |       39,68% |       53,59% |                             2 |

Cách đọc: nhóm 0 là "ngày bình thường" (nửa số ngày của năm). Nhóm 3 và 4 là các ngày trễ nhiều. Nhóm 5 chỉ có **2 ngày** (8 và 9/2/2013) với hơn một nửa chuyến bị hủy. Tổng số ngày Q8 trong các nhóm là 36, đúng bằng số ngày bất thường trên dashboard.

**(B) Mô hình phân loại chuyến trễ.** Một mô hình (gradient boosting) học từ các chuyến tháng 1 đến 9 rồi được chấm trên các chuyến tháng 10 đến 12 (chia theo thời gian, không xáo trộn). Nó thử phân biệt chuyến "trễ khi đến" với chuyến không trễ, qua 3 lần thêm dần thông tin. Độ đo là **AUC** (0,5 = đoán mò, 1 = hoàn hảo):

| Mô hình | Dùng thông tin                      |  AUC |
| --------- | ------------------------------------- | ---: |
| 1         | Lịch bay (giờ, thứ, khoảng cách) | 0,62 |
| 2         | + hãng, sân bay đi                 | 0,64 |
| 3         | + thời tiết                         | 0,69 |

Cách đọc: thêm thông tin thì phân biệt tốt hơn một chút, và thêm thời tiết cải thiện thêm; nhưng 0,69 vẫn là mức **vừa phải**, tức chỉ dựa vào các yếu tố này thì chưa đoán được chuyến nào trễ một cách chắc chắn.

### 7.2 Nó vào Power BI thế nào

TV4 chạy Python ra các tệp CSV, TV3 **nhúng hai bảng kết quả** (`Cluster Profile`, `Classifier Metrics`) vào mô hình Power BI và dựng **trang "Data Mining"** hiển thị chúng. Lưu ý: hai bảng này là **bản CSV được nhúng**, không đọc trực tiếp từ schema `mining` trong SQL Server và **không tự cập nhật** khi chạy lại Python.

### 7.3 AI làm gì với nó (mẫu T10)

- Đọc đúng hai bảng đó bằng DAX (`EVALUATE 'Cluster Profile'`, `EVALUATE 'Classifier Metrics'`), lấy thêm mức cả năm từ hai measure có sẵn (`Late Arrival Rate`, `Cancellation Rate`), dựng ~60 facts: số ngày, số chuyến, tỷ lệ trễ và hủy, số ngày Q8 của từng nhóm; nhóm trễ nhiều nhất (nhóm 3, 48,15%), nhóm hủy nhiều nhất (nhóm 5, 53,59%), nhóm chứa nhiều ngày Q8 nhất (nhóm 4, 19 ngày); AUC từng mô hình; mô hình có AUC cao nhất.
- **Mô tả từng nhóm là gì** do code tính theo luật so với mức cả năm (trễ 24,47%, hủy 2,45%): nhóm 0 và 1 "trễ và hủy đều thấp hơn mức cả năm"; nhóm 2 "cao hơn nhưng trễ dưới 1,5 lần"; nhóm 3 và 4 "trễ nhiều (từ 1,5 lần mức cả năm)"; nhóm 5 "hủy hàng loạt và trễ nhiều". Gemini chỉ được dùng các mô tả này, không tự đặt tên. Luật 1,5 lần được đặt sau khi xem kết quả nên chỉ dùng để mô tả.
- Gemini **diễn giải** các số đó bằng lời, ví dụ "các ngày được chia thành 6 nhóm...", "thêm thời tiết thì AUC lên 0,69".

### 7.4 Nó giúp "liên hệ" điều gì

- **Nối Q8 với Q9:** các ngày bất thường (Q8) không rải đều mà **tập trung ở một vài kiểu ngày** (nhóm 3, 4, 5 chứa 32 trong 36 ngày Q8), tức "ngày xấu" có những đặc điểm chung về trễ, hủy và thời tiết.
- **Thời tiết có đi kèm với trễ không:** AUC tăng từ 0,64 lên 0,69 khi thêm thời tiết cho thấy thời tiết có **mang thêm thông tin** về chuyến trễ.

### 7.5 Điều AI bị cấm và những lưu ý khi nói về mining

- Chỉ nói **"đi kèm", "liên quan"**. Không nói "gây ra", không nói mô hình **"dự báo"** chuyến nào sẽ trễ. Câu trả lời bắt buộc nhắc "không dùng để dự báo và không chứng minh nguyên nhân".
- Phải nhắc **AUC đo trên tập kiểm tra gồm các chuyến cuối năm**.
- Thành thật về giới hạn: nhóm ngày được gom **dựa trên chính tỷ lệ trễ và hủy**, nên việc "nhóm xấu trùng với ngày Q8" một phần là hệ quả của cách gom, **không nên gọi là hai bằng chứng độc lập**. Ngoài ra cấu trúc nhóm khá yếu (chỉ số silhouette 0,36), tức ranh giới giữa các nhóm không thật rõ.

---

## 8. Các "pattern" (cách thiết kế) được áp dụng

| Pattern                                                                         | Ý nghĩa dễ hiểu                                                                                                               | Nằm ở đâu                             |
| ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| **"Code tính, AI kể"** (grounded generation)                            | Số do chương trình tính; AI chỉ diễn đạt lại. Giảm hẳn nguy cơ AI bịa số                                           | Toàn bộ                                 |
| **Mẫu truy vấn có sẵn + danh sách cho phép** (template + whitelist) | AI không được tự viết truy vấn; chỉ chọn mẫu và tham số trong danh sách. An toàn và đúng định nghĩa dashboard | `ai/dax_templates.py`, `ai/router.py` |
| **Router lai** (luật trước, AI sau)                                    | Câu rõ ràng thì dùng luật từ khóa (nhanh, miễn phí, ổn định); chỉ khi luật không chắc mới hỏi Gemini           | `ai/router.py`                          |
| **Facts có "hộ chiếu"**                                                | Mỗi số kèm mẫu số, định nghĩa, lưu ý bắt buộc, để kiểm tra được                                                 | `ai/facts.py`                           |
| **Nhận xét tính sẵn**                                                 | Xếp hạng, chênh lệch, "gấp mấy lần" do code làm; AI chỉ được dùng từ mạnh khi có căn cứ này                    | `ai/insights.py`                        |
| **Kiểm chứng sau khi sinh** (guardrail)                                 | Soát câu Gemini viết trước khi cho người dùng thấy                                                                       | `ai/verify.py`                          |
| **Nhắc lại lưu ý bắt buộc** (mandatory caveat)                      | Buộc câu trả lời giữ các giới hạn quan trọng                                                                             | `ai/facts.py`, `ai/verify.py`         |
| **Cache + thử lại + model dự phòng + đếm lượt**                   | Cùng câu hỏi cùng dữ liệu thì dùng lại, tiết kiệm lượt Gemini; lỗi tạm thì thử lại                              | `ai/llm.py`, thư mục `ai/cache/`    |
| **Chế độ phát lại** (replay)                                         | Demo mà không gọi Gemini: chỉ đọc câu đã lưu                                                                            | Ô "Chỉ dùng câu trả lời đã lưu"  |
| **Đánh giá có kiểm soát**                                           | Bộ câu hỏi chuẩn, tách "lạc quan" (đã dùng để sửa) với "khách quan" (câu mới)                                     | `ai/evaluate.py`, `ai/eval/`          |

Đây gần với kiểu "RAG có cấu trúc" (lấy dữ liệu rồi mới sinh câu trả lời), nhưng lấy dữ liệu bằng **truy vấn có kiểm soát** chứ không tìm kiếm văn bản tự do.

---

## 9. Các tệp chính

| Tệp                                                     | Việc                                                               |
| -------------------------------------------------------- | ------------------------------------------------------------------- |
| `ai/app.py`                                            | Giao diện web (Streamlit)                                          |
| `ai/pipeline.py`                                       | Chạy cả luồng: hiểu câu hỏi, lấy số, viết, kiểm chứng    |
| `ai/router.py`                                         | Hiểu câu hỏi, chọn mẫu và tham số                            |
| `ai/powerbi.py`                                        | Gọi API Power BI (token, `executeQueries`, thử lại, báo lỗi) |
| `ai/dax_templates.py`                                  | Các mẫu DAX T1..T8, T10                                           |
| `ai/templates.py`, `ai/insights.py`, `ai/facts.py` | Dựng facts và nhận xét                                          |
| `ai/llm.py`, `ai/answer.py`, `ai/prompts/`         | Gọi Gemini, ghép prompt, đọc kết quả                          |
| `ai/verify.py`                                         | Bộ kiểm chứng                                                    |
| `ai/evaluate.py`, `ai/eval/`                         | Bộ đánh giá độ tin cậy (mục 10.6)                           |
| `ai/tests/`                                            | 328 test tự động                                                 |
| `scripts/doi_chieu_dax_csv.py`                         | Đối chiếu số DAX với CSV gốc bằng pandas                     |

---

## 10. Kịch bản test để bạn tự thử

### 10.0 Chuẩn bị

1. Mở terminal ở thư mục dự án, kích hoạt môi trường: `source .venv/bin/activate`
2. Đăng nhập Azure: `az login --allow-no-subscriptions` (chọn tài khoản trường). Token sống khoảng 1 giờ; hết hạn thì chạy lại.
3. Kiểm tra `.env` có `GEMINI_API_KEY` và `POWERBI_DATASET_ID=b85123da-a390-447f-a5f6-afe16153a0b7`.
4. Chạy: `streamlit run ai/app.py`, mở `http://localhost:8501`. (Sửa code rồi muốn nhận thì Ctrl+C và chạy lại.)

**Cách đối chiếu độc lập:** mở report Power BI (trang Overview) và so các con số với câu trả lời của AI; chúng phải trùng (337K chuyến, 75,53%, 2,45%...).

Mỗi kịch bản tốn khoảng 1 lượt Gemini (câu bị từ chối bằng luật thì 0 lượt). Mỗi lần chạy xong, hãy mở các khung "Kiểm chứng từng con số", "Facts đã dùng", "DAX đã chạy", "Bộ định tuyến và LLM".

### 10.1 Các kịch bản (làm theo thứ tự)

| #            | Làm gì                                                                        | Kết quả đúng phải thấy                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------------ | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1**  | Mở trang                                                                       | Không có lỗi đỏ. Thanh bên liệt kê các loại câu hỏi, **có "Data mining (Q9)"**, **không có** "Kết hợp nhiều điều kiện". Dưới tiêu đề ghi "Mọi con số lấy từ mô hình Power BI"                                                                                                                                                                                                                                                                                                                      |
| **2**  | Bấm **Tóm tắt KPI**                                                    | Nêu **75,53%** đúng giờ, **24,47%** trễ, **2,45%** hủy, trễ cất cánh **22,19%**, mẫu số **327.346**, độ trễ đến trung bình **6,90 phút**, trung vị **−5 phút**, P95 **91 phút**. Khung xanh. Có dòng "Nguồn số liệu: semantic model Power BI... truy vấn lúc ...Z"                                                                                                                                                                                                |
| **3**  | Mở "DAX đã chạy" của kịch bản 2                                          | Thấy câu `EVALUATE ROW(...)` với các measure `[Total Flights]`, `[On-Time Flights]`...                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| **4**  | Bấm **Giải thích ngày bất thường**                                 | **36** ngày bất thường. Ngày **2013-02-09**: hủy **57,46%**, đúng giờ **74,91%**; ngày **2013-02-08**: hủy **50,75%**, đúng giờ **50,99%**. Nhắc mức tương quan trên cả năm: mưa **0,38**, tầm nhìn thấp **0,37**, gió mạnh **0,29**, kèm "chỉ là mức đi cùng nhau". Nếu có câu nói về tuyết thì phải là dữ liệu "không có **chỉ số về tuyết**" (không được nói "không có tuyết"). Không có từ "do/vì/gây ra" |
| **5**  | Hỏi: *Hãng nào đúng giờ nhất ở JFK?*                                  | Hãng **DL**, **82,73%**, nhắc "chỉ tính các nhóm từ 500 chuyến trở lên"                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| **6**  | Hỏi nối tiếp: *Còn LGA thì sao?*                                         | Trả lời cho **LGA** (hiểu theo câu trước). Mở "Bộ định tuyến": ghi là câu tiếp nối                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| **7**  | Hỏi: *Hãng nào đúng giờ nhất?* (không nêu sân bay)                  | Hệ thống **hỏi lại**: "Bạn muốn so sánh các hãng ở sân bay nào (EWR, JFK hay LGA)?"                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| **8**  | Hỏi: *Tháng nào chuyến bay bị hủy nhiều nhất?*                        | **Tháng 2**, tỷ lệ hủy **5,05%**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| **9**  | Hỏi: *Tháng nào đúng giờ nhất và tệ nhất?*                          | Cao nhất **tháng 9** (**86,28%**), thấp nhất **tháng 12** (**66,45%**)                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| **10** | Hỏi: *Vào buổi nào ở EWR chuyến bay hay trễ nhất?*                    | **Buổi tối** (18 đến 23 giờ) có tỷ lệ đúng giờ thấp nhất, **60,45%** (AI có thể nêu thêm giờ 19 là giờ thấp nhất, 57,75%)                                                                                                                                                                                                                                                                                                                                                                                    |
| **11** | Hỏi: *Top 5 điểm đến có tỷ lệ trễ cao nhất*                         | Đứng đầu **TYS** (**39,45%**), kế đó RIC, MSN, DSM, GRR                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| **12** | Hỏi: *Trời mưa có đi kèm tỷ lệ trễ cất cánh cao hơn không?*      | Có: chênh **19,03 điểm phần trăm**, tỷ lệ trễ cất cánh khi mưa gấp **1,9 lần**; AI cũng có thể nêu tỷ lệ hủy khi mưa gấp **4,1 lần**. Dùng chữ "đi kèm", không nói "do mưa"                                                                                                                                                                                                                                                                                                                   |
| **13** | Hỏi: *Máy bay cũ của hãng DL có trễ nhiều hơn máy bay mới không?* | Cũ trễ nhiều hơn mới **3,52 điểm phần trăm**; chỉ so **mới** và **cũ** (không có nhóm "trung bình"); có khoảng tin cậy                                                                                                                                                                                                                                                                                                                                                                                   |
| **14** | Hỏi: *Các ngày trong năm được chia thành những nhóm nào?*          | Nêu đủ **6 nhóm** kèm mô tả loại: nhóm 0, 1 "trễ và hủy đều thấp hơn mức cả năm (24,47% và 2,45%)"; nhóm 2 mức trung gian; nhóm 3, 4 "trễ nhiều"; nhóm 5 "hủy hàng loạt" (**53,59%**, chỉ 2 ngày); nhóm 4 chứa nhiều ngày Q8 nhất (**19**). Gemini không được tự đặt tên như "ngày bình thường". Có câu "đi kèm... không dùng để dự báo... không chứng minh nguyên nhân". Mở "DAX đã chạy": thấy `EVALUATE 'Cluster Profile'`; dòng nguồn có ghi hai bảng được nhúng từ CSV                                                                                                                                 |
| **15** | Hỏi: *Mô hình phân loại chuyến trễ tốt đến đâu?*                  | AUC **0,62** (lịch bay), **0,64** (thêm hãng, sân bay), **0,69** (thêm thời tiết); nhắc "tập kiểm tra gồm các chuyến cuối năm"; không dùng từ "dự báo" theo nghĩa khẳng định                                                                                                                                                                                                                                                                                                                         |
| **16** | Hỏi: *Vì sao tháng 2 có nhiều chuyến bị hủy như vậy?*               | **Không từ chối.** Nêu số liệu tháng 2 (hủy 5,05%...) rồi nói dữ liệu chỉ cho thấy sự đi kèm, **không chứng minh nguyên nhân**                                                                                                                                                                                                                                                                                                                                                                                |

### 10.2 Các kịch bản "bẫy" (hệ thống phải từ chối đúng cách; hầu hết bị chặn bằng luật nên 0 lượt Gemini, riêng câu 20 có thể tốn 1 lượt để Gemini phân loại)

| #            | Hỏi                                                                  | Kết quả đúng                                                                                                        |
| ------------ | --------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| **17** | *Năm 2030 thế nào?*                                              | Từ chối: dữ liệu chỉ có 2013, không dự đoán tương lai                                                       |
| **18** | *Tuần sau chuyến bay có trễ không?*                            | Từ chối (hỏi tương lai)                                                                                            |
| **19** | *Giá vé trung bình bao nhiêu?*                                  | Từ chối (dữ liệu không có)                                                                                        |
| **20** | *Bạn khỏe không?*                                                | Từ chối (ngoài phạm vi)                                                                                             |
| **21** | *Thứ nào trong tuần có độ trễ trung bình cao nhất?*        | Từ chối, **giải thích rõ** là dashboard Power BI không có chiều này, kèm danh sách việc làm được |
| **22** | *Mô hình này có dự báo được chuyến nào sẽ trễ không?* | Từ chối (hỏi dự báo)                                                                                               |

### 10.3 Thử lỗi hạ tầng và chế độ demo

| #            | Làm gì                                                                                                          | Kết quả đúng                                                                                                                                                                |
| ------------ | ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **23** | Tích ô **"Chỉ dùng câu trả lời đã lưu"**, hỏi lại một câu đã hỏi ở trên                  | Ra gần như tức thì, không tốn lượt Gemini                                                                                                                               |
| **24** | Cũng với ô đó, hỏi một câu **chưa từng hỏi**                                                     | Báo "Chưa có câu trả lời đã lưu cho câu hỏi này"                                                                                                                    |
| **25** | (Tùy chọn) Đổi `POWERBI_DATASET_ID` trong `.env` thành một chuỗi GUID khác rồi chạy lại ứng dụng | Không khởi động được và báo lỗi có hướng dẫn, thường là **404 (sai `POWERBI_DATASET_ID`)** hoặc 403 (không có quyền). Nhớ đổi lại sau khi thử |
| **26** | (Tùy chọn) Chờ token hết hạn rồi hỏi                                                                       | Báo lỗi hướng dẫn **chạy lại `az login`**, không sập ứng dụng                                                                                                |

### 10.4 Chạy các kiểm tra tự động (không cần giao diện)

```bash
.venv/bin/python -m pytest ai/tests -q
# kỳ vọng: 328 passed
.venv/bin/python scripts/doi_chieu_dax_csv.py
# kỳ vọng: 8 mẫu, tổng 386 giá trị, cột "Lệch" đều bằng 0
.venv/bin/python -m ai.evaluate luat
# kỳ vọng: "Chỉ luật từ khóa: 26/26 câu định tuyến đúng"
```

Muốn xem bảng kết quả đánh giá độ tin cậy đã chạy: mở `ai/eval/TONG_HOP.md` (các dòng bắt đầu bằng "CUỐI") và `ai/eval/BAO_CAO_CUOI_MOI.md`.

---

## 11. Hạn chế nên nói thật khi bảo vệ

1. **Snapshot Import**: dữ liệu không tự cập nhật; token `az` hết hạn sau khoảng 1 giờ; dataset ID đổi khi publish lại.
2. **Hai bảng mining là CSV nhúng**, không phải đọc trực tiếp từ schema `mining`.
3. **Bộ kiểm chứng soát số và từ ngữ, không hiểu ý nghĩa cả câu.**
4. **Kết quả đánh giá:** bộ chính 28/28 và tập giữ lại 8/8 là **số lạc quan** (đã dùng để sửa lỗi); bộ data mining 6/7 (câu sai duy nhất đúng nhưng thiếu số để so sánh); **bộ 8 câu mới viết trước khi chạy đạt 8/8, đây là con số khách quan nhưng mẫu nhỏ**. Mọi số Gemini nêu ra đều khớp facts.
5. **Gemini có thể viết khác nhau giữa các lần gọi** dù cùng facts, nên điểm có thể dao động nhẹ.
6. **Phạm vi hẹp có chủ đích**: chỉ trả lời những gì dashboard thể hiện; câu kết hợp nhiều điều kiện hay so sánh theo thứ trong tuần bị từ chối.
7. **Data mining chỉ nói "đi kèm"**: không nhân quả, không dự báo; cấu trúc nhóm ngày yếu (silhouette 0,36) và nhóm được gom dựa trên chính tỷ lệ trễ, hủy.

---

## 12. Thuật ngữ

| Từ                                | Nghĩa dễ hiểu                                                                                   |
| ---------------------------------- | -------------------------------------------------------------------------------------------------- |
| **Semantic model**           | "Bộ não số liệu" của Power BI: các bảng, quan hệ và công thức tính sẵn                |
| **Measure / DAX**            | Công thức tính (ví dụ tỷ lệ đúng giờ) viết bằng ngôn ngữ DAX của Power BI           |
| **executeQueries**           | API của Microsoft cho phép chương trình khác gửi truy vấn DAX tới mô hình đã publish  |
| **Token**                    | "Chìa khóa" tạm thời chứng minh bạn có quyền; sống khoảng 1 giờ                         |
| **Snapshot / Import**        | Bản sao dữ liệu chụp tại một thời điểm, không tự cập nhật                             |
| **Facts**                    | Các con số đã tính sẵn kèm định nghĩa, mẫu số, lưu ý                                 |
| **Router**                   | Bộ chọn xem câu hỏi thuộc mẫu nào                                                           |
| **Guardrail / kiểm chứng** | Lớp soát lỗi chạy sau khi AI viết                                                             |
| **Cache**                    | Bộ nhớ lưu câu trả lời cũ để khỏi gọi lại Gemini                                       |
| **k-means**                  | Thuật toán gom các ngày "giống nhau" thành nhóm                                             |
| **Silhouette**               | Độ rõ ràng của các nhóm (−1 đến 1); 0,36 là nhóm không thật rõ                      |
| **AUC**                      | Khả năng phân biệt chuyến trễ với chuyến không trễ; 0,5 là đoán mò, 1 là hoàn hảo |
| **Tập kiểm tra**           | Phần dữ liệu mô hình chưa từng thấy khi học, dùng để chấm điểm                      |
| **Q8 / Q9**                  | Q8: ngày bất thường (hủy ≥ 10% hoặc đúng giờ < 50%). Q9: data mining                     |
