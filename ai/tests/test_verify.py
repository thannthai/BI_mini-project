"""Kiểm thử verify.py bằng văn bản viết tay (không cần mạng, không cần LLM)."""
import pytest

from ai.verify import (DAN_SAI_NGUON, KHONG_CO, KHOP, KHOP_LAM_TRON, NGU_CANH, SAI, LoiCauTruc,
                       kiem_tra, tach_so, tim_nguyen_nhan)


def F(id, value, unit, label="", decimals=None, **kw):
    f = {"id": id, "label": label, "value": value, "unit": unit}
    if decimals is not None:
        f["decimals"] = decimals
    f.update(kw)
    return f


FACTS = [
    F("otp", 0.75534, "ratio", "Tỷ lệ đúng giờ cả năm"),
    F("late", 0.24466, "ratio", "Tỷ lệ trễ cả năm"),
    F("cancel", 0.02451, "ratio", "Tỷ lệ hủy cả năm"),
    F("n_arr", 327346, "count", "Chuyến có dữ liệu đến"),
    F("n_all", 336776, "count", "Tổng chuyến"),
    F("avg", 6.9, "minutes", "Độ trễ đến trung bình", decimals=2),
    F("median", -5, "minutes", "Độ trễ đến trung vị"),
    F("p95", 91, "minutes", "Độ trễ đến P95"),
    F("wind_max", 1048, "count", "Gió lớn nhất"),
    F("ctx_month", 12, "number", "Tháng", kind="context"),
    F("ctx_thr", 20.7, "number", "Ngưỡng gió mạnh", kind="context"),
    F("jfk_aa", 0.81, "ratio", "AA ở JFK", entities=["JFK", "AA"], caveat="chỉ nhóm từ 500 chuyến",
      caveat_keywords=["500"]),
    F("day_a", 0.12, "ratio", "Tỷ lệ hủy ngày 2013-02-08", entities=["2013-02-08"]),
]


def tra_loi(*cau, loai="summary"):
    return {"type": loai, "sentences": [{"text": t, "fact_ids": ids} for t, ids in cau], "refusal_reason": None}


def nhan_cua(text, ids):
    kq = kiem_tra(tra_loi((text, ids)), FACTS)
    return [s.nhan for s in kq.cac_cau[0].cac_so]


# ---- V1: số ----
def test_phan_tram_kieu_viet_khop():
    assert nhan_cua("Tỷ lệ đúng giờ là 75,53%.", ["otp"]) == [KHOP]


def test_phan_tram_kieu_anh_khop():
    assert nhan_cua("Tỷ lệ đúng giờ là 75.53%.", ["otp"]) == [KHOP]


def test_lam_tron_hop_le():
    assert nhan_cua("Khoảng 76% chuyến đúng giờ.", ["otp"]) == [KHOP_LAM_TRON]


def test_lam_tron_mot_chu_so():
    assert nhan_cua("Đúng giờ 75,5%.", ["otp"]) == [KHOP_LAM_TRON]


def test_nham_so_la_sai():
    assert nhan_cua("Tỷ lệ đúng giờ là 78,10%.", ["otp"]) == [SAI]


def test_so_bia_khong_co():
    assert nhan_cua("Tỷ lệ đúng giờ là 99%.", ["otp"]) == [KHONG_CO]


def test_so_dem_ngan_nghin_kieu_viet():
    assert nhan_cua("Có 327.346 chuyến có dữ liệu đến.", ["n_arr"]) == [KHOP]


def test_so_dem_ngan_nghin_kieu_anh():
    assert nhan_cua("Có 327,346 chuyến có dữ liệu đến.", ["n_arr"]) == [KHOP]


def test_so_nghin_khong_nham_thap_phan():
    assert nhan_cua("Gió lớn nhất 1.048 dặm/giờ.", ["wind_max"]) == [KHOP]


def test_phut_thap_phan():
    assert nhan_cua("Trung bình trễ 6,90 phút.", ["avg"]) == [KHOP]
    assert nhan_cua("Trung bình trễ 6.9 phút.", ["avg"]) == [KHOP_LAM_TRON]


def test_so_am_dau_tru_thuong_va_unicode():
    assert nhan_cua("Trung vị là -5 phút.", ["median"]) == [KHOP]
    assert nhan_cua("Trung vị là −5 phút.", ["median"]) == [KHOP]


def test_dau_am_sai_chieu():
    assert nhan_cua("Trung vị là 5 phút.", ["median"]) != [KHOP]


def test_chu_phan_tram():
    assert nhan_cua("Đúng giờ là 75,53 phần trăm.", ["otp"]) == [KHOP]


def test_ti_le_dang_thap_phan():
    assert nhan_cua("Tỷ lệ là 0,7553.", ["otp"]) == [KHOP_LAM_TRON] or nhan_cua("Tỷ lệ là 0,7553.", ["otp"]) == [KHOP]


def test_ten_p95_khong_bi_tach_thanh_so():
    assert nhan_cua("P95 là 91 phút.", ["p95"]) == [KHOP]


def test_nhieu_so_trong_mot_cau():
    nhan = nhan_cua("Đúng giờ 75,53%, trễ 24,47% và hủy 2,45%.", ["otp", "late", "cancel"])
    assert nhan == [KHOP, KHOP, KHOP]


def test_dan_sai_nguon():
    assert nhan_cua("Tỷ lệ trễ là 24,47%.", ["otp"]) == [DAN_SAI_NGUON]


def test_so_ngu_canh_thang_va_nam():
    nhan = nhan_cua("Trong tháng 12 năm 2013 chuyến bay trễ 24,47%.", ["late"])
    assert nhan == [NGU_CANH, NGU_CANH, KHOP]


def test_nguong_thap_phan_la_ngu_canh():
    assert NGU_CANH in nhan_cua("Gió mạnh là từ 20,7 dặm/giờ.", ["late"])


# ---- V2: thực thể ----
def test_ma_hop_le_va_ma_la():
    kq = kiem_tra(tra_loi(("AA ở JFK đúng giờ 81%.", ["jfk_aa"])), FACTS)
    assert kq.cac_cau[0].thuc_the_la == []
    kq = kiem_tra(tra_loi(("DL ở JFK đúng giờ 81%.", ["jfk_aa"])), FACTS)
    assert kq.cac_cau[0].thuc_the_la == ["DL"]


def test_thuat_ngu_khong_bi_coi_la_ma_la():
    kq = kiem_tra(tra_loi(("KPI P95 là 91 phút.", ["p95"])), FACTS)
    assert kq.cac_cau[0].thuc_the_la == []


def test_ngay_hop_le_va_ngay_la():
    ok = kiem_tra(tra_loi(("Ngày 2013-02-08 hủy 12%.", ["day_a"])), FACTS)
    assert ok.cac_cau[0].thuc_the_la == [] and ok.dat
    la = kiem_tra(tra_loi(("Ngày 2013-03-01 hủy 12%.", ["day_a"])), FACTS)
    assert la.cac_cau[0].thuc_the_la == ["2013-03-01"]


# ---- V3: nguyên nhân ----
def test_tu_chi_nguyen_nhan():
    assert tim_nguyen_nhan("Trễ nhiều do mưa.") == ["do"]
    assert tim_nguyen_nhan("Mưa gây ra trễ chuyến.") == ["gây ra"]
    assert tim_nguyen_nhan("Mưa khiến chuyến trễ.") == ["khiến"]


def test_tu_khong_phai_nguyen_nhan():
    assert tim_nguyen_nhan("Do đó và vì vậy, vì thế") == []
    assert tim_nguyen_nhan("Trễ nhiều khi trời mưa, đi kèm gió mạnh.") == []


def test_cau_nguyen_nhan_bi_co():
    kq = kiem_tra(tra_loi(("Trễ 24,47% do mưa.", ["late"])), FACTS)
    assert kq.cac_cau[0].nguyen_nhan == ["do"] and not kq.dat


# ---- V4: caveat ----
def test_thieu_caveat():
    kq = kiem_tra(tra_loi(("AA ở JFK đúng giờ 81%.", ["jfk_aa"])), FACTS)
    assert kq.thieu_caveat == ["jfk_aa"] and not kq.dat


def test_du_caveat():
    kq = kiem_tra(tra_loi(("AA ở JFK đúng giờ 81% (chỉ nhóm từ 500 chuyến).", ["jfk_aa"])), FACTS)
    assert kq.thieu_caveat == [] and kq.dat


# ---- V5: câu có số mà không dẫn fact ----
def test_so_khong_dan_fact():
    kq = kiem_tra(tra_loi(("Đúng giờ là 75,53%.", [])), FACTS)
    assert kq.cac_cau[0].so_khong_dan_fact and not kq.dat


def test_cau_khong_so_khong_dan_fact_ok():
    kq = kiem_tra(tra_loi(("Dữ liệu chỉ có năm 2013.", [])), FACTS)
    assert not kq.cac_cau[0].so_khong_dan_fact


def test_fact_id_khong_ton_tai():
    kq = kiem_tra(tra_loi(("Đúng giờ 75,53%.", ["khong_co_id"])), FACTS)
    assert kq.cac_cau[0].fact_id_khong_ton_tai == ["khong_co_id"] and not kq.dat


# ---- V6: từ chối ----
def test_tu_choi_dung_va_sai():
    tc = {"type": "refusal", "sentences": [], "refusal_reason": "ngoài phạm vi"}
    assert kiem_tra(tc, FACTS, mong_doi_tu_choi=True).tu_choi_dung is True
    kq = kiem_tra(tra_loi(("Năm 2014 sẽ trễ 30%.", ["late"])), FACTS, mong_doi_tu_choi=True)
    assert kq.tu_choi_dung is False and not kq.dat


def test_tra_loi_trong():
    kq = kiem_tra({"type": "summary", "sentences": [], "refusal_reason": None}, FACTS)
    assert kq.cau_trong and not kq.dat


# ---- cấu trúc và thống kê ----
def test_sai_cau_truc():
    with pytest.raises(LoiCauTruc):
        kiem_tra({"sentences": []}, FACTS)
    with pytest.raises(LoiCauTruc):
        kiem_tra({"type": "summary", "sentences": [{"fact_ids": []}]}, FACTS)


def test_thong_ke():
    kq = kiem_tra(tra_loi(("Đúng giờ 75,53%, trễ 30%.", ["otp", "late"])), FACTS)
    t = kq.thong_ke()
    assert t["khop"] == 1 and t["sai"] + t["khong_co_trong_facts"] == 1 and t["so_cau_co_van_de"] == 1


def test_tach_so_khong_lay_ma_chu_so():
    # B6, T1, P95 là mã/tên, không phải số; 12,5% và 91 mới là số cần kiểm tra
    assert [x[0] for x in tach_so("Hãng B6 trễ 12,5% (T1, P95=91)")] == ["12,5%", "91"]


def test_phan_tram_trong_dinh_nghia_la_ngu_canh():
    facts = FACTS + [F("p95b", 91, "minutes", "P95", definition="95% chuyến có độ trễ thấp hơn mức này")]
    kq = kiem_tra(tra_loi(("95% chuyến trễ dưới 91 phút.", ["p95b"])), facts)
    assert [s.nhan for s in kq.cac_cau[0].cac_so] == [NGU_CANH, KHOP] and kq.dat


def test_phan_tram_bia_van_bi_bat_du_dinh_nghia_co_so_khac():
    facts = FACTS + [F("p95b", 91, "minutes", "P95", definition="95% chuyến có độ trễ thấp hơn mức này")]
    kq = kiem_tra(tra_loi(("Có 60% chuyến trễ dưới 91 phút.", ["p95b"])), facts)
    assert kq.cac_cau[0].cac_so[0].nhan == KHONG_CO and not kq.dat


@pytest.mark.parametrize("van_ban", [
    "Dữ liệu chỉ cho thấy sự đi kèm, không chứng minh nguyên nhân.",
    "Điều này chưa xác định được nguyên nhân.",
    "Đây không phải nguyên nhân.",
])
def test_phu_dinh_nguyen_nhan_la_mien_tru_hop_le(van_ban):
    assert tim_nguyen_nhan(van_ban) == []


@pytest.mark.parametrize("van_ban", [
    "Nguyên nhân là do mưa.", "Mưa là nguyên nhân chính.", "Không có tuyết nên chuyến trễ do mưa.",
])
def test_khang_dinh_nguyen_nhan_van_bi_bat(van_ban):
    assert tim_nguyen_nhan(van_ban) != []


# ---- V7: từ so sánh mạnh phải có căn cứ là fact nhận xét ----
FACTS_V7 = FACTS + [
    F("cao_nhat", 0.8273, "ratio", "Hãng cao nhất: DL", kind="insight", entities=["DL"]),
    F("chenh", 6.46, "pp", "Chênh lệch DL so với mức chung", kind="insight", decimals=2),
]


def test_v7_so_sanh_manh_khong_can_cu_bi_co():
    kq = kiem_tra(tra_loi(("Tỷ lệ trễ 24,47% là cao nhất.", ["late"])), FACTS_V7)
    assert kq.cac_cau[0].so_sanh_khong_can_cu == ["nhất"] and not kq.dat


def test_v7_co_fact_nhan_xet_thi_hop_le():
    kq = kiem_tra(tra_loi(("Hãng DL cao nhất với 82,73%.", ["cao_nhat"])), FACTS_V7)
    assert kq.cac_cau[0].so_sanh_khong_can_cu == [] and kq.dat


def test_v7_cau_khong_so_sanh_manh_khong_bi_co():
    kq = kiem_tra(tra_loi(("Tỷ lệ trễ là 24,47%, cao hơn tỷ lệ hủy.", ["late"])), FACTS_V7)
    assert kq.cac_cau[0].so_sanh_khong_can_cu == []


def test_v7_gap_va_vuot_troi():
    assert kiem_tra(tra_loi(("Mưa gấp 2 lần.", ["late"])), FACTS_V7).cac_cau[0].so_sanh_khong_can_cu == ["gấp"]
    assert kiem_tra(tra_loi(("Hãng này vượt trội.", ["late"])), FACTS_V7).cac_cau[0].so_sanh_khong_can_cu == ["vượt trội"]


def test_don_vi_pp_va_lan_khop_chuoi_hien_thi():
    from ai.facts import hien_thi, tao_fact
    fs = [tao_fact("a", "Chênh lệch", 19.03, "pp", loai="insight"), tao_fact("b", "Gấp", 1.9, "times", loai="insight"),
          tao_fact("c", "Âm", -9.08, "pp", loai="insight")]
    assert [hien_thi(f) for f in fs] == ["19,03 điểm phần trăm", "1,9 lần", "-9,08 điểm phần trăm"]
    for f in fs:
        ct = {"type": "qa", "sentences": [{"text": f"Là {hien_thi(f)}.", "fact_ids": [f["id"]]}]}
        assert [s.nhan for c in kiem_tra(ct, fs).cac_cau for s in c.cac_so] == [KHOP]


# ---- V2: thực thể của mọi fact được dẫn trong cả câu trả lời ----
def test_cau_goi_y_cuoi_nhac_lai_thuc_the_da_nen_thi_khong_bi_co():
    kq = kiem_tra(tra_loi(("AA ở JFK đúng giờ 81% (chỉ nhóm từ 500 chuyến).", ["jfk_aa"]),
                          ("Có thể xem thêm hãng AA trong các tháng khác.", [])), FACTS)
    assert [c.thuc_the_la for c in kq.cac_cau] == [[], []] and kq.dat


def test_thuc_the_chua_tung_duoc_dan_van_bi_co_o_cau_goi_y():
    kq = kiem_tra(tra_loi(("AA ở JFK đúng giờ 81% (chỉ nhóm từ 500 chuyến).", ["jfk_aa"]),
                          ("Có thể xem thêm hãng DL.", [])), FACTS)
    assert kq.cac_cau[1].thuc_the_la == ["DL"] and not kq.dat


# ---- mẫu số của fact đã dẫn là số hợp lệ (phát hiện từ vòng 1 của bộ đánh giá) ----
def test_mau_so_cua_fact_da_dan_la_so_hop_le():
    f = tao_fact_mau_so()
    kq = kiem_tra(tra_loi(("Khi có mưa trễ cất cánh 39,99% trên 21.086 chuyến.", ["mua"])), [f])
    assert [s.nhan for s in kq.cac_cau[0].cac_so] == [KHOP, KHOP] and kq.dat


def test_mau_so_cua_fact_khong_duoc_dan_van_la_so_la():
    f, g = tao_fact_mau_so(), F("khac", 0.5, "ratio", "Khác")
    kq = kiem_tra(tra_loi(("Có 21.086 chuyến.", ["khac"])), [f, g])
    assert kq.cac_cau[0].cac_so[0].nhan in (DAN_SAI_NGUON, KHONG_CO, SAI) and not kq.dat


def test_so_gan_mau_so_nhung_khong_trung_van_bi_bat():
    f = tao_fact_mau_so()
    kq = kiem_tra(tra_loi(("Trên 21.087 chuyến.", ["mua"])), [f])
    assert kq.cac_cau[0].cac_so[0].nhan in (SAI, KHONG_CO)


def tao_fact_mau_so():
    from ai.facts import tao_fact
    return tao_fact("mua", "Tỷ lệ trễ cất cánh khi có mưa", 0.3999, "ratio", mau_so=21086)


@pytest.mark.parametrize("van_ban", [
    "Dữ liệu trên không chứng minh nguyên nhân gây ra tình trạng trễ chuyến.",
    "Điều này chưa xác định nguyên nhân dẫn đến việc hủy.",
    "Không phải nguyên nhân khiến chuyến trễ.",
])
def test_phu_dinh_nguyen_nhan_ke_ca_cum_gay_ra(van_ban):
    assert tim_nguyen_nhan(van_ban) == []


def test_nguyen_nhan_gay_ra_khang_dinh_van_bi_bat():
    assert tim_nguyen_nhan("Nguyên nhân gây ra trễ là mưa.") != []


# ---- chênh lệch âm nêu bằng hướng + độ lớn ----
def test_chenh_lech_am_nhu_thap_hon_la_hop_le():
    from ai.facts import tao_fact
    f = tao_fact("c", "Chênh lệch", -0.13, "pp", loai="insight")
    kq = kiem_tra(tra_loi(("Tỷ lệ tháng này thấp hơn 0,13 điểm phần trăm so với cả năm.", ["c"])), [f])
    assert [s.nhan for s in kq.cac_cau[0].cac_so] == [KHOP] and kq.dat


def test_chenh_lech_duong_khong_duoc_noi_bang_so_khac_dau():
    from ai.facts import tao_fact
    f = tao_fact("c", "Chênh lệch", 0.13, "pp", loai="insight")
    kq = kiem_tra(tra_loi(("Chênh lệch là -0,13 điểm phần trăm.", ["c"])), [f])
    assert kq.cac_cau[0].cac_so[0].nhan != KHOP


def test_trung_vi_am_van_phai_giu_dau():
    kq = kiem_tra(tra_loi(("Trung vị là 5 phút.", ["median"])), FACTS)
    assert kq.cac_cau[0].cac_so[0].nhan != KHOP


# ---- V8: hiện tượng thời tiết ngoài facts ----
from ai.verify import tim_hien_tuong_la  # noqa: E402


@pytest.mark.parametrize("van_ban", [
    "Dữ liệu chỉ nói đi kèm và dữ liệu thời tiết không có tuyết.",
    "Hôm đó có bão nên nhiều chuyến bị hủy.",
    "Ngày này có sương mù dày.",
])
def test_v8_hien_tuong_ngoai_facts_bi_co(van_ban):
    assert tim_hien_tuong_la(van_ban, []) != []
    kq = kiem_tra(tra_loi((van_ban, ["late"])), FACTS)
    assert kq.cac_cau[0].thuc_the_la and not kq.dat


@pytest.mark.parametrize("van_ban", [
    "Dữ liệu thời tiết ở đây không có chỉ số về tuyết.",
    "Bộ dữ liệu không có thông tin về sương mù.",
    "Dữ liệu chỉ cho thấy sự đi kèm, không chứng minh nguyên nhân.",
])
def test_v8_neu_gioi_han_du_lieu_hop_le(van_ban):
    assert tim_hien_tuong_la(van_ban, []) == []


def test_v8_hien_tuong_co_trong_facts_thi_hop_le():
    f = F("sm", 0.1, "ratio", "Tỷ lệ chuyến có sương mù", entities=["sương mù"])
    assert tim_hien_tuong_la("Có sương mù trong ngày này.", [f]) == []


# ---- "lý do" trong câu phủ định không phải khẳng định nguyên nhân ----
@pytest.mark.parametrize("van_ban", [
    "Dữ liệu hiện có không chứa nguyên nhân giải thích lý do tháng 12 trễ nhiều.",
    "Dữ liệu chưa cho biết lý do tháng 12 trễ nhiều.",
])
def test_ly_do_trong_cau_phu_dinh_hop_le(van_ban):
    assert tim_nguyen_nhan(van_ban) == []


@pytest.mark.parametrize("van_ban", [
    "Lý do là mưa nên chuyến trễ.", "Tháng 12 trễ nhiều vì lý do thời tiết.", "Không có tuyết, chuyến trễ do mưa.",
    "Không rõ nguyên nhân, nhưng lý do là gió mạnh.",
])
def test_ly_do_khang_dinh_van_bi_bat(van_ban):
    assert tim_nguyen_nhan(van_ban) != []


def test_tu_viet_tat_hop_le_khong_bi_coi_la_thuc_the_la():
    from ai.verify import kiem_tra_thuc_the
    assert kiem_tra_thuc_the("Mô hình đạt AUC cao hơn mức đoán mò; nhóm này chứa các ngày Q8 và kết quả CSV.", []) == []
    assert kiem_tra_thuc_the("Hãng ZZ trễ nhiều.", []) != []
