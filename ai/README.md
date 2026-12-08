# Phần AI (Generative AI hỗ trợ phân tích)

Ứng dụng hỏi đáp và tóm tắt trên dữ liệu chuyến bay New York 2013. Nguyên tắc: **code tính, AI chỉ kể**. Mọi con số lấy từ semantic
model Power BI bằng truy vấn DAX; Gemini chỉ diễn đạt các "facts" đã tính sẵn; mỗi câu trả lời được kiểm chứng tự động
(số khớp fact, không từ chỉ nguyên nhân, không so sánh thiếu căn cứ, không hiện tượng thời tiết ngoài dữ liệu).

## Luồng xử lý

```
câu hỏi → router (luật từ khóa, Gemini khi luật không chắc) → mẫu DAX T1..T8, T10 → facts → Gemini diễn đạt → verify.py → giao diện
```

| Mẫu | Nội dung | Trang Power BI tương ứng |
|---|---|---|
| T1 | KPI cả năm | Overview (thẻ KPI, donut) |
| T2 | Theo tháng | Overview (xu hướng tháng) |
| T3 | So sánh hãng tại một sân bay | Diagnostic (Q2) |
| T4 | Theo giờ cất cánh | Diagnostic (Q3, H1) |
| T5 | Điểm đến trễ nhiều nhất | Diagnostic (Q5) |
| T6 | Thời tiết (mưa, tầm nhìn, gió) | Diagnostic (H2, H4) |
| T7 | Tuổi máy bay (chỉ so mới với cũ, có khoảng tin cậy) | Diagnostic (H3) |
| T8 | Ngày bất thường (Q8) và thời tiết đi kèm | Overview (Q8), Diagnostic (H4) |
| T10 | Data mining (Q9): nhóm ngày, AUC bộ phân loại | Data Mining |

Hỏi đáp kết hợp nhiều điều kiện (T9 cũ) và so sánh theo thứ trong tuần **không có** vì nằm ngoài những gì dashboard thể hiện; hệ thống từ chối kèm lời giải thích.
Toàn bộ mẫu SQL cũ và đường đọc `dw` đã được xóa (08/12/2026); phần AI chỉ đọc qua Power BI.
Bản đối chiếu phạm vi: `docs/PHAM_VI_AI_POWERBI.md`.

## Cài đặt và chạy

Yêu cầu: Python 3.13 (`.venv`), Azure CLI (`az`), tài khoản được cấp quyền **Read + Build** trên semantic model, khóa Gemini.

```bash
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env        # rồi điền GEMINI_API_KEY; giữ POWERBI_DATASET_ID
az login --allow-no-subscriptions      # lấy token Power BI; chạy lại khi hết hạn (khoảng 1 giờ)
.venv/bin/streamlit run ai/app.py      # mở http://localhost:8501
```

`.env` không bao giờ được commit. Token Power BI chỉ nằm trong bộ nhớ, không ghi ra tệp hay log. Đổi nhà cung cấp hoặc model qua
`LLM_PROVIDER`, `LLM_MODEL`, `LLM_FALLBACK_MODEL`. Khi hết lượt Gemini trong ngày, bật "Chỉ dùng câu trả lời đã lưu" ở thanh bên.

Không có đường dự phòng: nếu Power BI lỗi, ứng dụng báo lỗi rõ ràng (thường là hết hạn token: chạy lại `az login`).

## Kiểm thử và đánh giá

```bash
.venv/bin/python -m pytest ai/tests -q          # test đơn vị; test gọi Power BI thật tự bỏ qua nếu chưa `az login`
.venv/bin/python scripts/doi_chieu_dax_csv.py   # đối chiếu số DAX với CSV gốc bằng pandas (ghi docs/DOI_CHIEU_DAX_CSV.md)
# Bộ đánh giá 10.6 (tốn lượt Gemini; chạy tiếp được nếu dừng giữa chừng, đừng dùng --ghi-de nếu không muốn chạy lại):
.venv/bin/python -m ai.evaluate chay --model gemini-3.5-flash-lite
.venv/bin/python -m ai.evaluate chay --model gemini-3.5-flash-lite --cases ai/eval/cases_giu_lai.json \
    --thu-muc-kq gemini-3.5-flash-lite__powerbi__giu_lai
.venv/bin/python -m ai.evaluate chay --model gemini-3.5-flash-lite --cases ai/eval/cases_mining.json \
    --thu-muc-kq gemini-3.5-flash-lite__powerbi__mining
.venv/bin/python -m ai.evaluate bao-cao --ra ai/eval/BAO_CAO_POWERBI.md    # dựng báo cáo từ kết quả đã lưu
.venv/bin/python -m ai.evaluate tong-hop                                                   # bảng các vòng (ai/eval/TONG_HOP.md)
```

Bộ đánh giá tự bỏ các câu hỏi kết hợp nhiều điều kiện (kỳ vọng T9 trong tệp câu hỏi cũ) vì nằm ngoài dashboard. Kết quả mỗi vòng nằm ở `ai/eval/ket_qua/<tên vòng>/`; các vòng đã đăng ký ở `ai/eval/cac_vong.json`.

## Giới hạn đã biết

- Dữ liệu là bản **Import** (snapshot) do TV3 publish, không tự cập nhật theo kho dữ liệu; mỗi câu trả lời ghi giờ truy vấn.
- Hai bảng data mining trong mô hình được nhúng từ CSV của `mining/output` (không đọc từ schema `mining`).
- Bộ kiểm chứng kiểm số, thực thể, từ chỉ nguyên nhân, so sánh mạnh và hiện tượng thời tiết ngoài dữ liệu; **không kiểm ý nghĩa của cả câu**.
- Kết quả có thể khác giữa các lần gọi Gemini (cùng facts nhưng cách viết khác), nên điểm đánh giá dao động nhẹ.
