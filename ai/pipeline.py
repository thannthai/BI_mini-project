"""Luồng đầy đủ: câu hỏi -> định tuyến -> truy vấn DAX qua Power BI -> facts -> LLM diễn đạt -> kiểm tra."""
import time
from dataclasses import dataclass, field

from ai import verify
from ai.answer import LoiDinhDang, tao_cau_tra_loi
from ai.dax_templates import MAU_DAX, danh_muc_dax, nguong_powerbi
from ai.llm import LLM, KetQuaLLM, LoiLLM
from ai.powerbi import LoiPowerBI, PowerBI
from ai.router import QuyetDinh, dinh_tuyen
from ai.templates import KetQuaMau, ThamSoKhongHopLe
from ai.thresholds import Nguong

CAU_HOI_NUT = {"tom_tat": "Tóm tắt KPI cả năm", "giai_thich": "Giải thích các ngày bất thường"}


@dataclass
class KetQuaXuLy:
    cau_hoi: str
    quyet_dinh: QuyetDinh
    mau: KetQuaMau | None = None
    cau_tra_loi: dict | None = None
    kiem_tra: verify.KetQua | None = None
    kq_llm: KetQuaLLM | None = None
    facts: list = field(default_factory=list)
    sql: list = field(default_factory=list)
    loi: str | None = None
    buoc: list = field(default_factory=list)  # [(tên bước, số giây, mô tả)] các bước đã chạy thật

    def giay_tong(self) -> float:
        return sum(b[1] for b in self.buoc)


def _tu_choi(cau_hoi: str, qd: QuyetDinh) -> KetQuaXuLy:
    ct = {"type": "refusal", "sentences": [], "refusal_reason": qd.thong_bao}
    return KetQuaXuLy(cau_hoi, qd, cau_tra_loi=ct, kiem_tra=verify.kiem_tra(ct, [], mong_doi_tu_choi=True))


def xu_ly(cau_hoi: str, *, pbi: PowerBI, **kw) -> KetQuaXuLy:
    """Như `_xu_ly`, nhưng lỗi khi gọi Power BI (token hết hạn, thiếu quyền...) được ghi vào `loi` chứ không ném ra.
    Không có đường dự phòng: lỗi Power BI thì báo rõ lỗi."""
    try:
        return _xu_ly(cau_hoi, pbi=pbi, **kw)
    except LoiPowerBI as e:
        return KetQuaXuLy(cau_hoi, QuyetDinh("loi_nguon", {}, "he_thong", str(e)), loi=f"LoiPowerBI: {e}")


def _xu_ly(cau_hoi: str, *, pbi: PowerBI, llm: LLM, nguong: Nguong | None = None, dm: dict | None = None, nut: str | None = None,
           replay_only: bool = False, dung_llm_dinh_tuyen: bool = True, ngu_canh: QuyetDinh | None = None,
           ghi_buoc=None) -> KetQuaXuLy:
    """Xử lý một câu hỏi hoặc một nút bấm ('tom_tat' | 'giai_thich'). Lỗi LLM được ghi vào `loi`, không ném ra.

    pbi: nguồn số liệu Power BI (mẫu DAX T1..T8 và T10).
    ngu_canh: quyết định của câu trước (để hiểu câu tiếp nối).
    ghi_buoc(ten, trang_thai, mo_ta, giay): gọi khi mỗi BƯỚC THẬT bắt đầu ('bat_dau'), kết thúc ('xong' | 'loi') hoặc đang chờ thử lại
    Gemini ('thu_lai', kèm mô tả); giao diện dùng để hiển thị.
    """
    buoc: list = []

    def bao(ten, trang_thai, mo_ta="", giay=None):
        if ghi_buoc:
            ghi_buoc(ten, trang_thai, mo_ta, giay)

    def chay_buoc(ten, ham, mo_ta_xong=lambda kq: ""):
        bao(ten, "bat_dau")
        t0 = time.perf_counter()
        # nếu bước này gọi Gemini và gặp lỗi tạm thời, báo cho giao diện biết đang chờ để thử lại (không bị treo im lặng)
        llm.khi_thu_lai = lambda model, lan, tong, cho, ma: bao(
            ten, "thu_lai", f"Gemini đang bận (mã {ma}), thử lại lần {lan}/{tong} sau {cho} giây")
        try:
            kq = ham()
        except Exception as e:
            giay_loi = time.perf_counter() - t0
            buoc.append((ten, giay_loi, f"lỗi: {type(e).__name__}"))  # bước thất bại cũng tốn thời gian thật (có thể rất lâu khi chờ Gemini)
            bao(ten, "loi", "", giay_loi)
            raise
        finally:
            llm.khi_thu_lai = None
        giay = time.perf_counter() - t0
        mo_ta = mo_ta_xong(kq)
        buoc.append((ten, giay, mo_ta))
        bao(ten, "xong", mo_ta, giay)
        return kq

    def dinh_tuyen_buoc():
        dm_ = dm or danh_muc_dax(pbi)
        if nut in CAU_HOI_NUT:
            return QuyetDinh(nut, {}, "nut", "nút bấm"), dm_
        return dinh_tuyen(cau_hoi, dm_, llm=llm if dung_llm_dinh_tuyen else None,
                          replay_only=replay_only, ngu_canh=ngu_canh), dm_

    if nut in CAU_HOI_NUT:
        cau_hoi = cau_hoi or CAU_HOI_NUT[nut]
    qd, dm = chay_buoc("dinh_tuyen", dinh_tuyen_buoc,
                       lambda r: f"{r[0].intent} ({r[0].nguon})" + (f", tham số {r[0].params}" if r[0].params else ""))
    if qd.intent == "ngoai_pham_vi" or qd.hoi_lai:
        kq = _tu_choi(cau_hoi, qd)
        kq.buoc = buoc
        return kq
    ng = nguong or nguong_powerbi()
    ma = {"tom_tat": "T1", "giai_thich": "T8"}.get(qd.intent, qd.intent)
    kw = dict(qd.params)
    if ma in ("T3", "T7"):
        kw["dm"] = dm

    def truy_van():
        return MAU_DAX[ma](pbi, ng, **kw)

    try:
        mau = chay_buoc("truy_van", truy_van,
                        lambda m: f"{len(m.sql)} truy vấn {m.ngon_ngu}, {len(m.facts)} facts ({sum(f['kind'] == 'insight' for f in m.facts)} nhận xét do code tính)")
    except ThamSoKhongHopLe as e:
        kq = _tu_choi(cau_hoi, QuyetDinh("ngoai_pham_vi", {}, qd.nguon, str(e), f"Tham số không hợp lệ: {e}"))
        kq.buoc = buoc
        return kq
    kq = KetQuaXuLy(cau_hoi, qd, mau=mau, facts=mau.facts, sql=mau.sql, buoc=buoc)
    ten_prompt = {"tom_tat": "tom_tat", "giai_thich": "giai_thich", "T10": "khai_pha"}.get(qd.intent, "hoi_dap")
    try:
        ct, kq_llm = chay_buoc("viet", lambda: tao_cau_tra_loi(llm, ten_prompt, mau.facts, cau_hoi=cau_hoi, replay_only=replay_only),
                               lambda r: ("lấy từ bộ nhớ đệm" if r[1].tu_cache else f"gọi {r[1].model}"))
        kq.cau_tra_loi, kq.kq_llm = ct, kq_llm
        kq.kiem_tra = chay_buoc("kiem_chung", lambda: verify.kiem_tra(ct, mau.facts),
                                lambda k: f"{k.thong_ke()['so_cau']} câu, {'đạt' if k.dat else 'có điểm cần xem lại'}")
    except (LoiLLM, LoiDinhDang) as e:
        kq.loi = f"{type(e).__name__}: {e}"
    return kq
