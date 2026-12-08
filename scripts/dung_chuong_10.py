"""Dựng docs/report/chuong_10.md (Generative AI hỗ trợ phân tích) từ kết quả đánh giá thật.

Chạy tại gốc repo:  PYTHONPATH=. .venv/bin/python scripts/dung_chuong_10.py
Không gọi Gemini, không gọi Power BI. Nguồn:
  - ai/eval/TONG_HOP.md và ai/eval/ket_qua/<vòng>/<id>.json   (câu trả lời, kiểm chứng và kết quả từng vòng đánh giá)
  - docs/DOI_CHIEU_DAX_CSV.md                                  (đối chiếu DAX với CSV)
  - ai/dax_templates.py, ai/prompts/*.txt                      (mẫu DAX và prompt)
"""
import json
import re
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
KQ = GOC / "ai/eval/ket_qua"
V_CHINH = "gemini-3.5-flash-lite__powerbi__cuoi"
V_MINING = "gemini-3.5-flash-lite__powerbi__mining__cuoi2"
V_MOI = "gemini-3.5-flash-lite__powerbi__moi__cuoi"
V_GIU = "gemini-3.5-flash-lite__powerbi__giu_lai__cuoi"


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def bang(tieu_de, hang, can_phai=None):
    can_phai = can_phai or []
    dong = ["| " + " | ".join(tieu_de) + " |", "|" + "|".join("---:" if i in can_phai else "---" for i in range(len(tieu_de))) + "|"]
    return "\n".join(dong + ["| " + " | ".join(str(c).replace("\n", " ") for c in h) + " |" for h in hang])


def doc(vong, ma):
    return json.loads((KQ / vong / f"{ma}.json").read_text(encoding="utf-8"))


def cau_tra_loi(r):
    return " ".join(c["text"] for c in r["cau"])


def kiem_tra_tom_tat(r):
    t = r["kiem_tra"]["thong_ke"]
    return f"{t['khop'] + t['khop_lam_tron']} số khớp fact" + (f" ({t['khop_lam_tron']} khớp sau làm tròn)" if t["khop_lam_tron"] else "") + f", {t['ngu_canh']} số ngữ cảnh, {t['sai'] + t['khong_co_trong_facts'] + t['dan_sai_nguon']} số sai"


# ---------------------------------------------------------------- đọc TONG_HOP.md
VONG = []
for dong in (GOC / "ai/eval/TONG_HOP.md").read_text(encoding="utf-8").splitlines():
    if dong.startswith("|") and not dong.startswith("|---") and not dong.startswith("| Vòng"):
        VONG.append([c.strip() for c in dong.strip().strip("|").split("|")])
assert len(VONG) == 15, len(VONG)
V = lambda i: VONG[i]
assert V(12)[0].startswith("CUỐI, nguồn Power BI: bộ câu hỏi MỚI") and V(9)[0].startswith("CUỐI, nguồn Power BI: bộ chính")

# ---------------------------------------------------------------- đối chiếu DAX và CSV
DOI_CHIEU = []
for dong in (GOC / "docs/DOI_CHIEU_DAX_CSV.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\| (T\d+) \| (\d+) \| (\d+) \| (\d+) \| (.+) \|", dong)
    if m:
        DOI_CHIEU.append(m.groups())
TONG_SO, TONG_LECH = sum(int(x[1]) for x in DOI_CHIEU), sum(int(x[2]) for x in DOI_CHIEU)
assert (TONG_SO, TONG_LECH) == (386, 0), (TONG_SO, TONG_LECH)

# ---------------------------------------------------------------- thống kê định tuyến trên các vòng cuối
dem_nguon = {"nut": 0, "luat": 0, "llm": 0}
tong_cau = 0
for v in (V_CHINH, V_GIU, V_MINING, V_MOI):
    for f in (KQ / v).glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        dem_nguon[r["quyet_dinh"]["nguon"]] += 1
        tong_cau += 1

# ---------------------------------------------------------------- ví dụ DAX do mẫu T3 sinh ra (dựng bằng chính mã mẫu)
from ai.dax_templates import DEM, _treatas  # noqa: E402

dax_t3 = ("EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier], dim_airline[airline_name], "
          + _treatas(["JFK"], "dim_origin_airport[origin_faa]") + ", " + ", ".join(f'"{a}", [{m}]' for a, m in DEM) + ")")

C01, C02, C05, C11, C13, C15, C26 = (doc(V_CHINH, c) for c in ("C01", "C02", "C05", "C11", "C13", "C15", "C26"))
C29, C35 = doc(V_CHINH, "C29"), doc(V_CHINH, "C35")
M01, M02, M06 = (doc(V_MINING, c) for c in ("M01", "M02", "M06"))
N07 = doc(V_MOI, "N07")
THAT_BAI = {  # lỗi thật ở các lần chạy đầu (trước khi sửa), đọc từ kết quả đã lưu
    "vong1": "gemini-3.5-flash-lite__vong1", "giu_lai": "gemini-3.5-flash-lite__giu_lai__truoc_sua",
    "pbi_giu": "gemini-3.5-flash-lite__powerbi__giu_lai__truoc_sua", "pbi_mining": "gemini-3.5-flash-lite__powerbi__mining__truoc_sua",
    "mining_l1": "gemini-3.5-flash-lite__powerbi__mining__cuoi2__lan1",
}


def sai_cua(thu_muc):
    ds = []
    for f in sorted((KQ / thu_muc).glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        if not r.get("dung"):
            ds.append((r["id"], r["cau_hoi"], r["ly_do_that_bai"]))
    return ds


SAI = {k: sai_cua(v) for k, v in THAT_BAI.items()}
demloi = lambda ds, tu: sum(1 for _, _, ly in ds for x in ly if tu in x)

md = []
w = md.append
w("# Chương 10. Generative AI hỗ trợ phân tích\n")
w("Chương này mô tả thành phần AI của hệ thống: một ứng dụng web nhỏ (Streamlit) tóm tắt số liệu, giải thích ngày bất thường và kết quả data mining, và trả lời câu hỏi bằng tiếng Việt. "
  "Nguyên tắc xuyên suốt là **code tính, AI chỉ kể**: mọi con số do truy vấn DAX trên semantic model Power BI trả về, mô hình ngôn ngữ (Gemini) chỉ diễn đạt lại các con số đó, và mỗi câu trả lời được một bộ kiểm chứng tự động rà soát trước khi hiển thị. "
  "Mã nguồn nằm ở thư mục `ai/`; hướng dẫn chạy ở `ai/README.md` và ở tệp hướng dẫn chạy hệ thống. Các ví dụ trong chương là câu trả lời thật Gemini trả về trong các lần chạy đánh giá, đọc từ các tệp kết quả đã lưu (`ai/eval/ket_qua/`), không viết lại bằng tay.\n")

# ---------------------------------------------------------------- 10.1
w("## 10.1 Kiến trúc tích hợp\n")
w("**Mô hình ngôn ngữ.** Hệ thống dùng Google Gemini qua thư viện `google-genai`. Nhà cung cấp và model đặt bằng biến môi trường (`LLM_PROVIDER`, `LLM_MODEL`, `LLM_FALLBACK_MODEL`, `LLM_TIMEOUT_GIAY`) trong tệp `.env`, nên đổi model không cần sửa mã; khóa `GEMINI_API_KEY` chỉ nằm trong `.env` và không được đưa vào git. "
  "Bộ đánh giá ở mục 10.6 chạy trên một model cố định, `gemini-3.5-flash-lite`, để kết quả so sánh được. Gói miễn phí có hạn mức lượt gọi mỗi ngày rất thấp, nên mã lưu kết quả đã gọi (cùng đầu vào thì dùng lại), đếm số lượt gọi mỗi ngày, chuyển sang model dự phòng khi gần hết và có chế độ chỉ phát lại câu trả lời đã lưu cho buổi demo.\n")
w("**Nguồn số liệu: semantic model Power BI.** AI gọi API `executeQueries` của Power BI Service để chạy truy vấn DAX trên bản Import đã publish (Chương 9). Lý do chọn: số trong câu trả lời của AI và số trên dashboard cùng dùng một định nghĩa KPI, viết một lần bằng DAX (mục 9.2). "
  "Token lấy từ Azure CLI (`az login --allow-no-subscriptions`) bằng tài khoản được cấp quyền Read và Build trên semantic model; không cần đăng ký ứng dụng Azure AD riêng. Token chỉ nằm trong bộ nhớ, không ghi ra tệp hay nhật ký, và hết hạn sau khoảng 1 giờ (khi đó chạy lại `az login`). "
  "Luồng này đã được kiểm chứng ngày 07/12/2026 (HTTP 200; 336.776 chuyến, 75,53% đúng giờ, 2,45% hủy). API giới hạn mỗi lần gọi một truy vấn, một bảng kết quả, tối đa 100.000 dòng và 120 lần gọi mỗi phút (`ai/powerbi.py`); các truy vấn của hệ thống nhỏ hơn nhiều mức đó. **Không có đường dự phòng**: nếu Power BI lỗi, ứng dụng báo lỗi rõ ràng (thường là token hết hạn) thay vì chuyển sang nguồn khác.\n")
w("**Luồng xử lý** (Hình 10.1):\n")
w("![Hình 10.1. Luồng xử lý của thành phần AI](hinh/hinh_10_1_luong_ai.png)\n")
w(bang(["Bước", "Thành phần", "Tệp", "Việc làm", "Ai tính số"],
       [(1, "Giao diện", "`ai/app.py`", "Nhận câu hỏi tự do hoặc bấm một trong hai nút (tóm tắt, giải thích)", "—"),
        (2, "Bộ định tuyến", "`ai/router.py`", f"Luật từ khóa trước, miễn phí; chỉ gọi Gemini khi luật không chắc. Chọn một mẫu và tham số trong danh sách cho phép; câu ngoài phạm vi bị từ chối. Trên {tong_cau} câu của các vòng đánh giá cuối: {dem_nguon['luat']} do luật, {dem_nguon['llm']} do Gemini, {dem_nguon['nut']} từ nút bấm", "—"),
        (3, "Mẫu DAX", "`ai/dax_templates.py`", "Chín mẫu viết sẵn (T1 đến T8 và T10; Gemini **không** viết truy vấn). Tham số được kiểm tra theo danh sách cho phép trước khi ghép vào DAX", "Code"),
        (4, "Power BI", "`ai/powerbi.py`", "Chạy DAX bằng `executeQueries`, chỉ đọc", "Power BI"),
        (5, "Facts", "`ai/facts.py`, `ai/insights.py`", "Đổi kết quả thành các \"fact\": số kèm mẫu số, định nghĩa, lưu ý bắt buộc; thêm nhận xét so sánh (cao nhất, chênh lệch, gấp bao nhiêu lần) do code tính", "Code"),
        (6, "Gemini", "`ai/llm.py`, `ai/prompts/`", "Diễn đạt lại các fact thành câu tiếng Việt, mỗi câu kèm id fact đã dùng", "Không tính"),
        (7, "Bộ kiểm chứng", "`ai/verify.py`", "Kiểm số, thực thể, từ chỉ nguyên nhân, so sánh mạnh, lưu ý bắt buộc (mục 10.2)", "Code")], [0]))
w("\n**Các mẫu DAX và trang Power BI tương ứng:**\n")
w(bang(["Mẫu", "Nội dung", "Trang Power BI"],
       [("T1", "KPI cả năm", "Overview (thẻ KPI, biểu đồ vành khuyên)"), ("T2", "KPI theo tháng", "Overview (xu hướng theo tháng)"),
        ("T3", "So sánh hãng tại một sân bay đi", "Diagnostic (Q2)"), ("T4", "Theo giờ cất cánh theo lịch, có thể theo sân bay đi", "Diagnostic (Q3, H1)"),
        ("T5", "Điểm đến trễ nhiều nhất", "Diagnostic (Q5)"), ("T6", "Thời tiết (mưa, tầm nhìn, gió) đi kèm trễ và hủy", "Diagnostic (H2, H4)"),
        ("T7", "Tuổi máy bay, chỉ so mới với cũ trong từng hãng, kèm khoảng tin cậy", "Diagnostic (H3)"), ("T8", "Ngày bất thường (Q8) và thời tiết đi kèm", "Overview (Q8), Diagnostic (H4)"),
        ("T10", "Data mining (Q9): nhóm ngày và AUC của bộ phân loại", "Data Mining")]))
w("\nMỗi mẫu chỉ dùng các measure và cột đã có trên dashboard, nên AI không trả lời được điều dashboard không thể hiện. Câu hỏi kết hợp nhiều điều kiện cùng lúc (mẫu T9 của thiết kế cũ) và câu so sánh theo thứ trong tuần bị từ chối kèm lời giải thích, vì nằm ngoài dashboard. "
  "Ví dụ truy vấn mà mẫu T3 sinh ra cho câu \"Hãng nào đúng giờ nhất và kém nhất ở JFK?\" (ghép bằng chính mã của mẫu):\n")
w("```dax\n" + dax_t3 + "\n```\n")
w("Các ngưỡng (15 phút, 500 chuyến, ngày bất thường 10% và 50%, ngưỡng thời tiết và nhóm tuổi máy bay) được đặt cố định trong mã (`nguong_powerbi()` ở `ai/dax_templates.py`) cho **khớp** với DAX của mô hình; nhóm thời tiết và nhóm tuổi được kiểm lại bằng truy vấn giá trị cực trị của các cột cờ. Nếu ngưỡng trên dashboard đổi thì hàm này phải được sửa theo. Mỗi câu trả lời hiển thị nguồn (mã semantic model) và thời điểm truy vấn.\n")
w("**Giao diện.** Ứng dụng Streamlit (`streamlit run ai/app.py`) có hai nút (tóm tắt KPI cả năm; giải thích ngày bất thường) và ô hỏi đáp có nhớ câu trước (ví dụ \"Còn LGA thì sao?\"). Dưới mỗi câu trả lời có các phần mở rộng: kiểm chứng từng con số, các fact đã dùng, câu DAX đã chạy, và các bước đã chạy kèm thời gian. Thanh bên có công tắc \"Chỉ dùng câu trả lời đã lưu\" (không gọi Gemini).\n")
w("**[CẦN BỔ SUNG: ảnh chụp giao diện Streamlit (nút tóm tắt, một câu hỏi đáp, phần kiểm chứng từng con số)]**\n")

# ---------------------------------------------------------------- 10.2
w("## 10.2 Cơ chế đảm bảo dựa trên dữ liệu\n")
w("Rủi ro chính của AI sinh văn bản là nêu con số hoặc nguyên nhân không có căn cứ. Hệ thống chặn rủi ro này bằng ba lớp.\n")
w("**Lớp 1: chỉ đưa số đã tính vào prompt.** Gemini nhận một danh sách fact thay vì dữ liệu thô hay câu hỏi tự do về dữ liệu. Mỗi fact gồm: định danh, nhãn, giá trị, đơn vị, số chữ số thập phân, loại (số liệu, ngữ cảnh như tháng hoặc ngưỡng, hoặc nhận xét so sánh do code tính), mẫu số và định nghĩa KPI (mục 1.5), lưu ý bắt buộc nhắc lại (ví dụ \"chỉ tính các nhóm từ 500 chuyến trở lên\") và danh sách thực thể (mã hãng, sân bay, ngày) mà fact nói tới. "
  "Chuỗi hiển thị của số (ví dụ \"75,53%\") do code định dạng sẵn; Gemini phải chép nguyên văn.\n")
w("**Lớp 2: quy tắc trong prompt** (`ai/prompts/system_vi.txt`, 10 quy tắc), tóm tắt:\n")
w(bang(["Quy tắc", "Nội dung"],
       [("Chỉ dùng số và tên có trong fact", "Không dùng kiến thức bên ngoài"),
        ("Chép số nguyên văn", "Không làm tròn lại, không đổi đơn vị, không tự tính số mới, không suy ra số bù (nếu 95% thấp hơn 91 phút thì không viết \"5% cao hơn\")"),
        ("Mỗi câu dẫn id fact", "Câu có số bắt buộc có id fact"),
        ("Từ so sánh mạnh chỉ khi có fact nhận xét", "\"nhất\", \"gấp\", \"vượt trội\", \"nổi bật\" chỉ dùng khi câu dẫn fact nhận xét do code tính"),
        ("Không nêu nguyên nhân", "Dùng \"đi kèm\", \"cao hơn khi\"; không dùng \"do\", \"vì\", \"gây ra\", \"dẫn đến\", \"khiến\", \"nguyên nhân\""),
        ("Không dự đoán, không nêu hiện tượng ngoài dữ liệu", "Không nói về tuyết, bão... (dữ liệu thời tiết không có chỉ số tuyết). Với data mining chỉ nói \"đi kèm\", \"liên quan\", không nói mô hình \"dự báo\""),
        ("Nhắc lại lưu ý bắt buộc", "Một lần trong cả câu trả lời, bằng chính các từ trong fact"),
        ("Từ chối khi không đủ fact", "Trả về loại \"refusal\" kèm lý do; riêng câu \"tại sao\" về một hiện tượng có số liệu thì nêu số liệu liên quan và nói rõ chỉ có sự đi kèm"),
        ("Tiếng Việt, định dạng số Việt", "Dấu chấm ngăn nghìn, dấu phẩy thập phân"),
        ("Cấu trúc câu trả lời", "Câu đầu là nhận định chính, các câu sau là bằng chứng hoặc lưu ý")]))
w("\nMỗi loại câu trả lời có thêm prompt riêng (`tom_tat.txt`, `giai_thich.txt`, `hoi_dap.txt`, và `khai_pha.txt` cho kết quả data mining) quy định cấu trúc và độ dài; ví dụ câu hỏi về một con số chỉ được trả lời trong một đến hai câu.\n")
w("**Lớp 3: bộ kiểm chứng tự động** (`ai/verify.py`, không gọi mạng) chạy sau khi Gemini trả lời:\n")
w(bang(["Mã", "Kiểm tra", "Bắt lỗi gì"],
       [("V1", "Mỗi con số trong câu phải khớp một fact (ở độ chính xác của fact, hoặc sau khi làm tròn ít chữ số hơn); phân loại: khớp, khớp làm tròn, ngữ cảnh, dẫn sai nguồn, sai, không có trong fact", "Số bịa, nhầm số, dẫn nhầm fact"),
        ("V2", "Mã hãng, mã sân bay và ngày trong câu phải có trong fact", "Nhắc thực thể không có trong dữ liệu"),
        ("V3", "Không có từ chỉ nguyên nhân (\"do\", \"vì\", \"gây ra\"...)", "Suy diễn nhân quả"),
        ("V4", "Câu trả lời nhắc lại lưu ý bắt buộc của các fact đã dùng", "Bỏ điều kiện quan trọng (ví dụ nhóm từ 500 chuyến)"),
        ("V5", "Câu có số phải dẫn ít nhất một fact", "Số không có nguồn"),
        ("V6", "Từ chối đúng cấu trúc, kèm lý do", "Từ chối thiếu lý do"),
        ("V7", "Từ so sánh mạnh (\"nhất\", \"gấp\", \"vượt trội\") chỉ khi câu dẫn fact nhận xét", "So sánh thiếu căn cứ")]))
w("\n**Giới hạn của bộ kiểm chứng.** Bộ này kiểm số, thực thể và từ khóa; **không hiểu ý nghĩa của cả câu**. Một câu có thể dùng đúng số nhưng diễn đạt một ý khác với ý của số liệu; vì vậy kết quả đánh giá ở 10.6 chỉ là bằng chứng về số liệu, không phải bằng chứng mọi câu chữ đều đúng, và ứng dụng ghi rõ giới hạn này dưới mỗi câu trả lời.\n")
w(f"**Kiểm thử mã.** Phần AI có bộ kiểm thử đơn vị 333 test (chạy bằng `pytest ai/tests`), không cần mạng ngoại trừ vài test gọi Power BI thật tự bỏ qua khi chưa đăng nhập. Lần chạy gần nhất (09/12/2026): 333 test đạt.\n")

# ---------------------------------------------------------------- 10.3
w("## 10.3 Tóm tắt tự động (AI Summary)\n")
w("Nút \"Tóm tắt KPI cả năm\" chạy mẫu T1, rồi nhờ Gemini viết 3 đến 5 câu về tỷ lệ đúng giờ, trễ, hủy, mẫu số của tỷ lệ đúng giờ và độ trễ đến (trung bình, trung vị, P95). **Đầu vào** (các fact chính, do Power BI trả về):\n")
w(bang(["Fact", "Giá trị hiển thị"], [(f["ten"], f["hien_thi"]) for f in C01["facts_tom_tat"]], [1]))
w("\n*Còn các fact khác (trễ cất cánh cả năm, độ trễ đến trung bình, trung vị, P95, mẫu số) không liệt kê ở đây; danh sách đầy đủ nằm ở tệp kết quả `C01.json`.*\n")
w("**Đầu ra** (nguyên văn Gemini, lần chạy 08/12/2026):\n")
w("> " + cau_tra_loi(C01) + "\n")
w(f"**Kiểm chứng:** {kiem_tra_tom_tat(C01)}; kết quả: {'đạt' if C01['kiem_tra']['dat'] else 'không đạt'}. Các số 75,53%, 24,47%, 2,45% và 327.346 trùng với bảng KPI ở mục 1.5 và với thẻ KPI trên dashboard (mục 9.3).\n")

# ---------------------------------------------------------------- 10.4
w("## 10.4 Giải thích xu hướng và biến động\n")
w("**Giải thích ngày bất thường.** Nút \"Giải thích các ngày bất thường\" chạy mẫu T8: lấy danh sách ngày bất thường (Q8), số liệu thời tiết của từng ngày, và hệ số tương quan theo ngày giữa tỷ lệ chuyến gặp mưa, tầm nhìn thấp, gió mạnh với tỷ lệ hủy. Code tính sẵn \"yếu tố thời tiết nổi bật nhất\" của từng ngày (so với mức cả năm) để Gemini được phép dùng từ \"nổi bật\" và \"gấp\". Đầu ra thật:\n")
w("> " + cau_tra_loi(C02).replace("\n", " ") + "\n")
w(f"**Kiểm chứng:** {kiem_tra_tom_tat(C02)}; {'đạt' if C02['kiem_tra']['dat'] else 'không đạt'}. Số ngày (36) và các ngày đầu bảng (9/2 và 8/2) khớp với mục 8.5 và mục 9.3. "
  "Câu trả lời nói rõ đây chỉ là mức đi kèm, không chứng minh nguyên nhân, và không khẳng định ngày đó có hay không có tuyết.\n")
w("**Giải thích kết quả data mining (Q9).** Mẫu T10 đọc hai bảng `Cluster Profile` và `Classifier Metrics` trong mô hình, kèm mức cả năm, và mô tả từng nhóm ngày so với mức cả năm. Mức quan trọng của từng yếu tố (permutation importance, mục 8.8) không có trong mô hình Power BI nên AI **không diễn giải** phần này. Hai ví dụ thật:\n")
w(f"*Câu hỏi: \"{M01['cau_hoi']}\"* ({kiem_tra_tom_tat(M01)})\n")
w("> " + cau_tra_loi(M01) + "\n")
w(f"*Câu hỏi: \"{M06['cau_hoi']}\"* ({kiem_tra_tom_tat(M06)})\n")
w("> " + cau_tra_loi(M06) + "\n")
w("Cả hai câu trả lời khớp với số ở mục 8.7 và 8.8 (6 nhóm; AUC 0,64 và 0,69) và nhắc lại lưu ý bắt buộc: kết quả data mining chỉ mô tả mức đi kèm, không dùng để dự báo, không chứng minh nguyên nhân.\n")

# ---------------------------------------------------------------- 10.5
w("## 10.5 Hỏi đáp ngôn ngữ tự nhiên\n")
w("Người dùng hỏi tự do bằng tiếng Việt; bộ định tuyến chọn mẫu, mẫu chạy DAX, Gemini diễn đạt. Bảng dưới là các câu hỏi thật trong bộ đánh giá, kèm mẫu được chọn, cách định tuyến và câu trả lời nguyên văn:\n")
mau = [(C05, "T3"), (C13, "T6"), (C15, "T7"), (C11, "T5"), (N07, "T2"), (M02, "T10")]
w(bang(["Câu hỏi", "Mẫu; định tuyến", "Câu trả lời của AI", "Kiểm chứng"],
       [(r["cau_hoi"], f"{r['quyet_dinh']['intent']}; {'luật từ khóa' if r['quyet_dinh']['nguon'] == 'luat' else 'Gemini'}", cau_tra_loi(r), kiem_tra_tom_tat(r)) for r, _ in mau]))
assert all(r["quyet_dinh"]["intent"] == t for r, t in mau)
w("\nCác điểm đáng chú ý trong các câu trả lời trên:\n")
w(f"- **Câu hỏi \"Vì sao…\" (\"{N07['cau_hoi']}\")** không bị từ chối nhưng cũng không bị trả lời bằng nguyên nhân: AI nêu số liệu có trong dữ liệu (1.261 chuyến hủy, 5,05%) và nói rõ chỉ thấy sự đi kèm. Mẫu T2 chỉ có số theo tháng nên AI không nhắc đến hai ngày 8 và 9/2, vốn chiếm phần lớn số chuyến hủy của tháng 2 (mục 8.2); đó là giới hạn của phạm vi mẫu, không phải lỗi số liệu.\n"
  f"- **Câu tiếp nối** (\"{C26['cau_hoi']}\"): hệ thống nhớ câu trước (so sánh hãng tại một sân bay) và áp dụng cho LGA: {cau_tra_loi(C26)}\n"
  f"- **Thiếu thông tin** (\"{C35['cau_hoi']}\"): thay vì đoán sân bay, hệ thống hỏi lại: \"{C35['ly_do_tu_choi']}\"\n"
  "- **Ngoài phạm vi.** Câu hỏi về tương lai, năm khác 2013, hành khách, giá vé hoặc phạt bị từ chối ngay bằng luật, không tốn lượt Gemini, kèm danh sách việc hệ thống làm được. Ví dụ: \"" + C29["cau_hoi"] + "\" → " + C29["ly_do_tu_choi"].split(". Hệ thống")[0] + ".\n")
w("**[CẦN BỔ SUNG: ảnh chụp giao diện hỏi đáp (một câu trả lời kèm phần kiểm chứng và DAX đã chạy)]**\n")

# ---------------------------------------------------------------- 10.6
w("## 10.6 Đánh giá độ tin cậy\n")
w("Có hai câu hỏi cần kiểm: số liệu do mẫu DAX lấy về có đúng không, và Gemini có diễn đạt đúng các số đó không.\n")
w("**(1) Số do mẫu DAX lấy về so với số tính độc lập.** Script `scripts/doi_chieu_dax_csv.py` chạy các mẫu T1 đến T8 trên Power BI thật, rồi tính lại từng giá trị bằng pandas trực tiếp từ các tệp CSV gốc (không qua SQL Server hay dbt), với dung sai 1e-09 cho tỷ lệ và số đếm phải bằng nhau tuyệt đối:\n")
w(bang(["Mẫu", "Số giá trị đã so", "Lệch", "Kết luận"], [(t, c, l, k) for t, c, l, _, k in DOI_CHIEU] + [("**Tổng**", f"**{TONG_SO}**", f"**{TONG_LECH}**", "**khớp**")], [1, 2]))
w("\n*Nguồn: `docs/DOI_CHIEU_DAX_CSV.md`, sinh tự động ngày 08/12/2026. Các mẫu gọi trực tiếp các measure đếm, độ trễ, `… Total Flights` của thời tiết và `Age CI`; các tỷ lệ, quy tắc nhóm từ 500 chuyến và ngày bất thường được tính ở phía Python và cũng được kiểm. Phép so không bao gồm mẫu T10 (đọc hai bảng nhúng từ CSV), không chạy các measure `Eligible …` và `Abnormal Day`, và không phải ảnh chụp giá trị hiển thị trên dashboard.*\n")
w("**(2) Câu trả lời của Gemini.** Bộ câu hỏi chuẩn (`ai/eval/cases*.json`) gồm các nhóm: hai nút bấm, hỏi đáp theo mẫu, diễn đạt khác đi, câu tiếp nối, câu bẫy (phải từ chối), câu thiếu thông tin (phải hỏi lại). Mỗi câu được chạy qua đúng luồng thật (định tuyến → DAX → facts → Gemini → kiểm chứng). Một câu đạt khi: định tuyến đúng, không có số sai hay số không có trong fact, không có từ chỉ nguyên nhân hay so sánh thiếu căn cứ, đủ lưu ý bắt buộc, và có đủ \"số chuẩn\" (các giá trị mà người viết câu hỏi ghi sẵn trong tệp, ví dụ 66,71% cho câu hỏi về hãng kém nhất ở EWR). "
  "Hai bộ chính và tập giữ lại đã được dùng để tìm và sửa lỗi, nên số của chúng **lạc quan**; chỉ bộ câu hỏi mới, viết trước khi chạy và chạy một lần, là số **khách quan**.\n")
w("Kết quả (nguồn Power BI, model `gemini-3.5-flash-lite`; cột \"số AI nêu khớp\" là số con số trong câu trả lời khớp fact trên tổng số con số được kiểm; \"số chuẩn\" là số chuẩn xuất hiện trong câu trả lời):\n")
w(bang(["Bộ câu hỏi", "Số câu", "Đạt", "Định tuyến đúng", "Số AI nêu khớp", "Số chuẩn", "Mức tin cậy của con số"],
       [("Bộ chính (28 câu), lần đầu", "28", "27 (96,4%)", "—", "—", "—", "Lần đầu theo màn hình terminal; tệp kết quả không lưu; sai C35 do mẫu T9 cũ"),
        ("Tập giữ lại (8 câu), lần đầu, chưa sửa", V(5)[1], V(5)[2], V(5)[3], V(5)[4], V(5)[5], "Trung thực"),
        ("Data mining T10 (7 câu), lần đầu, chưa sửa", V(6)[1], V(6)[2], V(6)[3], V(6)[4], V(6)[5], "Trung thực"),
        ("Bộ chính (28 câu), cuối", V(9)[1], V(9)[2], V(9)[3], V(9)[4], V(9)[5], "Lạc quan"),
        ("Tập giữ lại (8 câu), cuối", V(10)[1], V(10)[2], V(10)[3], V(10)[4], V(10)[5], "Lạc quan"),
        ("Data mining T10 (7 câu), cuối", V(14)[1], V(14)[2], V(14)[3], V(14)[4], V(14)[5], "Lạc quan; chỉ M04, M05 chạy lại sau sửa prompt"),
        ("**Bộ câu hỏi mới (8 câu)**", V(12)[1], V(12)[2], V(12)[3], V(12)[4], V(12)[5], "**Khách quan**")], [1, 2, 3, 4, 5]))
w(f"\n*Nguồn: `ai/eval/TONG_HOP.md` (sinh tự động từ các tệp kết quả). Bảng chọn các vòng đại diện; các vòng trung gian (sửa từng phần) có trong tệp đó. Ở lần chạy đầu của bộ data mining, hai câu M04 và M05 sai vì thiếu lưu ý bắt buộc ({len(SAI['mining_l1'])} câu sai trên 7); sau khi sửa prompt chỉ chạy lại hai câu này.*\n")
w(f"Trước khi chuyển sang nguồn Power BI, hệ thống từng đọc số liệu bằng SQL; hai vòng đầu của thời đó (bộ chính 35 câu: {V(0)[2]}; tập giữ lại 15 câu chưa từng thấy: {V(2)[2]}) cho thấy các lỗi của prompt, bộ kiểm chứng và bộ định tuyến, là phần dùng chung với bản hiện tại. Mã đọc SQL đã bị xóa; các vòng đó không còn chạy lại được và không nằm trong bảng trên.\n")
w("**Lỗi thật đã tìm thấy ở các lần chạy đầu và cách xử lý.** Các lỗi dưới đây là các câu không đạt trong tệp kết quả chưa sửa (đếm theo lý do thất bại; một câu có thể có nhiều lý do):\n")
loi = [
    ("Số không có trong fact (Gemini tự tính hoặc nhầm)", f"{demloi(SAI['vong1'], 'số không có')} câu ở vòng 1 (C12, C25, C27) và H07 ở tập giữ lại",
     "Prompt cấm tự tính và cấm số bù; fact có sẵn chuỗi hiển thị của số; V1 kiểm từng con số"),
    ("So sánh mạnh thiếu căn cứ", "C11, C28 ở vòng 1; M02 ở bộ data mining",
     "Thêm fact \"nhận xét\" do code tính (cao nhất, chênh lệch, gấp bao nhiêu lần); V7 chỉ cho dùng \"nhất\", \"gấp\" khi câu dẫn fact đó; thêm fact `mh_auc_cao_nhat` cho M02"),
    ("Dùng từ chỉ nguyên nhân", "C16 ở vòng 1; H11 (\"Tại sao tháng 12 lại trễ nhiều?\")",
     "V3; thêm ngoại lệ trong prompt: câu \"tại sao\" thì nêu số liệu và nói chỉ có sự đi kèm, không từ chối"),
    ("Định tuyến sai", "C18, C22, H03, H04, H08, H09, H14, H15 (phần lớn liên quan mẫu T9 đã bỏ); H14 (\"số điện thoại của hãng Delta\") và H15 bị chuyển nhầm sang T3",
     "Luật từ chối hiện có từ khóa ngoài dữ liệu (số điện thoại, email, \"đang hoạt động\"); T5 chỉ trả lời chiều \"cao nhất\", T3 không dùng để so sánh sân bay"),
    ("Thiếu số chuẩn", "H10 (\"Giờ nào ở JFK trễ nhiều nhất?\", thiếu 61,19%), M06 (thiếu AUC 0,64)",
     "Prompt: câu hỏi \"nhất\" hoặc so sánh phải nêu thêm số bằng chứng của đối tượng và của phía được so sánh"),
    ("Thiếu lưu ý bắt buộc", "M04, M05 (data mining, lần 1)", "Prompt `khai_pha`: lưu ý phải có trong mọi câu trả lời dù ngắn, làm vế cuối của một câu có số liệu"),
]
w(bang(["Loại lỗi", "Câu bị lỗi", "Cách xử lý"], loi))
w("\n**Cách đọc kết quả.** (a) Con số 100% ở các bộ đã dùng để sửa lỗi không nói lên khả năng với câu hỏi mới; ước lượng trung thực là các lần chạy đầu (trong bảng: 6/8 và 5/7) và bộ câu hỏi mới 8/8. Bộ mới chỉ có 8 câu, nên 8/8 là dấu hiệu tốt chứ không phải bằng chứng cho mọi câu hỏi. "
  "(b) Trước khi chạy bộ mới chỉ sửa bộ định tuyến cho câu N03 theo kiểm tra luật, không theo đầu ra của Gemini. (c) Số liệu khớp không đảm bảo câu chữ đúng ý (giới hạn của V1 đến V7).\n")
w("**Hạn chế đã biết của phần AI** (bổ sung ở mục 11.3): dữ liệu là bản Import không tự cập nhật theo kho dữ liệu; token Azure hết hạn sau khoảng 1 giờ; hai bảng data mining là CSV nhúng nên AI không có mức quan trọng của yếu tố; câu kết hợp nhiều điều kiện bị từ chối; kết quả Gemini có thể khác giữa các lần gọi (cùng số nhưng cách viết khác) nên điểm đánh giá dao động nhẹ; hạn mức lượt gọi của gói miễn phí thấp nên nhóm không chạy lặp bộ đánh giá nhiều lần.\n")

(GOC / "docs/report/chuong_10.md").write_text("\n".join(md), encoding="utf-8")
print("đã ghi docs/report/chuong_10.md,", len("\n".join(md).splitlines()), "dòng")
