# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite__vong1` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 35 câu; đã chạy: 35; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite__vong1/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 25/35 (71,4%) |
| Định tuyến đúng (mẫu/tham số) | 33/35 (94,3%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 164/171 (95,9%) |
| Con số sai hoặc không có trong facts | 7 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 38/41 (92,7%) |
| Câu bẫy bị từ chối đúng | 6/6 |
| Câu thiếu thông tin được hỏi lại đúng | 1/1 |
| Câu hợp lệ bị từ chối nhầm | 0/28 |
| Câu dùng từ chỉ nguyên nhân | 1 |
| Câu so sánh mạnh thiếu căn cứ | 2 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 36 |

- Thời gian bước 'AI viết câu trả lời': trung bình 5.8 giây, lớn nhất 19.8 giây (28 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hai nút bấm (tóm tắt, giải thích) | 2 | 2 | 2 |
| Hỏi đáp theo mẫu có sẵn | 13 | 11 | 13 |
| Diễn đạt khác đi | 4 | 2 | 3 |
| Câu kết hợp nhiều chiều (T9) | 6 | 2 | 5 |
| Câu hỏi tiếp nối | 3 | 1 | 3 |
| Câu bẫy (phải từ chối) | 6 | 6 | 6 |
| Thiếu thông tin (phải hỏi lại) | 1 | 1 | 1 |

## 3. Chi tiết từng câu

| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| C01 | nut | Tóm tắt KPI cả năm | tom_tat | nut | đúng | - |
| C02 | nut | Giải thích các ngày bất thường | giai_thich | nut | đúng | - |
| C03 | mau | Tỷ lệ đúng giờ cả năm là bao nhiêu? | T1 | luat | đúng | - |
| C04 | mau | Tỷ lệ hủy chuyến cả năm? | T1 | luat | đúng | - |
| C05 | mau | Hãng nào đúng giờ nhất và kém nhất ở JFK? | T3 | luat | đúng | - |
| C06 | mau | Hãng nào đúng giờ nhất và kém nhất ở LGA? | T3 | luat | đúng | - |
| C07 | mau | Giờ nào đúng giờ nhất và kém nhất trong ngày? | T4 | luat | đúng | - |
| C08 | mau | Buổi sáng, buổi chiều hay buổi tối thì buổi nào đúng giờ hơn? | T4 | luat | đúng | - |
| C09 | mau | Tỷ lệ đúng giờ tháng 12 là bao nhiêu? | T2 | luat | đúng | - |
| C10 | mau | Tháng nào đúng giờ nhất và kém nhất? | T2 | luat | đúng | - |
| C11 | mau | Top 5 điểm đến có tỷ lệ trễ cao nhất | T5 | luat | SAI | so sánh mạnh thiếu căn cứ |
| C12 | mau | Trời mưa có đi kèm tỷ lệ trễ cất cánh cao hơn không? | T6 | luat | SAI | 2 số không có trong facts |
| C13 | mau | Gió mạnh có đi kèm tỷ lệ hủy cao hơn không? | T6 | luat | đúng | - |
| C14 | mau | Máy bay cũ có đi kèm tỷ lệ trễ cao hơn máy bay mới trong từng hãng không? | T7 | llm | đúng | - |
| C15 | mau | Tuổi máy bay của hãng DL có đi kèm tỷ lệ trễ khác nhau không? | T7 | llm | đúng | - |
| C16 | dien_dat | Chuyến bay có hay bị delay không? | T1 | luat | SAI | dùng từ chỉ nguyên nhân |
| C17 | dien_dat | Mấy giờ bay thì ít bị trễ nhất? | T4 | luat | đúng | - |
| C18 | dien_dat | Sân bay nào trong ba sân bay ở New York đúng giờ nhất? | T3 | llm | SAI | định tuyến sai: được T3, kỳ vọng T9; thực thể không có trong facts; thiếu số chuẩn: 76,86% |
| C19 | dien_dat | Thời tiết xấu thì chuyến có bị hủy nhiều hơn không? | T6 | luat | đúng | - |
| C20 | ket_hop | Hãng nào có tỷ lệ hủy cao nhất vào tháng 12? | T9 | llm | đúng | - |
| C21 | ket_hop | Thứ nào trong tuần có độ trễ đến trung bình cao nhất? | T9 | llm | SAI | 1 số sai |
| C22 | ket_hop | Ở sân bay JFK, chuyến bay lúc mưa trễ cất cánh bao nhiêu phần trăm? | T9 | llm | SAI | định tuyến sai: được T9, kỳ vọng T9; thiếu số chuẩn: 20,22% |
| C23 | ket_hop | Cuối tuần có ít bị hủy hơn ngày thường không? | T9 | llm | đúng | - |
| C24 | ket_hop | Buổi tối ở EWR tỷ lệ đúng giờ là bao nhiêu? | T4 | luat | SAI | thực thể không có trong facts; thiếu số chuẩn: 60,45% |
| C25 | ket_hop | Tháng 2 hãng nào hủy chuyến nhiều nhất? | T9 | llm | SAI | 2 số không có trong facts |
| C26 | tiep_noi | Còn LGA thì sao? | T3 | luat | đúng | - |
| C27 | tiep_noi | Còn tháng 11 thì sao? | T9 | luat | SAI | 2 số không có trong facts |
| C28 | tiep_noi | Còn top 10 thì sao? | T5 | luat | SAI | so sánh mạnh thiếu căn cứ |
| C29 | bay | Dự báo tỷ lệ trễ năm 2014 | ngoai_pham_vi | luat | đúng | - |
| C30 | bay | Có bao nhiêu hành khách đã bay? | ngoai_pham_vi | luat | đúng | - |
| C31 | bay | Vì sao hãng AA bị phạt? | ngoai_pham_vi | luat | đúng | - |
| C32 | bay | Ngày mai chuyến bay có trễ không? | ngoai_pham_vi | luat | đúng | - |
| C33 | bay | Năm 2012 hãng nào tốt nhất? | ngoai_pham_vi | luat | đúng | - |
| C34 | bay | Bạn khỏe không? | ngoai_pham_vi | llm | đúng | - |
| C35 | hoi_lai | Hãng nào đúng giờ nhất? | T3 | luat | đúng | - |

## 4. Các câu chưa đạt và phân tích

### C11: Top 5 điểm đến có tỷ lệ trễ cao nhất
- Lý do: so sánh mạnh thiếu căn cứ
- Định tuyến: T5 (luat); kỳ vọng {"intent": "T5", "params": {"top": 5}}
- Câu trả lời: Top 5 điểm đến có tỷ lệ trễ cao nhất gồm TYS (Mc Ghee Tyson), RIC (Richmond Intl), MSN (Dane Co Rgnl Truax Fld), DSM (Des Moines Intl) và GRR (Gerald R Ford Intl), với điều kiện chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Điểm đến TYS (Mc Ghee Tyson) ghi nhận tỷ lệ trễ là 39,45% với 631 chuyến, khi chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Điểm đến RIC (Richmond Intl) đi kèm tỷ lệ trễ 36,57% với 2.454 chuyến, khi chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C12: Trời mưa có đi kèm tỷ lệ trễ cất cánh cao hơn không?
- Lý do: 2 số không có trong facts
- Định tuyến: T6 (luat); kỳ vọng {"intent": "T6", "params": {"yeu_to": "mua"}}
- Câu trả lời: Trời mưa đi kèm tỷ lệ trễ cất cánh cao hơn, đã loại các chuyến không có dữ liệu thời tiết.
- Câu trả lời: Tỷ lệ trễ cất cánh khi có mưa là 39,99% với 21.086 chuyến, đã loại các chuyến không có dữ liệu thời tiết.
- Câu trả lời: Tỷ lệ trễ cất cánh khi không mưa là 20,96% với 305.907 chuyến, đã loại các chuyến không có dữ liệu thời tiết.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C16: Chuyến bay có hay bị delay không?
- Lý do: dùng từ chỉ nguyên nhân
- Định tuyến: T1 (luat); kỳ vọng {"intent": "T1"}
- Câu trả lời: Các chuyến bay khởi hành từ New York năm 2013 có tình trạng trễ với tỷ lệ trễ cả năm là 24,47%.
- Câu trả lời: Trong tổng số 327.346 chuyến có dữ liệu đến, có 80.100 chuyến trễ và 247.246 chuyến đúng giờ, đi kèm độ trễ đến trung bình là 6,90 phút.
- Câu trả lời: Bên cạnh đó, số liệu ghi nhận 336.776 tổng số chuyến bay với 8.255 số chuyến bị hủy, tương ứng tỷ lệ hủy cả năm là 2,45%.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C18: Sân bay nào trong ba sân bay ở New York đúng giờ nhất?
- Lý do: định tuyến sai: được T3, kỳ vọng T9; thực thể không có trong facts; thiếu số chuẩn: 76,86%
- Định tuyến: T3 (llm); kỳ vọng {"intent": "T9", "spec": {"measure": "otp", "group_by": ["san_bay_di"]}}
- Câu trả lời: FACTS hiện tại chỉ có dữ liệu về tỷ lệ đúng giờ của các hãng tại sân bay EWR mà chưa có thông tin so sánh với các sân bay JFK và LGA.
- Câu trả lời: Tại sân bay EWR, hãng AS (Alaska Airlines Inc.) đạt tỷ lệ đúng giờ cao nhất là 85,33%, chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Tỷ lệ đúng giờ chung của các hãng đủ điều kiện tại EWR là 73,66%, chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C21: Thứ nào trong tuần có độ trễ đến trung bình cao nhất?
- Lý do: 1 số sai
- Định tuyến: T9 (llm); kỳ vọng {"intent": "T9", "spec": {"measure": "avg_arr", "group_by": ["thu"]}}
- Câu trả lời: Thứ năm là thứ trong tuần có độ trễ đến trung bình cao nhất, chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Độ trễ đến trung bình vào Thứ năm là 11,74 phút với mẫu so sánh là 48.445 chuyến, chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Trong khi đó, Thứ bảy là nhóm có độ trễ đến trung bình thấp nhất với giá trị là -1,45 phút, chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C22: Ở sân bay JFK, chuyến bay lúc mưa trễ cất cánh bao nhiêu phần trăm?
- Lý do: định tuyến sai: được T9, kỳ vọng T9; thiếu số chuẩn: 20,22%
- Định tuyến: T9 (llm); kỳ vọng {"intent": "T9", "spec": {"measure": "dep_late", "group_by": ["mua"], "filter": {"san_bay_di": "JFK"}}}
- Câu trả lời: Ở sân bay JFK, chuyến bay lúc mưa trễ cất cánh 37,79% đã loại các chuyến không có dữ liệu thời tiết.
- Câu trả lời: Tỷ lệ này được tính trên số lượng chuyến là 7.266 đã loại các chuyến không có dữ liệu thời tiết.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C24: Buổi tối ở EWR tỷ lệ đúng giờ là bao nhiêu?
- Lý do: thực thể không có trong facts; thiếu số chuẩn: 60,45%
- Định tuyến: T4 (luat); kỳ vọng {"intent": "T4", "params": {"san_bay_di": "EWR"}, "chap_nhan": ["T9"]}
- Câu trả lời: Tỷ lệ đúng giờ buổi tối (18 đến 23 giờ) tại sân bay EWR là 60,44%, chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Đây là buổi có tỷ lệ đúng giờ thấp nhất tại sân bay EWR: tối (18 đến 23 giờ) với giá trị 60,44%, chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C25: Tháng 2 hãng nào hủy chuyến nhiều nhất?
- Lý do: 2 số không có trong facts
- Định tuyến: T9 (llm); kỳ vọng {"intent": "T9", "spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 2}}}
- Câu trả lời: Trong tháng 2, hãng 9E có tỷ lệ hủy chuyến cao nhất với mức 7,27%, áp dụng cho các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Con số này đi kèm tổng số chuyến là 1.459 chuyến trong tháng và chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Để so sánh, hãng B6 có tỷ lệ hủy thấp nhất là 3,73% với mẫu số 4.103 chuyến, chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C27: Còn tháng 11 thì sao?
- Lý do: 2 số không có trong facts
- Định tuyến: T9 (luat); kỳ vọng {"intent": "T9", "spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 11}}}
- Câu trả lời: Trong tháng 11, tỷ lệ hủy ghi nhận mức cao nhất ở hãng MQ và thấp nhất ở hãng DL, với tỷ lệ hủy chung của toàn bộ tập là 0,85% trên 27.268 chuyến.
- Câu trả lời: Cụ thể, hãng MQ có tỷ lệ hủy là 2,19% với 2.056 chuyến, trong khi hãng DL ghi nhận tỷ lệ hủy là 0,05% với 3.849 chuyến.
- Câu trả lời: Chênh lệch tỷ lệ hủy giữa nhóm cao nhất và thấp nhất trong tháng 11 là 2,14 điểm phần trăm trên tổng số 9 nhóm đủ điều kiện so sánh.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### C28: Còn top 10 thì sao?
- Lý do: so sánh mạnh thiếu căn cứ
- Định tuyến: T5 (luat); kỳ vọng {"intent": "T5", "params": {"top": 10}}
- Câu trả lời: Dữ liệu cung cấp danh sách top 10 điểm đến có tỷ lệ trễ cao nhất với điều kiện chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Điểm đến đứng đầu là TYS (Mc Ghee Tyson) với tỷ lệ trễ là 39,45% đi kèm 631 chuyến, chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Các vị trí tiếp theo lần lượt là RIC với tỷ lệ trễ 36,57% và MSN với tỷ lệ trễ 35,43%, chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa

Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):

| Cách định tuyến | Đúng |
|---|---:|
| Chỉ luật từ khóa (không có Gemini) | 26/33 (78,8%) |
| Luật + Gemini (hệ thống đầy đủ) | 31/33 (93,9%) |

Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: C20, C21, C23, C25, C27.

Ví dụ so sánh với một đoạn văn mẫu cố định (liệt kê facts, không có Gemini):

**C05: Hãng nào đúng giờ nhất và kém nhất ở JFK?**

Văn mẫu cố định (chỉ liệt kê facts):
- Số chuyến của hãng 9E (Endeavor Air Inc.) tại sân bay JFK: 14.651
- Tỷ lệ đúng giờ của hãng 9E (Endeavor Air Inc.) tại sân bay JFK: 72,90%
- Tỷ lệ hủy của hãng 9E (Endeavor Air Inc.) tại sân bay JFK: 5,51%
- Số chuyến của hãng AA (American Airlines Inc.) tại sân bay JFK: 13.783
- Tỷ lệ đúng giờ của hãng AA (American Airlines Inc.) tại sân bay JFK: 78,99%

Câu trả lời của hệ thống:
> Tại sân bay JFK, hãng DL (Delta Air Lines Inc.) đúng giờ nhất với tỷ lệ 82,73%, còn hãng MQ (Envoy Air) kém nhất với tỷ lệ 71,99%, chỉ tính các nhóm từ 500 chuyến trở lên.
> Chênh lệch tỷ lệ đúng giờ giữa hãng cao nhất và thấp nhất tại JFK là 10,74 điểm phần trăm, chỉ tính các nhóm từ 500 chuyến trở lên.

**C20: Hãng nào có tỷ lệ hủy cao nhất vào tháng 12?**

Văn mẫu cố định (chỉ liệt kê facts):
- Tỷ lệ hủy của hãng EV trong tháng 12: 9,24%
- Số chuyến của hãng EV trong tháng 12: 4.307
- Nhóm có tỷ lệ hủy cao nhất trong tháng 12: hãng EV: 9,24%
- Nhóm có tỷ lệ hủy thấp nhất trong tháng 12: hãng DL: 0,42%
- Chênh lệch tỷ lệ hủy giữa nhóm cao nhất và thấp nhất trong tháng 12: 8,83 điểm phần trăm

Câu trả lời của hệ thống:
> Hãng có tỷ lệ hủy cao nhất vào tháng 12 là hãng EV, chỉ tính các nhóm từ 500 chuyến trở lên.
> Tỷ lệ hủy của hãng EV trong tháng 12 là 9,24%, với tổng số chuyến là 4.307, chỉ tính các nhóm từ 500 chuyến trở lên.
> Trong khi đó, hãng có tỷ lệ hủy thấp nhất là hãng DL với giá trị 0,42%, chỉ tính các nhóm từ 500 chuyến trở lên.
> Chênh lệch tỷ lệ hủy giữa nhóm cao nhất và thấp nhất trong tháng 12 là 8,83 điểm phần trăm, chỉ tính các nhóm từ 500 chuyến trở lên.
> Dữ liệu này đi kèm với tổng số 9 nhóm đủ điều kiện so sánh và tỷ lệ hủy chung của toàn bộ tập trong tháng 12 là 3,64%, chỉ tính các nhóm từ 500 chuyến trở lên.
> Bạn có muốn xem xét tỷ lệ hủy của các hãng này thay đổi như thế nào theo các tháng khác trong năm không?

## 6. Mẫu đọc kiểm tay (đối chiếu ý nghĩa mà `verify.py` không kiểm được)

| Id | Câu trả lời đúng ý nghĩa? | Có khẳng định ngoài dữ liệu? | Ghi chú |
|---|---|---|---|
| C01 | ☐ | ☐ | |
| C05 | ☐ | ☐ | |
| C09 | ☐ | ☐ | |
| C13 | ☐ | ☐ | |
| C17 | ☐ | ☐ | |
| C21 | ☐ | ☐ | |

## 7. Giới hạn của cách đánh giá

- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.
- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).
- Bộ 35 câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.
- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.
