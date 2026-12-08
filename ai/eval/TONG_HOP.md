# Các vòng đánh giá

Sinh tự động từ `ai/eval/cac_vong.json` và các file kết quả đã lưu (xem `ai/eval/ket_qua/`).

| Vòng | Số câu | Đạt | Định tuyến đúng | Số AI nêu khớp facts | Số chuẩn xuất hiện | Ghi chú |
|---|---:|---:|---:|---:|---:|---|
| Bộ chính, vòng 1 (trước khi sửa) | 35 | 25 (71,4%) | 33 | 164/171 | 38/41 | Lần chạy đầu tiên; kết quả được đóng băng trước khi sửa lỗi |
| Bộ chính, sau khi sửa | 35 | 35 (100,0%) | 35 | 172/172 | 40/40 | LẠC QUAN: các lỗi được sửa chính là lỗi thấy ở vòng 1 trên bộ câu hỏi này |
| Tập giữ lại, trước khi sửa | 15 | 8 (53,3%) | 9 | 49/51 | 10/15 | Câu hỏi chưa từng thấy, chạy một lần: ước lượng trung thực khả năng tổng quát |
| Tập giữ lại, sau khi sửa | 15 | 15 (100,0%) | 15 | 67/67 | 15/15 | LẠC QUAN: đã sửa theo đúng các lỗi của tập này; cần một tập câu hỏi mới để kiểm tra tiếp |
| Nguồn Power BI, bộ chính (28 câu, bỏ 7 câu T9), sau khi sửa C35 | 28 | 28 (100,0%) | 28 | 101/101 | 31/31 | LẠC QUAN: lần chạy đầu đúng 27/28 (C35 sai vì T9 không có ở nguồn Power BI, theo màn hình terminal; tệp kết quả lần đầu không được lưu), rồi sửa bộ định tuyến và chạy lại 4 câu dùng Gemini định tuyến |
| Nguồn Power BI, tập giữ lại (8 câu, bỏ 7 câu kết hợp), chạy một lần, trước khi sửa V3 | 8 | 6 (75,0%) | 8 | 10/10 | 4/6 | Chưa sửa gì sau lần chạy này: ước lượng trung thực. Hai câu sai (H10 thiếu số chuẩn; H11 từ chỉ nguyên nhân do cụm "lý do" và thiếu số chuẩn) |
| Nguồn Power BI, bộ câu hỏi data mining T10 (7 câu), chạy một lần, trước khi sửa | 7 | 5 (71,4%) | 7 | 15/15 | 6/7 | Lần chạy đầu của mẫu T10: M02 sai (dùng 'cao nhất' khi chưa có fact nhận xét), M06 thiếu số chuẩn 0,64; chưa sửa gì sau lần chạy này |
| Nguồn Power BI, tập giữ lại, sau khi sửa V3 (chỉ chạy lại H10 và H11) | 8 | 6 (75,0%) | 8 | 6/6 | 4/6 | LẠC QUAN và HỖN HỢP: 6 câu còn lại giữ kết quả lần chạy trước (prompt cũ), chỉ H10 và H11 chạy lại với prompt mới. H10 vẫn thiếu số chuẩn 61,19%; H11 nay bị Gemini từ chối thay vì trả lời |
| Nguồn Power BI, bộ data mining T10, sau khi thêm fact nhận xét (chỉ chạy lại M02 và M06) | 7 | 6 (85,7%) | 7 | 9/9 | 6/7 | LẠC QUAN và HỖN HỢP: 5 câu còn lại giữ kết quả lần chạy trước, chỉ M02 và M06 chạy lại. M02 đúng sau khi thêm fact mh_auc_cao_nhat; M06 vẫn thiếu số chuẩn 0,64 |
| CUỐI, nguồn Power BI: bộ chính (28 câu) | 28 | 28 (100,0%) | 28 | 110/110 | 31/31 | Chạy lại đầy đủ với prompt đã chốt (đã thêm quy tắc câu "tại sao" và câu "nhất"). LẠC QUAN: bộ này đã được dùng để sửa lỗi ở các vòng trước |
| CUỐI, nguồn Power BI: tập giữ lại (8 câu) | 8 | 8 (100,0%) | 8 | 26/26 | 6/6 | Chạy lại đầy đủ với prompt đã chốt. LẠC QUAN: H10 và H11 đã bị nhìn thấy và sửa theo ở vòng trước |
| CUỐI, nguồn Power BI: bộ data mining T10 (7 câu) | 7 | 6 (85,7%) | 7 | 18/18 | 6/7 | Chạy lại đầy đủ với prompt đã chốt. LẠC QUAN: M02 và M06 đã bị nhìn thấy; M06 vẫn thiếu số chuẩn 0,64 |
| CUỐI, nguồn Power BI: bộ câu hỏi MỚI (8 câu, viết trước khi chạy) | 8 | 8 (100,0%) | 8 | 27/27 | 7/7 | KHÁCH QUAN: câu hỏi chưa từng chạy, chạy một lần với prompt đã chốt (trước khi chạy chỉ sửa router cho câu N03 theo kiểm tra luật, không theo đầu ra của Gemini) |
| Nguồn Power BI, bộ data mining T10 (7 câu), với mô tả nhóm và prompt khai_pha, lần 1 | 7 | 5 (71,4%) | 7 | 33/33 | 7/7 | Sau khi thêm mô tả nhóm ngày và prompt riêng. M06 đạt. M04 và M05 sai do prompt câu một con số làm Gemini bỏ lưu ý bắt buộc; sẽ chạy lại hai câu này sau khi sửa prompt (kết quả đó là LẠC QUAN) |
| CUỐI (cập nhật), nguồn Power BI: bộ data mining T10 (7 câu), sau khi sửa prompt câu một con số | 7 | 7 (100,0%) | 7 | 35/35 | 7/7 | LẠC QUAN: 5 câu giữ kết quả lần 1 (prompt khai_pha), chỉ M04 và M05 chạy lại sau khi sửa prompt. Lần 1 đúng 5/7 (M04, M05 thiếu lưu ý bắt buộc); M06 đạt từ lần 1 |
