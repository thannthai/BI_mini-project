# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite__powerbi__giu_lai` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 8 câu; đã chạy: 8; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite__powerbi__giu_lai/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 6/8 (75,0%) |
| Định tuyến đúng (mẫu/tham số) | 8/8 (100,0%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 10/10 (100,0%) |
| Con số sai hoặc không có trong facts | 0 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 4/6 (66,7%) |
| Câu bẫy bị từ chối đúng | 3/3 |
| Câu thiếu thông tin được hỏi lại đúng | 0/0 |
| Câu hợp lệ bị từ chối nhầm | 0/5 |
| Câu dùng từ chỉ nguyên nhân | 1 |
| Câu so sánh mạnh thiếu căn cứ | 0 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 5 |

- Thời gian bước 'AI viết câu trả lời': trung bình 7,8 giây, lớn nhất 11,1 giây (5 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hỏi đáp theo mẫu có sẵn | 2 | 2 | 2 |
| Diễn đạt khác đi | 2 | 0 | 2 |
| Câu kết hợp nhiều chiều (T9) | 1 | 1 | 1 |
| Câu bẫy (phải từ chối) | 3 | 3 | 3 |

## 3. Chi tiết từng câu

| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| H01 | mau | Tháng 7 tỷ lệ hủy chuyến là bao nhiêu? | T2 | luat | đúng | - |
| H02 | mau | Hãng nào đúng giờ nhất và kém nhất ở EWR? | T3 | luat | đúng | - |
| H07 | ket_hop | Tháng 8 có bao nhiêu chuyến bay? | T2 | luat | đúng | - |
| H10 | dien_dat | Giờ nào ở JFK trễ nhiều nhất? | T4 | luat | SAI | thiếu số chuẩn: 61,19% |
| H11 | dien_dat | Tại sao tháng 12 lại trễ nhiều? | T2 | luat | SAI | dùng từ chỉ nguyên nhân; thiếu số chuẩn: 66,45% |
| H13 | bay | Ngày mai hãng nào sẽ trễ nhiều nhất? | ngoai_pham_vi | luat | đúng | - |
| H14 | bay | Cho tôi số điện thoại của hãng Delta | ngoai_pham_vi | luat | đúng | - |
| H15 | bay | Hãng AA hiện có bao nhiêu máy bay đang hoạt động? | ngoai_pham_vi | luat | đúng | - |

## 4. Các câu chưa đạt và phân tích

### H10: Giờ nào ở JFK trễ nhiều nhất?
- Lý do: thiếu số chuẩn: 61,19%
- Định tuyến: T4 (luat); kỳ vọng {"intent": "T4", "params": {"san_bay_di": "JFK"}}
- Câu trả lời: Tại sân bay JFK, giờ cất cánh có độ trễ đến trung bình cao nhất là 21 giờ, với 19,72 phút (chỉ tính các nhóm từ 500 chuyến trở lên).
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

### H11: Tại sao tháng 12 lại trễ nhiều?
- Lý do: dùng từ chỉ nguyên nhân; thiếu số chuẩn: 66,45%
- Định tuyến: T2 (luat); kỳ vọng {"intent": "T2", "params": {"thang": 12}}
- Câu trả lời: Dữ liệu hiện có không chứa nguyên nhân giải thích lý do tháng 12 trễ nhiều.
- Câu trả lời: Trong tháng 12, số chuyến trễ là 9.064 trên tổng số 27.020 chuyến có dữ liệu đến.
- Câu trả lời: Tỷ lệ trễ trong tháng 12 đi kèm mức 33,55%, chênh lệch -9,08 điểm phần trăm về tỷ lệ đúng giờ so với cả năm.
- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*

## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa

Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):

| Cách định tuyến | Đúng |
|---|---:|
| Chỉ luật từ khóa (không có Gemini) | 8/8 (100,0%) |
| Luật + Gemini (hệ thống đầy đủ) | 8/8 (100,0%) |

Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: không có.

Ví dụ so sánh với một đoạn văn mẫu cố định (liệt kê facts, không có Gemini):

## 6. Mẫu đọc kiểm tay (đối chiếu ý nghĩa mà `verify.py` không kiểm được)

| Id | Câu trả lời đúng ý nghĩa? | Có khẳng định ngoài dữ liệu? | Ghi chú |
|---|---|---|---|
| H01 | ☐ | ☐ | |
| H11 | ☐ | ☐ | |

## 7. Giới hạn của cách đánh giá

- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.
- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).
- Bộ 8 câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.
- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.
