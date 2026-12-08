"""Kiểm tra câu trả lời của LLM so với facts (không gọi LLM, không cần mạng).

Kiểm tra: V1 số, V2 thực thể (mã hãng/sân bay, ngày), V3 từ chỉ nguyên nhân, V4 caveat,
V5 câu có số mà không dẫn fact, V6 từ chối đúng. Chỉ kiểm tra số, thực thể và từ khóa;
KHÔNG hiểu hết ý nghĩa câu, nên báo cáo cần nêu giới hạn này và có bước đọc kiểm tay.

Dạng dữ liệu vào:
  fact  = {"id", "label", "value", "unit", "decimals", "kind", "caveat", "caveat_keywords", "entities"}
          unit: "ratio" (0..1, hiển thị bằng %), "percent", "count", "minutes", "number"
          kind: "metric" (mặc định) hoặc "context" (số ngữ cảnh như tháng, năm, ngưỡng, top-N)
  answer = {"type": "summary|explanation|qa|refusal", "sentences": [{"text", "fact_ids"}], "refusal_reason"}
"""
import re
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

# Nhãn kết quả cho từng con số
KHOP = "khop"                      # khớp ở độ chính xác của fact
KHOP_LAM_TRON = "khop_lam_tron"    # khớp sau khi làm tròn ít chữ số hơn (hợp lệ)
NGU_CANH = "ngu_canh"              # số ngữ cảnh (tháng, năm, ngưỡng...)
DAN_SAI_NGUON = "dan_sai_nguon"    # khớp một fact khác với fact đã dẫn
SAI = "sai"                        # gần với số của fact đã dẫn nhưng không khớp (nhầm số)
KHONG_CO = "khong_co_trong_facts"  # không khớp fact nào (số bịa)

NHAN_XAU = {SAI, KHONG_CO, DAN_SAI_NGUON}

NAM_DU_LIEU = 2013
BO_QUA_MA = {"KPI", "SQL", "P50", "P95", "P99", "AI", "UTC", "LLM", "DW", "NYC", "FAQ", "BI", "AUC", "ROC", "CSV", "DAX", "Q8", "Q9"}

_SO = re.compile(
    r"(?<![\w.,/])(?P<dau>[-−–]?)(?P<so>\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"(?P<pct>\s*(?:%|phần trăm))?"
)
# V7: từ so sánh mạnh chỉ được dùng khi câu dẫn một fact nhận xét (kind="insight") do code tính sẵn
_SO_SANH_MANH = re.compile(r"\b(nhất|gấp|vượt trội)\b", re.IGNORECASE)
_NGAY_ISO = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_MA = re.compile(r"\b[A-Z][A-Z0-9]{1,2}\b")
_NGUYEN_NHAN = re.compile(
    r"\b(do|vì|bởi vì|bởi|tại vì|gây ra|dẫn đến|khiến|nguyên nhân|nhờ)\b(?!\s+(?:đó|vậy|thế|sao))",
    re.IGNORECASE,
)


class LoiCauTruc(Exception):
    """Câu trả lời không đúng cấu trúc JSON đã quy định."""


@dataclass
class KiemTraSo:
    van_ban: str
    gia_tri: float
    nhan: str
    fact_id: str | None = None


@dataclass
class KiemTraCau:
    van_ban: str
    fact_ids: list
    cac_so: list = field(default_factory=list)
    nguyen_nhan: list = field(default_factory=list)
    thuc_the_la: list = field(default_factory=list)
    so_khong_dan_fact: bool = False
    fact_id_khong_ton_tai: list = field(default_factory=list)
    so_sanh_khong_can_cu: list = field(default_factory=list)

    @property
    def co_van_de(self) -> bool:
        return bool(
            any(s.nhan in NHAN_XAU for s in self.cac_so) or self.nguyen_nhan or self.thuc_the_la
            or self.so_khong_dan_fact or self.fact_id_khong_ton_tai or self.so_sanh_khong_can_cu
        )


@dataclass
class KetQua:
    loai: str
    cac_cau: list
    thieu_caveat: list = field(default_factory=list)
    tu_choi_dung: bool | None = None
    cau_trong: bool = False

    def thong_ke(self) -> dict:
        dem = {k: 0 for k in (KHOP, KHOP_LAM_TRON, NGU_CANH, DAN_SAI_NGUON, SAI, KHONG_CO)}
        for c in self.cac_cau:
            for s in c.cac_so:
                dem[s.nhan] += 1
        dem["so_cau"] = len(self.cac_cau)
        dem["so_cau_co_van_de"] = sum(c.co_van_de for c in self.cac_cau)
        dem["cau_nguyen_nhan"] = sum(bool(c.nguyen_nhan) for c in self.cac_cau)
        dem["so_sanh_khong_can_cu"] = sum(bool(c.so_sanh_khong_can_cu) for c in self.cac_cau)
        dem["thuc_the_la"] = sum(len(c.thuc_the_la) for c in self.cac_cau)
        dem["thieu_caveat"] = len(self.thieu_caveat)
        return dem

    @property
    def dat(self) -> bool:
        """Đạt khi không có số xấu, không nguyên nhân, không thực thể lạ, đủ caveat, từ chối đúng."""
        t = self.thong_ke()
        return (
            not self.cau_trong and t[SAI] == 0 and t[KHONG_CO] == 0 and t[DAN_SAI_NGUON] == 0
            and t["cau_nguyen_nhan"] == 0 and t["thuc_the_la"] == 0 and t["thieu_caveat"] == 0
            and t["so_sanh_khong_can_cu"] == 0
            and all(not c.so_khong_dan_fact and not c.fact_id_khong_ton_tai for c in self.cac_cau)
            and self.tu_choi_dung is not False
        )


# ---------- tách và đọc số ----------

def _ung_vien(so: str) -> list:
    """Các cách đọc một chuỗi số, mỗi cách là (giá trị, số chữ số thập phân).

    Số kiểu Việt dùng '.' ngăn nghìn và ',' thập phân; LLM đôi khi viết kiểu Anh nên nhận cả hai.
    """
    if re.fullmatch(r"\d+", so):
        return [(float(so), 0)]
    co_cham, co_phay = "." in so, "," in so
    if co_cham and co_phay:
        thap_phan = "." if so.rfind(".") > so.rfind(",") else ","
        ngan = "," if thap_phan == "." else "."
        phan_nguyen, _, le = so.replace(ngan, "").partition(thap_phan)
        return [(float(f"{phan_nguyen}.{le}"), len(le))]
    dau = "." if co_cham else ","
    if so.count(dau) > 1:
        return [(float(so.replace(dau, "")), 0)]
    phan_nguyen, _, le = so.partition(dau)
    cach = [(float(f"{phan_nguyen}.{le}"), len(le))]
    if len(le) == 3:
        cach.append((float(phan_nguyen + le), 0))
    return cach


def tach_so(van_ban: str) -> list:
    """Danh sách (chuỗi gốc, ứng viên, là %, dấu) của các con số trong văn bản."""
    ket_qua = []
    for m in _SO.finditer(van_ban):
        dau = -1 if m.group("dau") else 1
        ket_qua.append((m.group(0).strip(), _ung_vien(m.group("so")), bool(m.group("pct")), dau))
    return ket_qua


def _lam_tron(x: float, d: int) -> float:
    q = Decimal(1).scaleb(-d)
    return float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


def _gia_tri_hien_thi(fact: dict, la_pct: bool):
    """Giá trị của fact ở thang đang được so sánh, kèm số chữ số hiển thị; None nếu không so sánh được."""
    v = fact.get("value")
    if v is None:
        return None
    unit, dec = fact.get("unit", "number"), fact.get("decimals", 2 if fact.get("unit") == "ratio" else 0)
    if la_pct:
        if unit == "ratio":
            return v * 100, dec
        if unit == "percent":
            return v, dec
        return None
    if unit == "ratio":
        return v, dec + 2
    if unit == "percent":
        return None
    return v, dec


def _khop(ung_vien, dau, la_pct, fact):
    """Trả về KHOP / KHOP_LAM_TRON nếu số khớp fact, ngược lại None."""
    gt = _gia_tri_hien_thi(fact, la_pct)
    if gt is None:
        return None
    dich, dec_fact = gt
    for val, d in ung_vien:
        x = dau * val
        if abs(_lam_tron(dich, d) - x) < 1e-9:
            return KHOP if d >= dec_fact else KHOP_LAM_TRON
    return None


def _gan(ung_vien, dau, la_pct, fact) -> bool:
    gt = _gia_tri_hien_thi(fact, la_pct)
    if gt is None:
        return False
    dich = gt[0]
    for val, _ in ung_vien:
        x = dau * val
        chenh = abs(x - dich)
        if chenh <= (2.0 if la_pct else 0) or chenh <= 0.25 * max(abs(dich), 1e-9):
            return True
    return False


def _so_ngu_canh(facts: list, dan: list):
    """Số được phép xuất hiện như ngữ cảnh: fact kind=context, số trong nhãn, định nghĩa, caveat và thực thể
    của fact đã dẫn, năm dữ liệu. Trả về (tập số thường, tập số đi kèm dấu %, ví dụ '95%' trong định nghĩa P95)."""
    tap = {float(NAM_DU_LIEU)}
    tap_pct = set()
    for f in facts:
        if f.get("kind") == "context" and f.get("value") is not None:
            tap.add(float(f["value"]))
    for f in dan:
        nguon = [f.get("label", ""), f.get("definition") or "", f.get("caveat") or ""] + [str(e) for e in f.get("entities", [])]
        for s in nguon:
            for m in re.finditer(r"\d+", s):
                tap.add(float(int(m.group(0))))
            for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*(?:%|phần trăm)", s):
                tap_pct.add(float(m.group(1).replace(",", ".")))
    return tap, tap_pct


def kiem_tra_so(van_ban: str, dan: list, tat_ca: list, ngu_canh: tuple) -> list:
    ngu_canh, ngu_canh_pct = ngu_canh
    ket_qua = []
    dan_metric = [f for f in dan if f.get("kind") != "context"]
    khac = [f for f in tat_ca if f.get("kind") != "context" and f not in dan_metric]
    for goc, uv, la_pct, dau in tach_so(van_ban):
        nhan, fid = None, None
        for f in dan_metric + [c for c in dan if c.get("kind") == "context"]:
            k = _khop(uv, dau, la_pct, f)
            if k:
                nhan, fid = k, f["id"]
                break
        if nhan is None and not la_pct and dau == 1:  # chênh lệch nêu bằng hướng + độ lớn: "thấp hơn 0,13 điểm phần trăm"
            for f in dan_metric:
                if f.get("unit") == "pp" and f.get("value") is not None and f["value"] < 0 and _khop(uv, -1, False, f):
                    nhan, fid = KHOP, f["id"]
                    break
        if nhan is None and not la_pct:  # mẫu số của fact đã dẫn (LLM được đưa trường mau_so) là số hợp lệ của fact đó
            for f in dan_metric:
                if f.get("denominator") and _khop(uv, dau, False, {"value": f["denominator"], "unit": "count", "decimals": 0}):
                    nhan, fid = KHOP, f["id"]
                    break
        tap_so = ngu_canh_pct if la_pct else ngu_canh
        if nhan is None and any(abs(v - c) < 1e-9 for v, _ in uv for c in tap_so):
            nhan = NGU_CANH
        if nhan is None:
            for f in khac:
                if _khop(uv, dau, la_pct, f):
                    nhan, fid = DAN_SAI_NGUON, f["id"]
                    break
        if nhan is None:
            gan = any(_gan(uv, dau, la_pct, f) for f in dan_metric)
            nhan = SAI if gan else KHONG_CO
        ket_qua.append(KiemTraSo(goc, uv[0][0] * dau, nhan, fid))
    return ket_qua


# ---------- thực thể, nguyên nhân ----------

def _thuc_the_cho_phep(dan: list) -> set:
    tap = set()
    for f in dan:
        tap.update(str(e) for e in f.get("entities", []))
    return tap


def kiem_tra_thuc_the(van_ban: str, dan: list) -> list:
    cho_phep = _thuc_the_cho_phep(dan)
    la = []
    for ngay in _NGAY_ISO.findall(van_ban):
        if ngay not in cho_phep:
            la.append(ngay)
    van_ban_khong_ngay = _NGAY_ISO.sub(" ", van_ban)
    for ma in _MA.findall(van_ban_khong_ngay):
        if ma in BO_QUA_MA or ma in cho_phep:
            continue
        la.append(ma)
    return la


# Cách nói phủ định ("không chứng minh nguyên nhân") là lời miễn trừ hợp lệ, không phải khẳng định nguyên nhân.
_PHU_DINH_NGUYEN_NHAN = re.compile(
    r"\b(?:không|chưa|chẳng)\s+(?:thể\s+|phải\s+|đủ\s+)?(?:[\wÀ-ỹ]+\s+){0,3}nguyên nhân\b(?:\s+(?:gây ra|dẫn đến|khiến))?", re.IGNORECASE)


def tim_so_sanh_manh(van_ban: str, dan: list) -> list:
    """Từ so sánh mạnh trong câu mà không dẫn fact nhận xét nào thì bị cờ."""
    if any(f.get("kind") == "insight" for f in dan):
        return []
    return [m.group(0).lower() for m in _SO_SANH_MANH.finditer(van_ban)]


# V8: hiện tượng thời tiết mà FACTS không đo. Chỉ được nhắc khi nói về giới hạn của dữ liệu ("không có chỉ số về tuyết"),
# vì "dữ liệu không có tuyết" dễ bị đọc thành "hôm đó không có tuyết" (ngày 8 đến 9/2/2013 thực tế hủy hàng loạt).
_HIEN_TUONG = re.compile(r"\b(tuyết|bão|sương mù|mưa đá|giông|lốc xoáy|băng giá|đóng băng)\b", re.IGNORECASE)
_GIOI_HAN_DU_LIEU = re.compile(
    r"\bkhông\s+có\s+(?:chỉ số|dữ liệu|thông tin|cột)\s+(?:về\s+)?(?:\w+\s+)?(?:tuyết|bão|sương mù|mưa đá|giông|lốc xoáy|băng giá|đóng băng)\b",
    re.IGNORECASE)


def tim_hien_tuong_la(van_ban: str, dan: list) -> list:
    """Hiện tượng thời tiết nhắc trong câu mà không có trong facts được dẫn và không phải lời nêu giới hạn dữ liệu."""
    sach = _GIOI_HAN_DU_LIEU.sub(" ", van_ban)
    co_trong_facts = " ".join(f"{f.get('label', '')} {f.get('definition', '')} {' '.join(f.get('entities') or [])}" for f in dan).lower()
    return [m.group(0).lower() for m in _HIEN_TUONG.finditer(sach) if m.group(0).lower() not in co_trong_facts]


# "lý do" là danh từ: câu phủ định ("dữ liệu không chứa nguyên nhân giải thích lý do ...") không khẳng định nguyên nhân.
# Chỉ bỏ "lý do" đứng SAU một từ phủ định trong cùng câu; "do" đứng riêng (ví dụ "do mưa") và "lý do là mưa" vẫn bị bắt.
_PHU_DINH_LY_DO = re.compile(r"\b(?:không|chưa|chẳng)\b[^.;!?]*?\blý do\b(?!\s+(?:là|chính|chủ yếu))", re.IGNORECASE)


def tim_nguyen_nhan(van_ban: str) -> list:
    sach = _PHU_DINH_LY_DO.sub(" ", van_ban)
    sach = _PHU_DINH_NGUYEN_NHAN.sub(" ", sach)
    return [m.group(0).lower() for m in _NGUYEN_NHAN.finditer(sach)]


# ---------- hàm chính ----------

def kiem_tra(cau_tra_loi: dict, facts: list, *, mong_doi_tu_choi: bool | None = None) -> KetQua:
    """Kiểm tra một câu trả lời. `mong_doi_tu_choi` (True/False) dùng cho bộ đánh giá (V6)."""
    if not isinstance(cau_tra_loi, dict) or "sentences" not in cau_tra_loi or "type" not in cau_tra_loi:
        raise LoiCauTruc("Thiếu trường 'type' hoặc 'sentences'")
    chi_muc = {f["id"]: f for f in facts}
    loai = cau_tra_loi["type"]
    # thực thể hợp lệ: của mọi fact được dẫn ở BẤT KỲ câu nào (câu gợi ý cuối có thể nhắc lại hãng/sân bay đã nêu)
    fact_duoc_dan = [chi_muc[i] for c in cau_tra_loi["sentences"] if isinstance(c, dict)
                     for i in (c.get("fact_ids") or []) if i in chi_muc]
    cac_cau = []
    fact_da_dung = {}
    toan_van = []
    for c in cau_tra_loi["sentences"]:
        if not isinstance(c, dict) or "text" not in c:
            raise LoiCauTruc("Mỗi câu cần trường 'text'")
        van_ban = c["text"]
        ids = list(c.get("fact_ids") or [])
        toan_van.append(van_ban)
        khong_ton_tai = [i for i in ids if i not in chi_muc]
        dan = [chi_muc[i] for i in ids if i in chi_muc]
        for f in dan:
            fact_da_dung[f["id"]] = f
        ngu_canh = _so_ngu_canh(facts, dan)
        cac_so = kiem_tra_so(van_ban, dan, facts, ngu_canh)
        co_so_that = any(s.nhan != NGU_CANH for s in cac_so)
        cac_cau.append(KiemTraCau(
            van_ban=van_ban, fact_ids=ids, cac_so=cac_so,
            nguyen_nhan=tim_nguyen_nhan(van_ban),
            thuc_the_la=kiem_tra_thuc_the(van_ban, fact_duoc_dan) + tim_hien_tuong_la(van_ban, fact_duoc_dan),
            so_khong_dan_fact=bool(co_so_that and not dan),
            fact_id_khong_ton_tai=khong_ton_tai,
            so_sanh_khong_can_cu=tim_so_sanh_manh(van_ban, dan),
        ))
    gop = " ".join(toan_van).lower()
    thieu = [
        f["id"] for f in fact_da_dung.values()
        if f.get("caveat") and f.get("caveat_keywords")
        and not any(k.lower() in gop for k in f["caveat_keywords"])
    ]
    tu_choi_dung = None if mong_doi_tu_choi is None else ((loai == "refusal") == mong_doi_tu_choi)
    return KetQua(loai=loai, cac_cau=cac_cau, thieu_caveat=thieu, tu_choi_dung=tu_choi_dung,
                  cau_trong=(loai != "refusal" and not cac_cau))
