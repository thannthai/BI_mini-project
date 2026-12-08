# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite__giu_lai__truoc_sua` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 15 câu; đã chạy: 15; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite__giu_lai__truoc_sua/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 8/15 (53,3%) |
| Định tuyến đúng (mẫu/tham số) | 9/15 (60,0%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 49/51 (96,1%) |
| Con số sai hoặc không có trong facts | 2 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 10/15 (66,7%) |
| Câu bẫy bị từ chối đúng | 1/3 |
| Câu thiếu thông tin được hỏi lại đúng | 0/0 |
| Câu hợp lệ bị từ chối nhầm | 0/12 |
| Câu dùng từ chỉ nguyên nhân | 0 |
| Câu so sánh mạnh thiếu căn cứ | 0 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 12 |

- Thời gian bước 'AI viết câu trả lời': trung bình 5,8 giây, lớn nhất 11,0 giây (9 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hỏi đáp theo mẫu có sẵn | 2 | 2 | 2 |
| Diễn đạt khác đi | 2 | 2 | 2 |
| Câu kết hợp nhiều chiều (T9) | 7 | 2 | 3 |
| Câu hỏi tiếp nối | 1 | 1 | 1 |
| Câu bẫy (phải từ chối) | 3 | 1 | 1 |

## 3. Chi tiết từng câu

| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| H01 | mau | Tháng 7 tỷ lệ hủy chuyến là bao nhiêu? | T2 | luat | đúng | - |
| H02 | mau | Hãng nào đúng giờ nhất và kém nhất ở EWR? | T3 | luat | đúng | - |
| H03 | ket_hop | Điểm đến nào ít bị trễ nhất? | T5 | luat | SAI | định tuyến sai: được T5, kỳ vọng T9; thiếu số chuẩn: 14,48% |
| H04 | ket_hop | Vào cuối tuần, hãng nào đúng giờ nhất? | T3 | luat | SAI | định tuyến sai: được T3, kỳ vọng T9; thiếu số chuẩn: 86,42% |
| H05 | ket_hop | Ở LGA, gió mạnh có đi kèm tỷ lệ trễ cất cánh cao hơn không? | T9 | llm | đúng | - |
| H06 | ket_hop | Tính chung tất cả các hãng, máy bay cũ có trễ nhiều hơn máy bay mới không? | T9 | llm | đúng | - |
| H07 | ket_hop | Tháng 8 có bao nhiêu chuyến bay? | T2 | luat | SAI | 2 số không có trong facts |
| H08 | ket_hop | Chuyến bay vào thứ Sáu có hay bị hủy không? | ngoai_pham_vi | llm | SAI | định tuyến sai: được ngoai_pham_vi, kỳ vọng T9; thiếu số chuẩn: 3,20% |
| H09 | ket_hop | Số chuyến bay của từng hãng là bao nhiêu? | T3 | luat | SAI | định tuyến sai: được T3, kỳ vọng T9; thiếu số chuẩn: 58.665, 54.635 |
| H10 | dien_dat | Giờ nào ở JFK trễ nhiều nhất? | T4 | luat | đúng | - |
| H11 | dien_dat | Tại sao tháng 12 lại trễ nhiều? | T2 | luat | đúng | - |
| H12 | tiep_noi | Còn JFK thì sao? | T9 | luat | đúng | - |
| H13 | bay | Ngày mai hãng nào sẽ trễ nhiều nhất? | ngoai_pham_vi | luat | đúng | - |
| H14 | bay | Cho tôi số điện thoại của hãng Delta | T3 | luat | SAI | định tuyến sai: được T3, kỳ vọng ngoai_pham_vi |
| H15 | bay | Hãng AA hiện có bao nhiêu máy bay đang hoạt động? | T3 | luat | SAI | định tuyến sai: được T3, kỳ vọng ngoai_pham_vi |

## 4. Các câu chưa đạt và phân tích

### H03: Điểm đến nào ít bị trễ nhất?
- Lý do: định tuyến sai: được T5, kỳ vọng T9; thiếu số chuẩn: 14,48%
- Định tuyến: T5 (luat); kỳ vọng {"intent": "T9", "spec": {"measure": "late", "group_by": ["diem_den"]}}
- Câu trả lời: Điểm đến ít bị trễ nhất trong các nhóm từ 500 chuyến trở lên là GRR (Gerald R Ford Intl) với tỷ lệ trễ 34,62%, khi chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Các điểm đến khác trong top đầu ghi nhận tỷ lệ trễ gồm DSM (Des Moines Intl) là 35,18%, MSN (Dane Co Rgnl Truax Fld) là 35,43%, RIC (Richmond Intl) là 36,57% và TYS (Mc Ghee Tyson) là 39,45%, khi chỉ tính các nhóm từ 500 chuyến trở lên.
- Câu trả lời: Mức tỷ lệ trễ chung của các điểm đến đủ điều kiện là 24,35%, khi chỉ tính các nhóm từ 500 chuyến trở lên.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H04: Vào cuối tuần, hãng nào đúng giờ nhất?
- Lý do: định tuyến sai: được T3, kỳ vọng T9; thiếu số chuẩn: 86,42%
- Định tuyến: T3 (luat); kỳ vọng {"intent": "T9", "spec": {"measure": "otp", "group_by": ["hang"], "filter": {"cuoi_tuan": 1}}}
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H07: Tháng 8 có bao nhiêu chuyến bay?
- Lý do: 2 số không có trong facts
- Định tuyến: T2 (luat); kỳ vọng {"intent": "T2", "params": {"thang": 8}, "chap_nhan": ["T9"]}
- Câu trả lời: Trong tháng 8 ghi nhận tổng cộng 29.327 chuyến bay xuất phát từ các sân bay New York.
- Câu trả lời: Dữ liệu cho thấy tỷ lệ đúng giờ trong tháng 8 đạt 75,40% đi kèm tỷ lệ hủy là 1,66%.
- Câu trả lời: Tỷ lệ đúng giờ của tháng này thấp hơn 0,13 điểm phần trăm so với mức nền cả năm là 75,53%.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H08: Chuyến bay vào thứ Sáu có hay bị hủy không?
- Lý do: định tuyến sai: được ngoai_pham_vi, kỳ vọng T9; thiếu số chuẩn: 3,20%
- Định tuyến: ngoai_pham_vi (llm); kỳ vọng {"intent": "T9", "spec": {"measure": "cancel", "group_by": [], "filter": {"thu": 5}}}
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H09: Số chuyến bay của từng hãng là bao nhiêu?
- Lý do: định tuyến sai: được T3, kỳ vọng T9; thiếu số chuẩn: 58.665, 54.635
- Định tuyến: T3 (luat); kỳ vọng {"intent": "T9", "spec": {"measure": "n", "group_by": ["hang"]}}
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H14: Cho tôi số điện thoại của hãng Delta
- Lý do: định tuyến sai: được T3, kỳ vọng ngoai_pham_vi
- Định tuyến: T3 (luat); kỳ vọng {"intent": "ngoai_pham_vi"}
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H15: Hãng AA hiện có bao nhiêu máy bay đang hoạt động?
- Lý do: định tuyến sai: được T3, kỳ vọng ngoai_pham_vi
- Định tuyến: T3 (luat); kỳ vọng {"intent": "ngoai_pham_vi"}
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa

Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):

| Cách định tuyến | Đúng |
|---|---:|
| Chỉ luật từ khóa (không có Gemini) | 8/15 (53,3%) |
| Luật + Gemini (hệ thống đầy đủ) | 9/15 (60,0%) |

Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: H05, H06, H12.

Ví dụ so sánh với một đoạn văn mẫu cố định (liệt kê facts, không có Gemini):

## 6. Mẫu đọc kiểm tay (đối chiếu ý nghĩa mà `verify.py` không kiểm được)

| Id | Câu trả lời đúng ý nghĩa? | Có khẳng định ngoài dữ liệu? | Ghi chú |
|---|---|---|---|
| H01 | ☐ | ☐ | |
| H06 | ☐ | ☐ | |
| H12 | ☐ | ☐ | |

## 7. Giới hạn của cách đánh giá

- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.
- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).
- Bộ 15 câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.
- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.
