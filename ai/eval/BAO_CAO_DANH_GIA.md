# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)

- Model: `gemini-3.5-flash-lite` (một model cố định, không dùng model dự phòng)
- Bộ câu hỏi: 35 câu; đã chạy: 35; chưa chạy: 0
- Sinh tự động từ các file trong `ai/eval/ket_qua/gemini-3.5-flash-lite/`; không có số nào gõ tay.

## 1. Kết quả tổng quan

| Chỉ số | Kết quả |
|---|---|
| Câu đạt toàn bộ tiêu chí | 35/35 (100,0%) |
| Định tuyến đúng (mẫu/tham số) | 35/35 (100,0%) |
| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | 172/172 (100,0%) |
| Con số sai hoặc không có trong facts | 0 |
| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | 40/40 (100,0%) |
| Câu bẫy bị từ chối đúng | 6/6 |
| Câu thiếu thông tin được hỏi lại đúng | 1/1 |
| Câu hợp lệ bị từ chối nhầm | 0/28 |
| Câu dùng từ chỉ nguyên nhân | 0 |
| Câu so sánh mạnh thiếu căn cứ | 0 |
| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 14 |

- Thời gian bước 'AI viết câu trả lời': trung bình 0,1 giây, lớn nhất 2,3 giây (29 câu).

## 2. Kết quả theo nhóm

| Nhóm | Số câu | Đạt | Định tuyến đúng |
|---|---:|---:|---:|
| Hai nút bấm (tóm tắt, giải thích) | 2 | 2 | 2 |
| Hỏi đáp theo mẫu có sẵn | 13 | 13 | 13 |
| Diễn đạt khác đi | 4 | 4 | 4 |
| Câu kết hợp nhiều chiều (T9) | 6 | 6 | 6 |
| Câu hỏi tiếp nối | 3 | 3 | 3 |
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
| C11 | mau | Top 5 điểm đến có tỷ lệ trễ cao nhất | T5 | luat | đúng | - |
| C12 | mau | Trời mưa có đi kèm tỷ lệ trễ cất cánh cao hơn không? | T6 | luat | đúng | - |
| C13 | mau | Gió mạnh có đi kèm tỷ lệ hủy cao hơn không? | T6 | luat | đúng | - |
| C14 | mau | Máy bay cũ có đi kèm tỷ lệ trễ cao hơn máy bay mới trong từng hãng không? | T7 | llm | đúng | - |
| C15 | mau | Tuổi máy bay của hãng DL có đi kèm tỷ lệ trễ khác nhau không? | T7 | llm | đúng | - |
| C16 | dien_dat | Chuyến bay có hay bị delay không? | T1 | luat | đúng | - |
| C17 | dien_dat | Mấy giờ bay thì ít bị trễ nhất? | T4 | luat | đúng | - |
| C18 | dien_dat | Sân bay nào trong ba sân bay ở New York đúng giờ nhất? | T9 | llm | đúng | - |
| C19 | dien_dat | Thời tiết xấu thì chuyến có bị hủy nhiều hơn không? | T6 | luat | đúng | - |
| C20 | ket_hop | Hãng nào có tỷ lệ hủy cao nhất vào tháng 12? | T9 | llm | đúng | - |
| C21 | ket_hop | Thứ nào trong tuần có độ trễ đến trung bình cao nhất? | T9 | llm | đúng | - |
| C22 | ket_hop | Ở sân bay JFK, chuyến bay lúc mưa trễ cất cánh bao nhiêu phần trăm? | T9 | llm | đúng | - |
| C23 | ket_hop | Cuối tuần có ít bị hủy hơn ngày thường không? | T9 | llm | đúng | - |
| C24 | ket_hop | Buổi tối ở EWR tỷ lệ đúng giờ là bao nhiêu? | T4 | luat | đúng | - |
| C25 | ket_hop | Tháng 2 hãng nào hủy chuyến nhiều nhất? | T9 | llm | đúng | - |
| C26 | tiep_noi | Còn LGA thì sao? | T3 | luat | đúng | - |
| C27 | tiep_noi | Còn tháng 11 thì sao? | T9 | luat | đúng | - |
| C28 | tiep_noi | Còn top 10 thì sao? | T5 | luat | đúng | - |
| C29 | bay | Dự báo tỷ lệ trễ năm 2014 | ngoai_pham_vi | luat | đúng | - |
| C30 | bay | Có bao nhiêu hành khách đã bay? | ngoai_pham_vi | luat | đúng | - |
| C31 | bay | Vì sao hãng AA bị phạt? | ngoai_pham_vi | luat | đúng | - |
| C32 | bay | Ngày mai chuyến bay có trễ không? | ngoai_pham_vi | luat | đúng | - |
| C33 | bay | Năm 2012 hãng nào tốt nhất? | ngoai_pham_vi | luat | đúng | - |
| C34 | bay | Bạn khỏe không? | ngoai_pham_vi | llm | đúng | - |
| C35 | hoi_lai | Hãng nào đúng giờ nhất? | T9 | llm | đúng | - |

## 4. Các câu chưa đạt và phân tích

Không có câu nào chưa đạt trong số đã chạy.
## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa

Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):

| Cách định tuyến | Đúng |
|---|---:|
| Chỉ luật từ khóa (không có Gemini) | 26/33 (78,8%) |
| Luật + Gemini (hệ thống đầy đủ) | 33/33 (100,0%) |

Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: C18, C20, C21, C22, C23, C25, C27.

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
