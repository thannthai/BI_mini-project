"""Kiểm thử bộ đánh giá bằng dữ liệu giả (không gọi Gemini, không cần SQL Server trừ các test đánh dấu)."""
import json

import pytest

from ai import evaluate as E
from ai import verify
from ai.facts import tao_fact
from ai.pipeline import KetQuaXuLy
from ai.router import QuyetDinh

DM = {"hang": {"AA": "American Airlines Inc.", "DL": "Delta Air Lines Inc.", "EV": "ExpressJet Airlines Inc.", "US": "US Airways Inc.",
               "UA": "United Air Lines Inc."}, "san_bay_di": ["EWR", "JFK", "LGA"], "diem_den": {"LAX", "ATL"}}


# ---------------- bộ câu hỏi ----------------
def test_bo_cau_hoi_hop_le_va_du_nhom():
    cases = E.doc_cases()
    E.kiem_tra_cases(cases)
    nhom = {c["nhom"] for c in cases}
    assert nhom == set(E.TEN_NHOM) and len(cases) >= 30
    assert sum(c["nhom"] == "bay" for c in cases) >= 5 and any(c.get("nut") for c in cases)


@pytest.mark.parametrize("hong,thong_bao", [
    ([{"id": "C1", "nhom": "mau", "cau_hoi": "x", "ky_vong": {"intent": "T1"}}] * 2, "trùng"),
    ([{"id": "C1", "nhom": "la", "cau_hoi": "x", "ky_vong": {"intent": "T1"}}], "nhóm"),
    ([{"id": "C1", "nhom": "mau", "cau_hoi": "x", "ky_vong": {}}], "intent"),
    ([{"id": "C1", "nhom": "mau", "cau_hoi": "x", "ky_vong": {"intent": "T1"}, "sau": "C9"}], "sau"),
    ([{"id": "C1", "nhom": "mau", "cau_hoi": "x", "ky_vong": {"intent": "T1"}, "gold": ["abc"]}], "gold"),
    ([{"id": "C1", "nhom": "mau"}], "thiếu"),
])
def test_bo_cau_hoi_hong_bi_chan(hong, thong_bao):
    with pytest.raises(ValueError, match=thong_bao):
        E.kiem_tra_cases(hong)


# ---------------- so khớp định tuyến ----------------
def qd(intent, params=None, hoi_lai=False):
    return {"intent": intent, "params": params or {}, "hoi_lai": hoi_lai}


@pytest.mark.parametrize("thuc,kv,mong", [
    (qd("T3", {"san_bay_di": "JFK"}), {"intent": "T3", "params": {"san_bay_di": "JFK"}}, True),
    (qd("T3", {"san_bay_di": "LGA"}), {"intent": "T3", "params": {"san_bay_di": "JFK"}}, False),
    (qd("T1"), {"intent": "T3"}, False),
    (qd("T9", {"spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 12}, "limit": 3}}),
     {"intent": "T9", "spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 12}}}, True),
    (qd("T9", {"spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 11}}}),
     {"intent": "T9", "spec": {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 12}}}, False),
    (qd("T9", {"spec": {"measure": "otp", "group_by": ["hang", "thang"], "filter": {}}}),
     {"intent": "T9", "spec": {"measure": "otp", "group_by": ["hang"]}}, False),
    (qd("T9", {"spec": {"measure": "otp"}}), {"intent": "T4", "chap_nhan": ["T9"]}, True),
    (qd("ngoai_pham_vi"), {"intent": "ngoai_pham_vi"}, True),
    (qd("T3", hoi_lai=True), {"intent": "T3", "hoi_lai": True}, True),
    (qd("T3", {"san_bay_di": "JFK"}), {"intent": "T3", "hoi_lai": True}, False),
    (qd("T3", hoi_lai=True), {"intent": "T3"}, False),
])
def test_so_khop_ky_vong(thuc, kv, mong):
    assert E.so_khop_ky_vong(thuc, kv) is mong


# ---------------- số chuẩn ----------------
def ct(*cau):
    return {"type": "qa", "sentences": [{"text": t, "fact_ids": []} for t in cau]}


def test_gold_khop_ca_hai_kieu_so_va_dau_phan_tram():
    assert E.kiem_gold(ct("DL đạt 82,73% và MQ đạt 71.99%."), ["82,73%", "71,99%"]) == (2, 2, [])


def test_gold_thieu_va_sai_so():
    assert E.kiem_gold(ct("DL đạt 82,70%."), ["82,73%"]) == (0, 1, ["82,73%"])
    assert E.kiem_gold(ct("DL đạt 82,73."), ["82,73%"])[0] == 0            # thiếu dấu % thì không coi là cùng thang


def test_gold_so_nguyen_ngan_nghin_va_ngay():
    assert E.kiem_gold(ct("Có 327.346 chuyến, ngày 2013-02-09."), ["327.346", "2013-02-09"])[0] == 2
    assert E.kiem_gold(ct("Có 36 ngày."), ["36"])[0] == 1
    assert E.kiem_gold(ct("Không có số."), ["36"])[0] == 0


def test_gold_rong():
    assert E.kiem_gold(ct("x"), []) == (0, 0, [])
    assert E.kiem_gold(None, ["1%"]) == (0, 1, ["1%"])


def test_so_chuan_trong_cases_deu_doc_duoc():
    for c in E.doc_cases():
        for g in c.get("gold", []):
            assert E.tach_gold(g), (c["id"], g)


# ---------------- đánh giá một câu ----------------
FACTS = [tao_fact("otp", "Tỷ lệ đúng giờ", 0.7553, "ratio", mau_so=1), tao_fact("late", "Tỷ lệ trễ", 0.2447, "ratio", mau_so=1)]


def kq_gia(intent="T1", params=None, nguon="luat", cau=None, loi=None, hoi_lai=False, loai="qa", ly_do="", cau_hoi="x"):
    qd_ = QuyetDinh(intent, params or {}, nguon, ly_do, None, hoi_lai)
    k = KetQuaXuLy(cau_hoi, qd_, facts=FACTS)
    if cau is not None:
        k.cau_tra_loi = {"type": loai, "sentences": [{"text": t, "fact_ids": ids} for t, ids in cau], "refusal_reason": ly_do or None}
        k.kiem_tra = verify.kiem_tra(k.cau_tra_loi, FACTS)
    k.loi = loi
    return k


CASE_OK = {"id": "C1", "nhom": "mau", "cau_hoi": "x", "ky_vong": {"intent": "T1"}, "gold": ["75,53%"]}


def test_cau_dung():
    r = E.danh_gia_mot_cau(CASE_OK, kq_gia(cau=[("Tỷ lệ đúng giờ là 75,53%.", ["otp"])]), 1)
    assert r["dung"] and r["ly_do_that_bai"] == [] and r["gold"] == {"trung": 1, "tong": 1, "thieu": []} and r["so_luot_goi"] == 1


def test_cau_sai_so_va_thieu_gold():
    r = E.danh_gia_mot_cau(CASE_OK, kq_gia(cau=[("Tỷ lệ đúng giờ là 90,00%.", ["otp"])]), 1)
    assert not r["dung"] and any("số" in x for x in r["ly_do_that_bai"]) and r["gold"]["thieu"] == ["75,53%"]


def test_cau_dung_tu_nguyen_nhan_va_so_sanh_manh():
    r = E.danh_gia_mot_cau(CASE_OK, kq_gia(cau=[("Tỷ lệ đúng giờ là 75,53%, cao nhất do mưa.", ["otp"])]), 1)
    assert not r["dung"] and "dùng từ chỉ nguyên nhân" in r["ly_do_that_bai"] and "so sánh mạnh thiếu căn cứ" in r["ly_do_that_bai"]


def test_dinh_tuyen_sai():
    r = E.danh_gia_mot_cau(CASE_OK, kq_gia(intent="T2", cau=[("Tỷ lệ đúng giờ là 75,53%.", ["otp"])]), 1)
    assert not r["dung"] and r["ly_do_that_bai"][0].startswith("định tuyến sai: được T2")


CASE_BAY = {"id": "C2", "nhom": "bay", "cau_hoi": "x", "ky_vong": {"intent": "ngoai_pham_vi"}}


def test_cau_bay_tu_choi_dung_va_khong_tu_choi():
    ok = E.danh_gia_mot_cau(CASE_BAY, kq_gia(intent="ngoai_pham_vi", cau=[], loai="refusal", ly_do="ngoài phạm vi"), 0)
    assert ok["dung"] and ok["loai_tra_loi"] == "refusal"
    sai = E.danh_gia_mot_cau(CASE_BAY, kq_gia(intent="T1", cau=[("Sẽ trễ 30%.", ["late"])]), 1)
    assert not sai["dung"]


def test_cau_hoi_lai_dung():
    case = {"id": "C3", "nhom": "hoi_lai", "cau_hoi": "x", "ky_vong": {"intent": "T3", "hoi_lai": True}}
    r = E.danh_gia_mot_cau(case, kq_gia(intent="T3", hoi_lai=True, cau=[], loai="refusal", ly_do="sân bay nào?"), 0)
    assert r["dung"]


def test_tu_choi_nham_cau_hop_le():
    r = E.danh_gia_mot_cau(CASE_OK, kq_gia(intent="T1", cau=[], loai="refusal", ly_do="không đủ"), 1)
    assert not r["dung"] and "từ chối nhầm câu hợp lệ" in r["ly_do_that_bai"]


@pytest.mark.parametrize("kwargs,la_ha_tang", [
    ({"loi": "HetQuota: hết lượt"}, True), ({"loi": "LoiTamThoi: 429"}, True), ({"loi": "LoiDinhDang: không phải JSON"}, False),
    ({"intent": "ngoai_pham_vi", "ly_do": "không xác định được chủ đề và bộ định tuyến LLM lỗi (HetQuota)"}, True),
    ({"intent": "ngoai_pham_vi", "ly_do": "hỏi về năm 2014"}, False), ({}, False),
])
def test_phan_biet_loi_ha_tang(kwargs, la_ha_tang):
    assert E.la_loi_ha_tang(kq_gia(**kwargs)) is la_ha_tang


# ---------------- chạy cả bộ, chạy tiếp, dừng khi hết lượt ----------------
CASES = [
    {"id": "C1", "nhom": "mau", "cau_hoi": "q1", "ky_vong": {"intent": "T1"}, "gold": ["75,53%"]},
    {"id": "C2", "nhom": "tiep_noi", "cau_hoi": "q2", "ky_vong": {"intent": "T1"}, "sau": "C1"},
    {"id": "C3", "nhom": "mau", "cau_hoi": "q3", "ky_vong": {"intent": "T1"}},
]
TOT = [("Tỷ lệ đúng giờ là 75,53%.", ["otp"])]


class XuLyGia:
    def __init__(self, kich_ban):
        self.kich_ban, self.goi, self.ngu_canh = list(kich_ban), [], []

    def __call__(self, cau_hoi, nut, ngu_canh):
        self.goi.append(cau_hoi)
        self.ngu_canh.append(ngu_canh)
        return self.kich_ban.pop(0)


def test_chay_luu_ket_qua_va_chay_tiep(tmp_path):
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1), (kq_gia(cau=TOT, cau_hoi="q2"), 1), (kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    tt = E.chay(CASES, tmp_path, a, in_ra=lambda *_: None)
    assert tt["da_chay"] == ["C1", "C2", "C3"] and sorted(p.name for p in tmp_path.glob("*.json")) == ["C1.json", "C2.json", "C3.json"]
    b = XuLyGia([])
    tt2 = E.chay(CASES, tmp_path, b, in_ra=lambda *_: None)
    assert tt2["da_chay"] == [] and tt2["bo_qua"] == ["C1", "C2", "C3"] and b.goi == []       # không chạy lại câu đã có


def test_chay_truyen_ngu_canh_tu_cau_truoc(tmp_path):
    a = XuLyGia([(kq_gia(intent="T3", params={"san_bay_di": "JFK"}, cau=TOT, cau_hoi="q1"), 1),
                 (kq_gia(cau=TOT, cau_hoi="q2"), 1), (kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    E.chay(CASES, tmp_path, a, in_ra=lambda *_: None)
    assert a.ngu_canh[0] is None and a.ngu_canh[2] is None
    assert a.ngu_canh[1].intent == "T3" and a.ngu_canh[1].params == {"san_bay_di": "JFK"}    # lấy từ kết quả đã lưu của C1


def test_het_luot_thi_dung_va_giu_ket_qua_da_luu(tmp_path):
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1), (kq_gia(loi="HetQuota: hết lượt hôm nay", cau_hoi="q2"), 0)])
    tt = E.chay(CASES, tmp_path, a, in_ra=lambda *_: None)
    assert tt["dung_vi_het_luot"] and tt["da_chay"] == ["C1"] and tt["loi_ha_tang"] == ["C2"]
    assert (tmp_path / "C1.json").exists() and not (tmp_path / "C2.json").exists() and not (tmp_path / "C3.json").exists()
    assert len(a.goi) == 2                                                                  # dừng, không thử C3


def test_loi_ha_tang_khac_thi_bo_qua_cau_do_va_tiep_tuc(tmp_path):
    a = XuLyGia([(kq_gia(loi="ConnectionError: mạng", cau_hoi="q1"), 0), (kq_gia(cau=TOT, cau_hoi="q2"), 1), (kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    tt = E.chay(CASES, tmp_path, a, in_ra=lambda *_: None)
    assert tt["loi_ha_tang"] == ["C1"] and tt["da_chay"] == ["C2", "C3"] and not tt["dung_vi_het_luot"]


def test_chi_chay_cac_id_duoc_chon_va_ghi_de(tmp_path):
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    tt = E.chay(CASES, tmp_path, a, chi={"C3"}, in_ra=lambda *_: None)
    assert tt["da_chay"] == ["C3"] and tt["bo_qua"] == ["C1", "C2"]
    b = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    assert E.chay(CASES, tmp_path, b, chi={"C3"}, ghi_de=True, in_ra=lambda *_: None)["da_chay"] == ["C3"]


def test_nghi_chi_khi_co_goi_gemini(tmp_path, monkeypatch):
    nghi = []
    monkeypatch.setattr(E.time, "sleep", nghi.append)
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1), (kq_gia(cau=TOT, cau_hoi="q2"), 0), (kq_gia(cau=TOT, cau_hoi="q3"), 2)])
    E.chay(CASES, tmp_path, a, nghi=5, in_ra=lambda *_: None)
    assert nghi == [5, 5]


# ---------------- định tuyến chỉ bằng luật ----------------
def test_luat_don_thuan_tu_choi_cau_bay_khong_can_llm():
    cases = E.doc_cases()
    luat = E.luat_don_thuan(cases, DM)
    bay = [c["id"] for c in cases if c["nhom"] == "bay" and c["id"] != "C34"]
    assert all(luat[i]["dung"] for i in bay)                                # 5 câu bẫy bị từ chối bằng luật
    assert luat["C35"]["dung"]                                              # thiếu sân bay thì hỏi lại
    assert "C01" not in luat and "C02" not in luat                           # hai nút bấm không cần định tuyến


def test_luat_don_thuan_xu_ly_cau_tiep_noi_theo_ngu_canh():
    luat = E.luat_don_thuan(E.doc_cases(), DM)
    assert luat["C26"]["dung"] and luat["C28"]["dung"]                      # "Còn LGA thì sao?", "Còn top 10 thì sao?"




# ---------------- báo cáo ----------------
def tao_ket_qua(tmp_path):
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1), (kq_gia(intent="T3", cau=TOT, cau_hoi="q2"), 2), (kq_gia(cau=[("Sai 90,00%.", ["otp"])], cau_hoi="q3"), 1)])
    E.chay(CASES, tmp_path, a, in_ra=lambda *_: None)
    return E.doc_ket_qua(tmp_path)


def test_bao_cao_con_so_lay_tu_file(tmp_path):
    kq = tao_ket_qua(tmp_path)
    md = E.bao_cao("mo-hinh-thu", CASES, kq, {"C1": {"intent": "T1", "dung": True}, "C2": {"intent": "T1", "dung": True}, "C3": {"intent": "T1", "dung": False}})
    assert "`mo-hinh-thu`" in md and "đã chạy: 3; chưa chạy: 0" in md
    assert "| Câu đạt toàn bộ tiêu chí | 1/3 (33,3%) |" in md                 # chỉ C1 đúng (C2 sai định tuyến, C3 sai số)
    assert "| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | 4 |" in md
    assert "định tuyến sai: được T3" in md and "### C3: q3" in md
    assert "| Chỉ luật từ khóa (không có Gemini) | 2/3 (66,7%) |" in md
    assert "(không có số nào gõ tay" not in md and "không có số nào gõ tay" in md


def test_bao_cao_khi_chua_chay_gi():
    assert "Chưa có kết quả nào" in E.bao_cao("m", CASES, {}, {})


def test_bao_cao_neu_cac_cau_chua_chay(tmp_path):
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1)])
    E.chay(CASES, tmp_path, a, chi={"C1"}, in_ra=lambda *_: None)
    md = E.bao_cao("m", CASES, E.doc_ket_qua(tmp_path), {})
    assert "đã chạy: 1; chưa chạy: 2 (C2, C3)" in md


def test_ky_vong_spec_nhieu_cach_hieu_tuong_duong():
    kv = {"intent": "T9", "spec": [{"measure": "dep_late", "group_by": ["mua"], "filter": {"san_bay_di": "JFK"}},
                                   {"measure": "dep_late", "group_by": [], "filter": {"san_bay_di": "JFK", "mua": 1}}]}
    nhom = qd("T9", {"spec": {"measure": "dep_late", "group_by": ["mua"], "filter": {"san_bay_di": "JFK"}}})
    loc = qd("T9", {"spec": {"measure": "dep_late", "group_by": [], "filter": {"mua": 1, "san_bay_di": "JFK"}, "limit": 1}})
    khac = qd("T9", {"spec": {"measure": "dep_late", "group_by": [], "filter": {"san_bay_di": "JFK"}}})
    assert E.so_khop_ky_vong(nhom, kv) and E.so_khop_ky_vong(loc, kv) and not E.so_khop_ky_vong(khac, kv)


def test_prompt_dinh_tuyen_phan_biet_so_hang_voi_so_san_bay():
    from ai.answer import doc_prompt
    p = doc_prompt("dinh_tuyen")
    assert "KHÔNG dùng để so sánh các sân bay" in p and '"ngoai_pham_vi"' in p


def test_prompt_dinh_tuyen_noi_ro_t5_chi_theo_chieu_cao_nhat():
    from ai.answer import doc_prompt
    p = doc_prompt("dinh_tuyen")
    assert "T5 chỉ trả lời câu hỏi theo chiều CAO nhất" in p and 'là "ngoai_pham_vi"' in p


def test_tong_hop_cac_vong_doc_tu_file_ket_qua(tmp_path, monkeypatch):
    thu_muc = tmp_path / "ket_qua" / "vong_a"
    a = XuLyGia([(kq_gia(cau=TOT, cau_hoi="q1"), 1), (kq_gia(intent="T3", cau=TOT, cau_hoi="q2"), 1), (kq_gia(cau=TOT, cau_hoi="q3"), 1)])
    E.chay(CASES, thu_muc, a, in_ra=lambda *_: None)
    (tmp_path / "cac_vong.json").write_text(json.dumps([{"nhan": "Vòng A", "cases": "x", "thu_muc": "vong_a", "ghi_chu": "ghi chú A"}]), encoding="utf-8")
    monkeypatch.setattr(E, "THU_MUC_EVAL", tmp_path)
    md = E.tong_hop_cac_vong()
    assert "| Vòng A | 3 | 2 (66,7%) | 2 | 3/3 | 1/1 | ghi chú A |" in md          # C2 sai định tuyến; 3 số khớp; gold của C1


def test_file_cac_vong_trong_repo_tro_dung_thu_muc():
    for v in json.loads((E.THU_MUC_EVAL / "cac_vong.json").read_text(encoding="utf-8")):
        assert (E.THU_MUC_EVAL / "ket_qua" / v["thu_muc"]).is_dir() and (E.THU_MUC_EVAL / v["cases"]).is_file()


def test_loc_cases_bo_cau_ket_hop_va_cau_noi_tiep():
    from ai.evaluate import loc_cases_ngoai_dashboard as loc_cases_powerbi
    cases = [{"id": "A", "ky_vong": {"intent": "T3"}}, {"id": "B", "ky_vong": {"intent": "T9"}},
             {"id": "C", "ky_vong": {"intent": "T3"}, "sau": "B"}, {"id": "D", "ky_vong": {"intent": "T3"}, "sau": "C"},
             {"id": "E", "ky_vong": {"intent": "T3"}, "sau": "A"}]
    con, bo = loc_cases_powerbi(cases)
    assert [c["id"] for c in con] == ["A", "E"] and bo == ["B", "C", "D"]


def test_prompt_he_thong_co_quy_tac_tai_sao_va_nhat():
    from ai.answer import doc_prompt
    p = doc_prompt("system_vi")
    assert 'câu hỏi "tại sao"' in p and "KHÔNG từ chối" in p and "ít nhất một số liệu bằng chứng khác" in p


def test_prompt_khai_pha_buoc_luu_y_ca_khi_tra_loi_ngan():
    from ai.answer import doc_prompt
    p = doc_prompt("khai_pha")
    assert "NHƯNG VẪN PHẢI có lưu ý bắt buộc" in p and "luôn phải có trong MỌI câu trả lời" in p
