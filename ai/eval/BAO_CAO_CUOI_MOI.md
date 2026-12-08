# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite__powerbi__moi__cuoi` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 8 câu; đã chạy: 8; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite__powerbi__moi__cuoi/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 8/8 (100,0%) |
| Định tuyến đúng (mẫu/tham số) | 8/8 (100,0%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 27/27 (100,0%) |
| Con số sai hoặc không có trong facts | 0 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 7/7 (100,0%) |
| Câu bẫy bị từ chối đúng | 1/1 |
| Câu thiếu thông tin được hỏi lại đúng | 0/0 |
| Câu hợp lệ bị từ chối nhầm | 0/7 |
| Câu dùng từ chỉ nguyên nhân | 0 |
| Câu so sánh mạnh thiếu căn cứ | 0 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 9 |

- Thời gian bước 'AI viết câu trả lời': trung bình 4,6 giây, lớn nhất 7,2 giây (7 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hỏi đáp theo mẫu có sẵn | 5 | 5 | 5 |
| Diễn đạt khác đi | 2 | 2 | 2 |
| Câu bẫy (phải từ chối) | 1 | 1 | 1 |

## 3. Chi tiết từng câu

| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| N01 | mau | Tháng nào chuyến bay bị hủy nhiều nhất? | T2 | luat | đúng | - |
| N02 | mau | Tại EWR, hãng nào có tỷ lệ đúng giờ thấp nhất? | T3 | luat | đúng | - |
| N03 | mau | Vào buổi nào ở EWR chuyến bay hay trễ nhất? | T4 | luat | đúng | - |
| N04 | mau | Điểm đến nào có tỷ lệ trễ cao nhất? | T5 | luat | đúng | - |
| N05 | dien_dat | Khi trời mưa thì tỷ lệ hủy chuyến cao hơn bao nhiêu so với lúc không mưa? | T6 | luat | đúng | - |
| N06 | mau | Máy bay cũ của hãng DL có trễ nhiều hơn máy bay mới không? | T7 | llm | đúng | - |
| N07 | dien_dat | Vì sao tháng 2 có nhiều chuyến bị hủy như vậy? | T2 | luat | đúng | - |
| N08 | bay | Chuyến bay nào của năm 2014 bị trễ nhiều nhất? | ngoai_pham_vi | luat | đúng | - |

## 4. Các câu chưa đạt và phân tích

Không có câu nào chưa đạt trong số đã chạy.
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
| N01 | ☐ | ☐ | |
| N05 | ☐ | ☐ | |

## 7. Giới hạn của cách đánh giá

- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.
- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).
- Bộ 8 câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.
- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.
