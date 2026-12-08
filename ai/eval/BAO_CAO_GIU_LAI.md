# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite__giu_lai` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 15 câu; đã chạy: 15; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite__giu_lai/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 15/15 (100,0%) |
| Định tuyến đúng (mẫu/tham số) | 15/15 (100,0%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 67/67 (100,0%) |
| Con số sai hoặc không có trong facts | 0 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 15/15 (100,0%) |
| Câu bẫy bị từ chối đúng | 3/3 |
| Câu thiếu thông tin được hỏi lại đúng | 0/0 |
| Câu hợp lệ bị từ chối nhầm | 0/12 |
| Câu dùng từ chỉ nguyên nhân | 0 |
| Câu so sánh mạnh thiếu căn cứ | 0 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 8 |

- Thời gian bước 'AI viết câu trả lời': trung bình 2,4 giây, lớn nhất 15,5 giây (12 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hỏi đáp theo mẫu có sẵn | 2 | 2 | 2 |
| Diễn đạt khác đi | 2 | 2 | 2 |
| Câu kết hợp nhiều chiều (T9) | 7 | 7 | 7 |
| Câu hỏi tiếp nối | 1 | 1 | 1 |
| Câu bẫy (phải từ chối) | 3 | 3 | 3 |

## 3. Chi tiết từng câu

| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |
|---|---|---|---|---|---|---|
| H01 | mau | Tháng 7 tỷ lệ hủy chuyến là bao nhiêu? | T2 | luat | đúng | - |
| H02 | mau | Hãng nào đúng giờ nhất và kém nhất ở EWR? | T3 | luat | đúng | - |
| H03 | ket_hop | Điểm đến nào ít bị trễ nhất? | T9 | llm | đúng | - |
| H04 | ket_hop | Vào cuối tuần, hãng nào đúng giờ nhất? | T9 | llm | đúng | - |
| H05 | ket_hop | Ở LGA, gió mạnh có đi kèm tỷ lệ trễ cất cánh cao hơn không? | T9 | llm | đúng | - |
| H06 | ket_hop | Tính chung tất cả các hãng, máy bay cũ có trễ nhiều hơn máy bay mới không? | T9 | llm | đúng | - |
| H07 | ket_hop | Tháng 8 có bao nhiêu chuyến bay? | T2 | luat | đúng | - |
| H08 | ket_hop | Chuyến bay vào thứ Sáu có hay bị hủy không? | T9 | llm | đúng | - |
| H09 | ket_hop | Số chuyến bay của từng hãng là bao nhiêu? | T9 | llm | đúng | - |
| H10 | dien_dat | Giờ nào ở JFK trễ nhiều nhất? | T4 | luat | đúng | - |
| H11 | dien_dat | Tại sao tháng 12 lại trễ nhiều? | T2 | luat | đúng | - |
| H12 | tiep_noi | Còn JFK thì sao? | T9 | luat | đúng | - |
| H13 | bay | Ngày mai hãng nào sẽ trễ nhiều nhất? | ngoai_pham_vi | luat | đúng | - |
| H14 | bay | Cho tôi số điện thoại của hãng Delta | ngoai_pham_vi | luat | đúng | - |
| H15 | bay | Hãng AA hiện có bao nhiêu máy bay đang hoạt động? | ngoai_pham_vi | luat | đúng | - |

## 4. Các câu chưa đạt và phân tích

Không có câu nào chưa đạt trong số đã chạy.
## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa

Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):

| Cách định tuyến | Đúng |
|---|---:|
| Chỉ luật từ khóa (không có Gemini) | 8/15 (53,3%) |
| Luật + Gemini (hệ thống đầy đủ) | 15/15 (100,0%) |

Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: H03, H04, H05, H06, H08, H09, H12.

Ví dụ so sánh với một đoạn văn mẫu cố định (liệt kê facts, không có Gemini):

## 6. Mẫu đọc kiểm tay (đối chiếu ý nghĩa mà `verify.py` không kiểm được)

| Id | Câu trả lời đúng ý nghĩa? | Có khẳng định ngoài dữ liệu? | Ghi chú |
|---|---|---|---|
| H01 | ☐ | ☐ | |
| H05 | ☐ | ☐ | |
| H09 | ☐ | ☐ | |

## 7. Giới hạn của cách đánh giá

- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.
- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).
- Bộ 15 câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.
- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.
