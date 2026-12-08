"""Kiểm thử llm.py bằng backend giả: không gọi mạng, không tốn quota."""
import json

import pytest

from ai.config import Config
from ai.llm import LLM, HetQuota, KhongCoTrongCache, LoiLLM, LoiTamThoi, QuaThoiGian


class Gia:
    """Backend giả: ghi lại các lần gọi; có thể ném lỗi theo kịch bản."""

    def __init__(self, kich_ban=None):
        self.goi = []
        self.kich_ban = list(kich_ban or [])

    def __call__(self, model, system, prompt, schema):
        self.goi.append(model)
        if self.kich_ban:
            sk = self.kich_ban.pop(0)
            if isinstance(sk, Exception):
                raise sk
        return '{"ok": true}', {"vao": 10, "ra": 5}


def tao(tmp_path, backend, **kw):
    cfg = Config(gemini_api_key="khoa-gia", llm_model="chinh", llm_fallback_model="phu")
    return LLM(cfg, backend=backend, thu_muc_cache=tmp_path, cho=lambda s: None, **kw)


def test_cache_trung_khong_goi_lan_hai(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    a = llm.generate(system="s", prompt="p")
    c = llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh"] and not a.tu_cache and c.tu_cache and c.van_ban == a.van_ban


def test_cache_khac_khi_doi_prompt(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    llm.generate(system="s", prompt="p1"); llm.generate(system="s", prompt="p2")
    assert b.goi == ["chinh", "chinh"]


def test_bo_cache_thi_goi_lai(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    llm.generate(system="s", prompt="p"); llm.generate(system="s", prompt="p", dung_cache=False)
    assert len(b.goi) == 2


def test_thu_lai_khi_429_roi_thanh_cong(tmp_path):
    b = Gia([LoiTamThoi(429), LoiTamThoi(503)]); llm = tao(tmp_path, b)
    kq = llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh"] * 3 and kq.model == "chinh"


def test_cho_tang_dan(tmp_path):
    cho = []
    cfg = Config(gemini_api_key="k", llm_model="chinh", llm_fallback_model="phu")
    llm = LLM(cfg, backend=Gia([LoiTamThoi(429)] * 3), thu_muc_cache=tmp_path, cho=cho.append)
    llm.generate(system="s", prompt="p")
    assert cho == sorted(cho) and len(cho) == 3 and cho[0] < cho[-1]


def test_het_lan_thu_lai_chuyen_du_phong(tmp_path):
    b = Gia([LoiTamThoi(429)] * 4); llm = tao(tmp_path, b)  # 1 lần đầu + 3 lần thử lại đều lỗi
    kq = llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh"] * 4 + ["phu"] and kq.model == "phu"


def test_loi_khong_thu_lai_duoc_noi_len(tmp_path):
    b = Gia([LoiLLM("400 sai tham số")]); llm = tao(tmp_path, b)
    with pytest.raises(LoiLLM):
        llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh"]


def test_dem_quota_theo_ngay_va_chuyen_model(tmp_path):
    b = Gia(); llm = tao(tmp_path, b, gioi_han_ngay=2)
    for i in range(3):
        llm.generate(system="s", prompt=f"p{i}")
    assert b.goi == ["chinh", "chinh", "phu"]
    assert llm.so_lan_hom_nay("chinh") == 2 and llm.so_lan_hom_nay("phu") == 1


def test_het_quota_ca_hai(tmp_path):
    b = Gia(); llm = tao(tmp_path, b, gioi_han_ngay=1)
    llm.generate(system="s", prompt="p1"); llm.generate(system="s", prompt="p2")
    with pytest.raises(HetQuota):
        llm.generate(system="s", prompt="p3")


def test_cache_khong_tinh_vao_quota(tmp_path):
    b = Gia(); llm = tao(tmp_path, b, gioi_han_ngay=1)
    llm.generate(system="s", prompt="p")
    for _ in range(5):
        llm.generate(system="s", prompt="p")
    assert llm.so_lan_hom_nay("chinh") == 1


def test_quota_dat_lai_vao_ngay_moi(tmp_path):
    ngay = {"d": __import__("datetime").date(2026, 11, 16)}
    cfg = Config(gemini_api_key="k", llm_model="chinh", llm_fallback_model="")
    llm = LLM(cfg, backend=Gia(), thu_muc_cache=tmp_path, gioi_han_ngay=1, cho=lambda s: None, hom_nay=lambda: ngay["d"])
    llm.generate(system="s", prompt="p1")
    with pytest.raises(HetQuota):
        llm.generate(system="s", prompt="p2")
    ngay["d"] = __import__("datetime").date(2026, 11, 17)
    llm.generate(system="s", prompt="p2")  # ngày mới: có lượt lại


def test_phat_lai_chi_doc_cache(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    with pytest.raises(KhongCoTrongCache):
        llm.generate(system="s", prompt="p", replay_only=True)
    llm.generate(system="s", prompt="p")
    kq = llm.generate(system="s", prompt="p", replay_only=True)
    assert kq.tu_cache and len(b.goi) == 1


def test_khong_luu_khoa_api_vao_cache(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    llm.generate(system="s", prompt="p")
    noi_dung = "".join(p.read_text(encoding="utf-8") for p in tmp_path.iterdir())
    assert "khoa-gia" not in noi_dung
    assert json.loads((tmp_path / "usage.json").read_text(encoding="utf-8"))


def test_nhieu_model_du_phong_theo_thu_tu(tmp_path):
    cfg = Config(gemini_api_key="k", llm_model="chinh", llm_fallback_model="phu1, phu2")
    assert cfg.cac_model == ["chinh", "phu1", "phu2"]
    b = Gia([LoiTamThoi(429)] * 4 + [LoiTamThoi(503)] * 4)   # chính và phụ 1 đều lỗi hết lần thử
    llm = LLM(cfg, backend=b, thu_muc_cache=tmp_path, cho=lambda s: None)
    kq = llm.generate(system="s", prompt="p")
    assert kq.model == "phu2" and b.goi == ["chinh"] * 4 + ["phu1"] * 4 + ["phu2"]


def test_cac_model_loai_trung_va_rong():
    assert Config(llm_model="a", llm_fallback_model="a, b,, b").cac_model == ["a", "b"]
    assert Config(llm_model="a", llm_fallback_model="").cac_model == ["a"]


def test_model_khong_con_ton_tai_thi_bo_qua_va_thu_model_ke_tiep(tmp_path):
    from ai.llm import ModelKhongDung
    cfg = Config(gemini_api_key="k", llm_model="chinh", llm_fallback_model="cu, moi")
    b = Gia([ModelKhongDung("chinh: 404"), ModelKhongDung("cu: 404")])
    llm = LLM(cfg, backend=b, thu_muc_cache=tmp_path, cho=lambda s: None)
    kq = llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh", "cu", "moi"] and kq.model == "moi"        # 404 không bị thử lại, đi thẳng sang model sau


def test_tat_ca_model_deu_404_thi_bao_loi_ro(tmp_path):
    from ai.llm import ModelKhongDung
    cfg = Config(gemini_api_key="k", llm_model="a", llm_fallback_model="b")
    llm = LLM(cfg, backend=Gia([ModelKhongDung("a: 404"), ModelKhongDung("b: 404")]), thu_muc_cache=tmp_path, cho=lambda s: None)
    with pytest.raises(LoiLLM, match="Tất cả model đều lỗi"):
        llm.generate(system="s", prompt="p")


def test_gioi_han_theo_model(tmp_path):
    llm = tao(tmp_path, Gia())
    assert llm.gioi_han_cua("gemini-2.5-flash") == 20  # model đã biết chắc giới hạn
    assert llm.gioi_han_cua("gemini-3.5-flash-lite") is None  # model khác: không chặn cục bộ
    assert tao(tmp_path, Gia(), gioi_han_ngay=7).gioi_han_cua("bat-ky") == 7


def test_model_khong_gioi_han_khong_bi_chan(tmp_path):
    b = Gia(); llm = tao(tmp_path, b)
    for i in range(25):
        llm.generate(system="s", prompt=f"p{i}")
    assert b.goi == ["chinh"] * 25


def test_bao_khi_thu_lai(tmp_path):
    """Gặp lỗi tạm thời thì gọi khi_thu_lai(model, lần, tổng_lần, giây_chờ, mã_lỗi) trước mỗi lần chờ; không lỗi thì không gọi."""
    bao = []
    llm = tao(tmp_path, Gia([LoiTamThoi(429), LoiTamThoi(503)]))
    llm.khi_thu_lai = lambda *a: bao.append(a)
    llm.generate(system="s", prompt="p")
    assert bao == [("chinh", 1, 3, 4, 429), ("chinh", 2, 3, 8, 503)]
    bao.clear()
    llm.generate(system="s", prompt="p2")
    assert bao == []


def test_qua_thoi_gian_chuyen_ngay_model_du_phong_khong_thu_lai(tmp_path):
    """Quá thời gian chờ thì không thử lại cùng model (mỗi lần thử lại là thêm một lần chờ dài), chuyển ngay sang model dự phòng."""
    b = Gia([QuaThoiGian("chinh: không trả lời sau 30 giây")]); llm = tao(tmp_path, b)
    kq = llm.generate(system="s", prompt="p")
    assert b.goi == ["chinh", "phu"] and kq.model == "phu"


def test_thong_bao_loi_cuoi_neu_ly_do_tung_model(tmp_path):
    from ai.llm import ModelKhongDung
    b = Gia([QuaThoiGian("chinh: không trả lời sau 30 giây"), ModelKhongDung("phu: 404 no longer available")]); llm = tao(tmp_path, b)
    with pytest.raises(LoiLLM) as e:
        llm.generate(system="s", prompt="p")
    t = str(e.value)
    assert t.startswith("Tất cả model đều lỗi") and "chinh: " in t and "không trả lời" in t and "phu: " in t and "404" in t


def test_timeout_that_cua_backend_gemini_duoc_nhan_dang():
    """Backend thật với thời gian chờ cực ngắn: lỗi quá thời gian của SDK (httpx) phải thành QuaThoiGian, không phải lỗi lạ.
    Khóa giả và chờ 1 mili giây nên không thể gọi tới Gemini thật, không tốn lượt."""
    from ai.llm import tao_backend_gemini
    cfg = Config(gemini_api_key="khoa-gia", llm_model="gemini-3.5-flash-lite", llm_timeout_giay=0.001)
    with pytest.raises(QuaThoiGian, match="không trả lời sau"):
        tao_backend_gemini(cfg)("gemini-3.5-flash-lite", "s", "p", None)
