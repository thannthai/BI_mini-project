"""Bộ định tuyến: từ câu hỏi tự do chọn mẫu truy vấn (T1..T8) và tham số. Không viết SQL.

Thứ tự: nút bấm -> luật từ khóa (miễn phí, không gọi LLM) -> LLM chỉ khi luật không chắc.
Mọi tham số đều được kiểm tra theo danh sách cho phép. Câu hỏi ngoài phạm vi bị từ chối, kèm danh sách việc làm được.
"""
import json
import re
import unicodedata
from dataclasses import dataclass, field

from ai.templates import MO_TA_MAU, SAN_BAY_DI, YEU_TO_THOI_TIET, ThamSoKhongHopLe

INTENT_MAU = {"T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T10"}
INTENT_HOP_LE = INTENT_MAU | {"tom_tat", "giai_thich", "ngoai_pham_vi"}
UU_TIEN = ["T7", "T6", "T5", "T3", "T4", "T2"]

TU_TUONG_LAI = ["dự đoán", "dự báo", "ngày mai", "tuần sau", "tháng sau", "năm sau", "sắp tới", "tương lai", "sẽ trễ",
                "sẽ hủy", "sẽ bị", "năm tới", "du doan", "du bao"]
TU_NGOAI_DU_LIEU = ["hành khách", "giá vé", "doanh thu", "lợi nhuận", "phi công", "hành lý", "bị phạt", "tiền phạt",
                    "tai nạn", "an toàn bay", "nhân viên", "lương", "nhiên liệu", "chi phí", "số điện thoại", "email", "địa chỉ",
                    "website", "đang hoạt động"]
KHUNG_THONG_BAO = ("Câu hỏi này nằm ngoài phạm vi của hệ thống: dữ liệu chỉ gồm các chuyến bay xuất phát từ "
                   "EWR, JFK, LGA trong năm 2013 và hệ thống không dự đoán tương lai.")


@dataclass
class QuyetDinh:
    intent: str
    params: dict = field(default_factory=dict)
    nguon: str = "luat"          # nut | luat | llm
    ly_do: str = ""
    thong_bao: str | None = None  # nội dung từ chối hoặc hỏi lại (không qua LLM)
    hoi_lai: bool = False


def danh_sach_lam_duoc() -> str:
    return "Hệ thống có thể trả lời các câu hỏi về:\n" +"\n".join(f"- {m}" for m in MO_TA_MAU.values())


def tu_choi(ly_do: str, nguon="luat", thong_bao: str | None = None) -> QuyetDinh:
    return QuyetDinh("ngoai_pham_vi", {}, nguon, ly_do, thong_bao or (KHUNG_THONG_BAO + " " + danh_sach_lam_duoc()))


def chuan_hoa(cau_hoi: str) -> str:
    return unicodedata.normalize("NFC", cau_hoi).lower().strip()


def _san_bay(t: str) -> list:
    tim = []
    for ma, mau in (("EWR", r"\bewr\b|newark"), ("JFK", r"\bjfk\b|kennedy"), ("LGA", r"\blga\b|la ?guardia")):
        if re.search(mau, t):
            tim.append(ma)
    return tim


def _ma_hang(cau_hoi: str, t: str, dm: dict) -> list:
    tim = []
    for ma, ten in dm.get("hang", {}).items():
        ten_ngan = "us airways" if ma == "US" else ten.split()[0].lower()
        if re.search(rf"(?<![A-Za-z]){re.escape(ma)}(?![A-Za-z])", cau_hoi) or re.search(rf"\b{re.escape(ten_ngan)}\b", t):
            tim.append(ma)
    return tim


def kiem_tra_tham_so(intent: str, params: dict, dm: dict) -> dict:
    """Làm sạch và kiểm tra tham số theo danh sách cho phép; ném ThamSoKhongHopLe nếu sai."""
    p = dict(params or {})
    cho_phep = {"T2": {"thang"}, "T3": {"san_bay_di"}, "T4": {"san_bay_di"}, "T5": {"top"}, "T6": {"yeu_to"}, "T7": {"hang"}}
    la = set(p) - cho_phep.get(intent, set())
    if la:
        raise ThamSoKhongHopLe(f"tham số không hợp lệ cho {intent}: {sorted(la)}")
    if "thang" in p and p["thang"] is not None and not (isinstance(p["thang"], int) and 1 <= p["thang"] <= 12):
        raise ThamSoKhongHopLe("thang phải từ 1 đến 12")
    if intent == "T3" and p.get("san_bay_di") not in SAN_BAY_DI:
        raise ThamSoKhongHopLe("T3 cần san_bay_di thuộc EWR/JFK/LGA")
    if intent == "T4" and p.get("san_bay_di") not in (None, *SAN_BAY_DI):
        raise ThamSoKhongHopLe("san_bay_di không hợp lệ")
    if "top" in p and not (isinstance(p["top"], int) and 1 <= p["top"] <= 20):
        raise ThamSoKhongHopLe("top phải từ 1 đến 20")
    if p.get("yeu_to") not in (None, *YEU_TO_THOI_TIET):
        raise ThamSoKhongHopLe("yeu_to không hợp lệ")
    if p.get("hang") not in (None, *dm.get("hang", {})):
        raise ThamSoKhongHopLe("hang không hợp lệ")
    return {k: v for k, v in p.items() if v is not None}


# Các "chiều" thông tin mà từng mẫu hỗ trợ; câu hỏi nhắc chiều ngoài danh sách thì luật không đủ, cần bộ định tuyến LLM 
CHIEU_MAU_HO_TRO = {"T1": set(), "T2": {"thang"}, "T3": {"hang", "hang_cu_the", "san_bay"}, "T4": {"gio", "san_bay"},
                    "T5": {"diem_den"}, "T6": {"thoi_tiet"}, "T7": {"tuoi", "hang", "hang_cu_the"}}


def _chieu_trong_cau(cau_hoi: str, t: str, dm: dict) -> set:
    c = set()
    if re.search(r"thứ (?:hai|ba|tư|năm|sáu|bảy)|chủ nhật|trong tuần|các thứ|mỗi thứ|từng thứ|theo thứ|thứ nào|thứ mấy", t):
        c.add("thu")
    if re.search(r"cuối tuần|ngày thường", t):
        c.add("cuoi_tuan")
    if re.search(r"tháng\s*\d|tháng nào|theo tháng|hàng tháng|mỗi tháng|từng tháng|những tháng|các tháng", t):
        c.add("thang")
    if re.search(r"(?<!đúng )(?<!trễ )giờ\b|khung giờ|theo giờ|buổi (?:sáng|chiều|tối|nào)|ban đêm|lúc nào trong ngày|thời điểm nào trong ngày", t):
        c.add("gio")
    if re.search(r"mưa|tầm nhìn|sương|gió|thời tiết", t):
        c.add("thoi_tiet")
    if re.search(r"tuổi|máy bay (?:cũ|mới|già)", t):
        c.add("tuoi")
    if _san_bay(t):
        c.add("san_bay")
    if _ma_hang(cau_hoi, t, dm):
        c.add("hang_cu_the")
    if re.search(r"\bhãng|airline|carrier", t):
        c.add("hang")
    if re.search(r"điểm đến|nơi đến|sân bay đến", t):
        c.add("diem_den")
    return c


def _ung_vien(t: str) -> set:
    c = set()
    if re.search(r"bất thường|ngày tệ|ngày xấu|ngày tồi", t):
        c.add("giai_thich")
    if re.search(r"tóm tắt|tổng quan|tổng hợp|\bkpi\b", t):
        c.add("tom_tat")
    if re.search(r"tuổi|máy bay (?:cũ|mới|già)", t):
        c.add("T7")
    if re.search(r"mưa|tầm nhìn|sương|gió|thời tiết", t):
        c.add("T6")
    if re.search(r"điểm đến|nơi đến|sân bay đến|đến sân bay nào|đi đâu", t):
        c.add("T5")
    if re.search(r"\bhãng|airline|carrier", t):
        c.add("T3")
    if re.search(r"(?<!đúng )(?<!trễ )giờ\b|khung giờ|theo giờ|buổi (?:sáng|chiều|tối|nào)|ban đêm|lúc nào trong ngày|thời điểm nào trong ngày", t):
        c.add("T4")
    if re.search(r"tháng\s*\d|theo tháng|hàng tháng|mỗi tháng|từng tháng|tháng nào|những tháng|các tháng", t):
        c.add("T2")
    return c


def _tham_so(intent: str, cau_hoi: str, t: str, dm: dict):
    """Trả về (params, thong_bao_hoi_lai | None)."""
    sb = _san_bay(t)
    if intent == "T3":
        if len(sb) == 1:
            return {"san_bay_di": sb[0]}, None
        return {}, "Bạn muốn so sánh các hãng ở sân bay nào (EWR, JFK hay LGA)?"
    if intent == "T4":
        return ({"san_bay_di": sb[0]} if len(sb) == 1 else {}), None
    if intent == "T2":
        m = re.search(r"tháng\s*(\d{1,2})\b", t)
        if m:
            thang = int(m.group(1))
            if not 1 <= thang <= 12:
                return {}, "Tháng phải từ 1 đến 12."
            return {"thang": thang}, None
        return {}, None
    if intent == "T5":
        m = re.search(r"top\s*(\d{1,2})\b|(\d{1,2})\s*(?:điểm đến|nơi đến)", t)
        if m:
            n = int(m.group(1) or m.group(2))
            return ({"top": n} if 1 <= n <= 20 else {}), None
        return {}, None
    if intent == "T6":
        if re.search(r"mưa", t):
            return {"yeu_to": "mua"}, None
        if re.search(r"tầm nhìn|sương", t):
            return {"yeu_to": "tam_nhin"}, None
        if re.search(r"gió", t):
            return {"yeu_to": "gio_manh"}, None
        return {}, None
    if intent == "T7":
        h = _ma_hang(cau_hoi, t, dm)
        return ({"hang": h[0]} if len(h) == 1 else {}), None
    return {}, None


_DAU_HIEU_TIEP_NOI = re.compile(r"^(?:thế |vậy |à |ừ |ok )?(?:còn|và|thế còn|vậy còn|so với|còn về)\b|thì sao|như vậy thì|cũng vậy|tương tự")


def _tiep_noi(cau_hoi: str, t: str, dm: dict, truoc: "QuyetDinh"):
    """Câu hỏi tiếp nối ('còn LGA thì sao?'): dùng lại intent trước và chỉ đổi tham số mới nêu. None nếu không phải."""
    if truoc is None or truoc.intent not in INTENT_MAU:
        return None
    if not truoc.hoi_lai and not _DAU_HIEU_TIEP_NOI.search(t):  # câu trả lời cho câu "hỏi lại" thì không cần dấu hiệu
        return None
    sb = _san_bay(t)
    params, hoi = _tham_so(truoc.intent, cau_hoi, t, dm)
    if truoc.intent == "T3":
        params = {"san_bay_di": sb[0]} if len(sb) == 1 else {}
    if not params:
        return None
    hop = {**truoc.params, **params}
    return QuyetDinh(truoc.intent, kiem_tra_tham_so(truoc.intent, hop, dm), "luat", f"câu hỏi tiếp nối: dùng lại {truoc.intent}, đổi {list(params)}")


# ---- Câu so sánh theo thứ trong tuần: dashboard Power BI không có chiều này ----
_HOI_THU = re.compile(r"thứ nào|thứ mấy|ngày nào trong tuần|trong tuần|các thứ|mỗi thứ|từng thứ|theo thứ")
_THU_CU_THE = re.compile(r"thứ (?:hai|ba|tư|năm|sáu|bảy)|chủ nhật")
KHONG_CO_CHIEU_DASHBOARD = ("Câu hỏi này cần chiều thông tin mà dashboard Power BI không thể hiện (ví dụ so sánh theo thứ trong tuần hoặc kết hợp "
                            "nhiều điều kiện), nên hệ thống không trả lời. ")


_MINING = re.compile(r"phân cụm|nhóm ngày|cụm ngày|chia (?:các |những )?ngày|data mining|khai phá dữ liệu|\bauc\b|mô hình phân loại|k-?means|"
                     r"nhóm các ngày|\bngày\b[^.?!]{0,40}\bnhóm\b|\bnhóm\b[^.?!]{0,20}\bngày\b|\bmô hình\b[^.?!]{0,40}(?:phân biệt|phân loại)")


def dinh_tuyen_theo_luat(cau_hoi: str, dm: dict, ngu_canh: "QuyetDinh | None" = None):
    """Trả về (QuyetDinh | None, các_ứng_viên). None nghĩa là luật không chắc, cần LLM.
    ngu_canh: quyết định của câu trước, để hiểu câu tiếp nối."""
    t = chuan_hoa(cau_hoi)
    nam = {int(n) for n in re.findall(r"\b(19\d{2}|20\d{2})\b", t)}
    if nam - {2013}:
        return tu_choi(f"hỏi về năm {sorted(nam - {2013})[0]}, dữ liệu chỉ có năm 2013"), set()
    for tu in TU_TUONG_LAI:
        if tu in t:
            return tu_choi(f"hỏi về tương lai hoặc dự đoán ('{tu}')"), set()
    for tu in TU_NGOAI_DU_LIEU:
        if tu in t:
            return tu_choi(f"hỏi về dữ liệu không có ('{tu}')"), set()
    c = _ung_vien(t)
    if not c:
        tn = _tiep_noi(cau_hoi, t, dm, ngu_canh)
        if tn is not None:
            return tn, c
    if "giai_thich" not in c and "tom_tat" not in c and _HOI_THU.search(t) and not _THU_CU_THE.search(t):
        return tu_choi("câu hỏi so sánh theo thứ trong tuần, dashboard không có chiều này", thong_bao=KHONG_CO_CHIEU_DASHBOARD + danh_sach_lam_duoc()), c
    if _MINING.search(t):
        return QuyetDinh("T10", {}, "luat", "câu hỏi về nhóm ngày hoặc mô hình phân loại (data mining, Q9)"), c
    if "giai_thich" in c:
        return QuyetDinh("giai_thich", {}, "luat", "câu hỏi về ngày bất thường"), c
    if "tom_tat" in c and len(c) == 1:
        return QuyetDinh("tom_tat", {}, "luat", "yêu cầu tóm tắt"), c
    mau = [m for m in UU_TIEN if m in c]
    if len(mau) == 1:
        # câu nhắc chiều thông tin mà mẫu được chọn không hỗ trợ, hoặc hỏi ngược chiều với cách mẫu xếp hạng: để LLM cân nhắc 
        chieu = _chieu_trong_cau(cau_hoi, t, dm)
        if chieu - CHIEU_MAU_HO_TRO[mau[0]] or (mau[0] == "T5" and re.search(r"\bít\b|thấp nhất|tốt nhất|đúng giờ nhất|ít nhất", t)):
            return None, set(mau)
        params, hoi = _tham_so(mau[0], cau_hoi, t, dm)
        if mau[0] == "T3" and hoi:  # thiếu sân bay: câu hỏi có thể là câu tổng quát nên hỏi LLM trước; không có LLM mới hỏi lại
            return None, set(mau)
        if hoi:
            return QuyetDinh(mau[0], {}, "luat", "thiếu tham số", hoi, hoi_lai=True), c
        return QuyetDinh(mau[0], kiem_tra_tham_so(mau[0], params, dm), "luat", f"từ khóa khớp {mau[0]}"), c
    if not mau and re.search(r"đúng giờ|tỷ lệ|độ trễ|bao nhiêu chuyến|tổng số chuyến|cả năm|chuyến bay|hủy|trễ|chậm", t):
        # chỉ chắc chắn là KPI cả năm khi câu ngắn hoặc nói rõ "cả năm/tổng"; câu dài có thể là câu kết hợp 
        if not _chieu_trong_cau(cau_hoi, t, dm) and (re.search(r"cả năm|tổng số|toàn bộ|năm 2013", t) or len(t.split()) <= 7):
            return QuyetDinh("T1", {}, "luat", "câu hỏi KPI chung"), c
        return None, {"T1"}
    return None, set(mau)


def dinh_tuyen_bang_llm(llm, cau_hoi: str, dm: dict, replay_only: bool = False) -> QuyetDinh:
    from ai.answer import doc_prompt  # tránh vòng nhập
    prompt = doc_prompt("dinh_tuyen").replace("{cau_hoi}", cau_hoi)
    kq = llm.generate(system="Chỉ trả về JSON hợp lệ theo đúng yêu cầu.", prompt=prompt, replay_only=replay_only)
    try:
        d = json.loads(re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", kq.van_ban.strip()))
        intent = d["intent"]
        if intent not in INTENT_HOP_LE:
            raise ValueError("intent lạ")
        if intent == "ngoai_pham_vi":
            return tu_choi("bộ định tuyến đánh giá ngoài phạm vi", "llm")
        goc = d.get("params") or {}
        if intent in INTENT_MAU and not goc:  # mẫu hợp lệ nhưng Gemini không nêu tham số (ví dụ T3 chưa có sân bay): hỏi lại như đường luật
            _, hoi = _tham_so(intent, cau_hoi, chuan_hoa(cau_hoi), dm)
            if hoi:
                return QuyetDinh(intent, {}, "llm", str(d.get("ly_do", ""))[:200] or "thiếu tham số", hoi, hoi_lai=True)
        params = kiem_tra_tham_so(intent, goc, dm) if intent in INTENT_MAU else {}
        return QuyetDinh(intent, params, "llm", str(d.get("ly_do", ""))[:200])
    except (KeyError, ValueError, TypeError, ThamSoKhongHopLe):
        return tu_choi("bộ định tuyến trả về kết quả không hợp lệ", "llm")


def dinh_tuyen(cau_hoi: str, dm: dict, *, llm=None, replay_only: bool = False, ngu_canh: "QuyetDinh | None" = None) -> QuyetDinh:
    quyet, ung_vien = dinh_tuyen_theo_luat(cau_hoi, dm, ngu_canh)
    if quyet is not None:
        return quyet
    if llm is not None:
        try:
            return dinh_tuyen_bang_llm(llm, cau_hoi, dm, replay_only)
        except Exception as e:  # noqa: BLE001 (hết quota, mất mạng, chế độ phát lại chưa có bản lưu...)
            if not ung_vien:
                if type(e).__name__ == "KhongCoTrongCache":
                    return tu_choi("chưa có kết quả đã lưu cho câu hỏi này (chế độ phát lại không gọi Gemini)", thong_bao=(
                        "Chưa có kết quả đã lưu cho câu hỏi này. Ở chế độ phát lại hệ thống không gọi Gemini; "
                        "hãy tắt 'Chỉ phát lại từ bộ nhớ đệm' để hỏi mới (tốn 1 đến 2 lượt gọi)."))
                return tu_choi(f"không xác định được chủ đề và bộ định tuyến LLM lỗi ({type(e).__name__})")
    if ung_vien == {"T1"}:  # không có LLM: T1 là mặc định cho câu hỏi KPI
        return QuyetDinh("T1", {}, "luat", "câu hỏi KPI chung (không có bộ định tuyến LLM)")
    if ung_vien:  # nhiều chủ đề: lấy theo thứ tự ưu tiên và ghi rõ
        m = next(m for m in UU_TIEN if m in ung_vien)
        t = chuan_hoa(cau_hoi)
        params, hoi = _tham_so(m, cau_hoi, t, dm)
        if hoi:
            return QuyetDinh(m, {}, "luat", "thiếu tham số", hoi, hoi_lai=True)
        return QuyetDinh(m, kiem_tra_tham_so(m, params, dm), "luat", f"nhiều chủ đề, chọn {m} theo thứ tự ưu tiên")
    return tu_choi("không có mẫu truy vấn nào khớp câu hỏi")
