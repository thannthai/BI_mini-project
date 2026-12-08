"""Luồng đầy đủ với nguồn Power BI: Gemini giả (không tốn quota), Power BI thật (tự bỏ qua nếu chưa `az login`)."""
import json
import shutil

import pytest

from ai.config import Config, nap_cau_hinh
from ai.llm import LLM
from ai.pipeline import xu_ly
from ai.powerbi import LoiPowerBI, LoiToken, PowerBI

DS = "b85123da-a390-447f-a5f6-afe16153a0b7"
TOT = ('{"type":"summary","sentences":[{"text":"Tỷ lệ đúng giờ cả năm là 75,53% trên 327.346 chuyến có dữ liệu đến.",'
       '"fact_ids":["otp_year","n_arr"]}]}')


class Gia:
    def __init__(self, tra_ve=None):
        self.tra_ve, self.goi = tra_ve, []

    def __call__(self, model, system, prompt, schema):
        self.goi.append(prompt[:20])
        return self.tra_ve, {}


def llm_gia(tmp_path, backend):
    return LLM(Config(gemini_api_key="k", llm_model="m"), backend=backend, thu_muc_cache=tmp_path, cho=lambda s: None)


def pbi_loi(ma, noi_dung="{}"):
    cfg = nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS})
    return PowerBI(cfg, lay_token_fn=lambda: ("t", 1e12), post=lambda *a, **k: (ma, {}, noi_dung), ngu=lambda s: None)


def test_loi_power_bi_khong_nem_ra_va_khong_goi_gemini(tmp_path):
    b = Gia(TOT)
    kq = xu_ly("", pbi=pbi_loi(403, json.dumps({"error": {"message": "thiếu quyền"}})), llm=llm_gia(tmp_path, b), nut="tom_tat")
    assert kq.cau_tra_loi is None and kq.loi.startswith("LoiPowerBI") and "Build" in kq.loi and b.goi == []


def test_token_loi_cung_duoc_bat(tmp_path):
    def khong_token():
        raise LoiToken("chưa đăng nhập")
    pbi = PowerBI(nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS}), lay_token_fn=khong_token)
    kq = xu_ly("", pbi=pbi, llm=llm_gia(tmp_path, Gia(TOT)), nut="tom_tat")
    assert kq.loi.startswith("LoiPowerBI") and "chưa đăng nhập" in kq.loi


@pytest.fixture(scope="module")
def pbi():
    if shutil.which("az") is None:
        pytest.skip("chưa cài Azure CLI")
    p = PowerBI(nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS}))
    try:
        p.query('EVALUATE ROW("a", 1)')
    except (LoiToken, LoiPowerBI) as e:
        pytest.skip(f"không gọi được Power BI: {e}")
    return p


def test_nut_tom_tat_dung_so_that(pbi, tmp_path):
    kq = xu_ly("", pbi=pbi, llm=llm_gia(tmp_path, Gia(TOT)), nut="tom_tat")
    assert kq.loi is None and kq.kiem_tra.dat and kq.mau.mau_id == "T1"
    assert kq.mau.ngon_ngu == "DAX" and kq.sql[0].startswith("EVALUATE") and kq.mau.nguon_so_lieu["dataset_id"] == DS
    assert any("truy vấn DAX" in b[2] for b in kq.buoc)


def test_nut_giai_thich_dung_t8(pbi, tmp_path):
    tra = ('{"type":"explanation","sentences":[{"text":"Có 36 ngày bất thường trong năm.","fact_ids":["so_ngay_bat_thuong"]}]}')
    kq = xu_ly("", pbi=pbi, llm=llm_gia(tmp_path, Gia(tra)), nut="giai_thich")
    assert kq.loi is None and kq.mau.mau_id == "T8" and kq.kiem_tra.dat


def test_hoi_dap_t3_qua_power_bi(pbi, tmp_path):
    tra = ('{"type":"qa","sentences":[{"text":"Tại JFK, có nhiều hãng được so sánh về tỷ lệ đúng giờ.","fact_ids":["ctx_san_bay"]}]}')
    b = Gia(tra)
    kq = xu_ly("Hãng nào đúng giờ nhất ở JFK?", pbi=pbi, llm=llm_gia(tmp_path, b), dung_llm_dinh_tuyen=False)
    assert kq.quyet_dinh.intent == "T3" and kq.mau.ngon_ngu == "DAX" and kq.loi is None






def test_t10_cau_hoi_data_mining_qua_power_bi(pbi, tmp_path):
    tra = ('{"type":"qa","sentences":['
           '{"text":"Các ngày được chia thành 6 nhóm; nhóm 3 có tỷ lệ trễ cao nhất, đi kèm mức tỷ lệ cao, và kết quả này không dùng để dự báo.",'
           '"fact_ids":["ctx_so_nhom","nhom_tre_cao_nhat"]},'
           '{"text":"Mô hình có thêm thời tiết đạt AUC 0,69, so với 0,5 của cách đoán mò, đi kèm một tập kiểm tra gồm các chuyến cuối năm.",'
           '"fact_ids":["auc_mh3","ctx_auc_doan_mo"]}]}')
    kq = xu_ly("Các ngày trong năm được chia thành những nhóm nào?", pbi=pbi, llm=llm_gia(tmp_path, Gia(tra)), dung_llm_dinh_tuyen=False)
    assert kq.quyet_dinh.intent == "T10" and kq.mau.mau_id == "T10" and kq.mau.ngon_ngu == "DAX" and kq.loi is None
    assert kq.mau.nguon_so_lieu["ghi_chu"] and len(kq.sql) == 3




def test_t10_cau_tra_loi_tu_nhien_qua_kiem_chung(pbi, tmp_path):
    """Câu trả lời đúng số, có nhắc 'dự báo' và 'AUC': phải đạt kiểm chứng (trước đây AUC bị coi là thực thể lạ)."""
    tra = ('{"type":"qa","sentences":['
           '{"text":"Các ngày được chia thành 6 nhóm; kết quả chỉ đi kèm với mức trễ và hủy, không dùng để dự báo.","fact_ids":["ctx_so_nhom","nhom0_tre"]},'
           '{"text":"Mô hình có thêm thời tiết đạt AUC 0,69 so với 0,5 của cách đoán mò, đo trên tập kiểm tra gồm các chuyến cuối năm.",'
           '"fact_ids":["auc_mh3","ctx_auc_doan_mo"]}]}')
    kq = xu_ly("AUC của mô hình phân loại là bao nhiêu?", pbi=pbi, llm=llm_gia(tmp_path, Gia(tra)), dung_llm_dinh_tuyen=False)
    assert kq.loi is None and kq.kiem_tra.dat, kq.kiem_tra.thong_ke()


def test_cau_ket_hop_nhieu_dieu_kien_bi_tu_choi_va_giai_thich(pbi, tmp_path):
    b = Gia(TOT)
    kq = xu_ly("Thứ nào trong tuần có độ trễ trung bình cao nhất?", pbi=pbi, llm=llm_gia(tmp_path, b), dung_llm_dinh_tuyen=False)
    ly_do = kq.cau_tra_loi["refusal_reason"]
    assert kq.cau_tra_loi["type"] == "refusal" and "dashboard Power BI" in ly_do and "Theo tháng" in ly_do and b.goi == []
    assert "Kết hợp nhiều điều kiện" not in ly_do


def test_t10_dung_prompt_rieng_khai_pha(pbi, tmp_path):
    """Câu hỏi data mining phải đi qua prompt `khai_pha` (yêu cầu MÔ TẢ các nhóm), không phải prompt hỏi đáp chung."""
    nhan = []

    class Ghi(Gia):
        def __call__(self, model, system, prompt, schema):
            nhan.append(prompt)
            return super().__call__(model, system, prompt, schema)

    tra = ('{"type":"qa","sentences":[{"text":"Các ngày được chia thành 6 nhóm.","fact_ids":["ctx_so_nhom"]}]}')
    xu_ly("Các ngày trong năm được chia thành những nhóm nào?", pbi=pbi, llm=llm_gia(tmp_path, Ghi(tra)), dung_llm_dinh_tuyen=False)
    assert nhan and "MÔ TẢ từng nhóm là gì, không chỉ đếm" in nhan[0] and "CẢ SÁU NHÓM" in nhan[0] and "kết quả data mining (Q9)" in nhan[0]
