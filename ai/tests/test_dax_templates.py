"""Kiểm thử mẫu DAX T1..T8. Phần giả lập không gọi mạng; phần cuối gọi dataset nhóm thật và đối chiếu với measure của dashboard."""
import shutil

import pytest

from ai import dax_templates as dt
from ai.config import nap_cau_hinh
from ai.powerbi import KetQuaDax, LoiToken, PowerBI
from ai.templates import ThamSoKhongHopLe, xay_t8
from ai.thresholds import mac_dinh

NG = dt.nguong_powerbi()
DS = "b85123da-a390-447f-a5f6-afe16153a0b7"


class GiaPBI:
    """Trả hàng đợi dòng theo từng lần gọi; ghi lại câu DAX."""
    def __init__(self, *lan_goi):
        self.lan, self.dax = list(lan_goi), []

    def chay(self, dax):
        self.dax.append(dax)
        return KetQuaDax(self.lan.pop(0), dax, DS, "2026-12-07T00:00:00Z")

    def query(self, dax):
        return self.chay(dax).rows


def hang(**kw):
    base = dict(n=1000, n_cancel=20, n_arr=950, n_ontime=700, n_late=250, n_dep=980, n_dep_late=200, avg_arr=5.0)
    base.update(kw)
    return base


def theo_id(kq):
    return {f["id"]: f for f in kq.facts}


def test_nguong_powerbi_khop_dax():
    assert NG["late_threshold_min"] == 15 and NG["min_flights_per_group"] == 500
    assert NG["anomaly_cancel_rate_pct"] == 10.0 and NG["anomaly_ontime_rate_pct"] == 50.0
    assert set(NG.gia_tri) == set(mac_dinh().gia_tri) and "Power BI" in NG.nguon


def test_t1_giu_so_dem_mau_so_va_ghi_nguon():
    r = dict(n_all=1000, n_cancel=20, n_arr=950, n_ontime=700, n_late=250, n_dep=980, n_dep_late=200, avg_arr=5.0, median_arr=-5, p95_arr=91)
    kq = dt.t1_kpi_ca_nam(GiaPBI([r]), NG)
    f = theo_id(kq)
    assert kq.ngon_ngu == "DAX" and kq.mau_id == "T1" and kq.sql[0].startswith("EVALUATE ROW(")
    assert f["otp_year"]["value"] == pytest.approx(700 / 950) and f["otp_year"]["denominator"] == 950
    assert f["cancel_rate_year"]["denominator"] == 1000 and f["median_arr_delay"]["value"] == -5
    assert kq.nguon_so_lieu == {"dataset_id": DS, "thoi_diem_utc": "2026-12-07T00:00:00Z"}


def test_blank_la_0_chuyen():
    r = dict(n_all=10, n_cancel=None, n_arr=10, n_ontime=8, n_late=None, n_dep=10, n_dep_late=None, avg_arr=None, median_arr=None, p95_arr=None)
    f = theo_id(dt.t1_kpi_ca_nam(GiaPBI([r]), NG))
    assert f["n_cancel"]["value"] == 0 and f["late_rate_year"]["value"] == 0


def test_t2_doi_ten_cot_va_loc_thang():
    rows = [{"month": m, **hang(n=30000 + m)} for m in (3, 1, 2)]
    kq = dt.t2_kpi_theo_thang(GiaPBI(rows), NG, thang=2)
    f = theo_id(kq)
    assert "thang2_n" in f and "thang1_n" not in f and f["thang2_n"]["value"] == 30002
    assert "SUMMARIZECOLUMNS(dim_date[month]" in kq.sql[0]
    with pytest.raises(ThamSoKhongHopLe):
        dt.t2_kpi_theo_thang(GiaPBI(), NG, thang=13)


def test_t3_loc_san_bay_va_bo_nhom_nho():
    rows = [{"carrier": "UA", "airline_name": "United", **hang(n=900)}, {"carrier": "XX", "airline_name": "Nhỏ", **hang(n=100)}]
    dm = {"hang": {"UA": "United"}, "san_bay_di": ["EWR", "JFK", "LGA"], "diem_den": set()}
    kq = dt.t3_hang_theo_san_bay(GiaPBI(rows), NG, "JFK", dm)
    ids = theo_id(kq)
    assert "jfk_ua_n" in ids and "jfk_xx_n" not in ids
    assert 'TREATAS({"JFK"}, dim_origin_airport[origin_faa])' in kq.sql[0]


@pytest.mark.parametrize("gia_tri", ['JFK"}) EVALUATE ROW("a",1) //', "EWR; DROP", 'LGA")'])
def test_gia_tri_la_bi_chan_truoc_khi_vao_dax(gia_tri):
    dm = {"hang": {}, "san_bay_di": ["EWR", "JFK", "LGA"], "diem_den": set()}
    with pytest.raises(ThamSoKhongHopLe):
        dt.t3_hang_theo_san_bay(GiaPBI(), NG, gia_tri, dm)
    with pytest.raises(ThamSoKhongHopLe):
        dt._lit(gia_tri)


def test_t7_chi_new_old_va_ci():
    rows = [{"carrier": "UA", "airline_name": "United", "age_group": "New", **hang(n=800, n_arr=790, n_late=158)},
            {"carrier": "UA", "airline_name": "United", "age_group": "Old", **hang(n=900, n_arr=890, n_late=200)}]
    ci = [{"carrier": "UA", "thap": 0.4, "cao": 2.7}, {"carrier": "ZZ", "thap": None, "cao": None}]
    cp = [{"n": 1000, "co": 828}]
    dm = {"hang": {"UA": "United"}, "san_bay_di": [], "diem_den": set()}
    g = GiaPBI(rows, ci, cp)
    kq = dt.t7_tuoi_may_bay(g, NG, None, dm)
    f = theo_id(kq)
    assert 'TREATAS({"New", "Old"}, dim_plane[age_group])' in g.dax[0] and "Medium" not in g.dax[0]
    assert not any("medium" in i for i in f)
    assert f["ua_chenh_cu_moi"]["value"] == pytest.approx(100 * (200 / 890 - 158 / 790))
    assert f["ua_ci_thap"]["value"] == 0.4 and "zz_ci_thap" not in f
    assert f["do_phu_tuoi"]["value"] == pytest.approx(0.828)
    assert "bỏ nhóm trung bình" in f["ua_new_n"]["caveat"]


def test_t8_mau_so_rieng_tung_yeu_to():
    def ngay(d, huy, mua, wx_m, gio, wx_g):
        return {"ngay": d, "n": 1000, "n_cancel": huy, "n_arr": 900, "n_ontime": 800, "n_wx_mua": wx_m, "n_mua": mua,
                "n_wx_tam_nhin": wx_m, "n_tam_nhin": 5, "n_wx_gio": wx_g, "n_gio": gio}
    from datetime import date
    dong = [ngay(date(2013, 1, 1), 5, 10, 990, 20, 980), ngay(date(2013, 1, 2), 200, 300, 990, 40, 980), ngay(date(2013, 1, 3), 6, 12, 990, 30, 980)]
    kq = xay_t8(dong, NG, [], 5, dt.TEN_YEU_TO_DAX, "DAX")
    f = theo_id(kq)
    assert kq.ngon_ngu == "DAX" and f["so_ngay_bat_thuong"]["value"] == 1
    assert f["nen_gio"]["denominator"] == 3 * 980 and f["nen_mua"]["denominator"] == 3 * 990
    assert f["ngay_2013_01_02_gio"]["denominator"] == 980


def test_t6_loc_giong_dashboard():
    rows = [{"is_raining": False, **hang(n=900)}, {"is_raining": True, **hang(n=100, n_dep_late=40)}]
    g = GiaPBI(rows, [{"n": 1556}], rows, [{"n": 1}], rows, [{"n": 1}])
    kq = dt.t6_thoi_tiet(g, NG, "mua")
    assert "KEEPFILTERS(NOT ISBLANK(dim_weather[precip_in]))" in g.dax[0] and "dim_weather[is_raining]" in g.dax[0]
    f = theo_id(kq)
    assert f["mua_co_n"]["value"] == 100 and f["n_khong_co_thoi_tiet"]["value"] == 1556 and "chenh_mua_dep_late" in f


@pytest.mark.skipif(shutil.which("az") is None, reason="chưa cài Azure CLI")
def test_tich_hop_doi_chieu_measure_dashboard():
    """Gọi dataset nhóm thật: số của mẫu phải bằng đúng measure/hiển thị của dashboard (đã chạy 07/12/2026)."""
    try:
        pbi = PowerBI(nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS}))
        pbi.query('EVALUATE ROW("a", 1)')
    except LoiToken:
        pytest.skip("chưa đăng nhập az")
    f1 = theo_id(dt.t1_kpi_ca_nam(pbi, NG))
    assert (f1["n_all"]["value"], f1["n_ontime"]["value"], f1["n_late"]["value"], f1["n_cancel"]["value"]) == (336776, 247246, 80100, 8255)
    f8 = theo_id(dt.t8_ngay_bat_thuong(pbi, NG))
    assert f8["so_ngay_bat_thuong"]["value"] == 36
    tong_bt = pbi.query('EVALUATE ROW("v", SUMX(VALUES(dim_date[full_date]), [Abnormal Day]))')[0]["v"]
    assert tong_bt == 36  # khớp measure Abnormal Day của dashboard
    f7 = theo_id(dt.t7_tuoi_may_bay(pbi, NG, "UA"))
    dash = pbi.query('EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier], TREATAS({"UA"}, dim_airline[carrier]), "d", [Age Difference pp])')[0]["d"]
    assert f7["ua_chenh_cu_moi"]["value"] == pytest.approx(dash, abs=1e-9)
    assert f7["do_phu_tuoi"]["value"] == pytest.approx(0.828, abs=0.0005)
    f3 = theo_id(dt.t3_hang_theo_san_bay(pbi, NG, "JFK"))
    ua = pbi.query('EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier], dim_origin_airport[origin_faa], TREATAS({"UA"}, dim_airline[carrier]), '
                   'TREATAS({"JFK"}, dim_origin_airport[origin_faa]), "o", [Eligible On-Time Rate])')[0]["o"]
    assert f3["jfk_ua_otp"]["value"] == pytest.approx(ua, abs=1e-12)
    f6 = theo_id(dt.t6_thoi_tiet(pbi, NG, "gio_manh"))
    wind = pbi.query('EVALUATE ROW("n", [Wind Total Flights], "c", [Wind Cancellation Rate])')[0]
    assert f6["gio_manh_co_n"]["value"] + f6["gio_manh_khong_n"]["value"] == wind["n"]


# ---------- T10 (data mining) ----------
def test_t10_facts_cau_truc_va_dinh_dang():
    cum = [{"cluster": 0, "days": 182, "flights": 167011, "cancel_rate": 0.0069, "late_rate": 0.1631, "q8_anomaly_days": 0},
           {"cluster": 3, "days": 27, "flights": 20000, "cancel_rate": 0.05, "late_rate": 0.4812, "q8_anomaly_days": 3},
           {"cluster": 5, "days": 2, "flights": 1614, "cancel_rate": 0.5409, "late_rate": 0.4, "q8_anomaly_days": 2}]
    mh = [{"model": "1. lịch bay (giờ, thứ, khoảng cách)", "auc_test": 0.6243, "avg_precision_test": 0.3239},
          {"model": "3. + thời tiết", "auc_test": 0.6862, "avg_precision_test": 0.42}]
    nen = [{"tre": 0.2447, "huy": 0.0245}]
    g = GiaPBI(cum, mh, nen)
    kq = dt.t10_data_mining(g, NG)
    f = theo_id(kq)
    assert g.dax[:2] == ["EVALUATE 'Cluster Profile'", "EVALUATE 'Classifier Metrics'"] and "[Late Arrival Rate]" in g.dax[2] and kq.mau_id == "T10"
    from ai.facts import hien_thi
    assert hien_thi(f["nhom0_tre"]) == "16,31%" and hien_thi(f["nhom5_huy"]) == "54,09%"
    assert f["nhom_tre_cao_nhat"]["entities"] == ["nhóm 3"] and f["nhom_huy_cao_nhat"]["entities"] == ["nhóm 5"]
    assert f["nhom_q8_nhieu_nhat"]["value"] == 3 and f["tong_q8"]["value"] == 5 and f["ctx_tong_ngay"]["value"] == 211
    assert hien_thi(f["auc_mh1"]) == "0,62" and hien_thi(f["auc_mh3"]) == "0,69" and f["ctx_auc_doan_mo"]["kind"] == "context"
    assert f["mh_auc_cao_nhat"]["kind"] == "insight" and f["mh_auc_cao_nhat"]["entities"] == ["mô hình 3"] and hien_thi(f["mh_auc_cao_nhat"]) == "0,69"
    assert "dự báo" in f["auc_mh3"]["caveat_keywords"] and "ghi_chu" in kq.nguon_so_lieu and "CSV" in kq.nguon_so_lieu["ghi_chu"]


@pytest.mark.parametrize("cau", ["Các ngày trong năm được chia thành những nhóm nào?", "Mô hình phân loại chuyến trễ tốt đến đâu?",
                                 "AUC là bao nhiêu?", "Nhóm ngày nào có nhiều ngày bất thường nhất?"])
def test_router_nhan_ra_cau_hoi_data_mining(cau):
    from ai.router import dinh_tuyen
    assert dinh_tuyen(cau, {"hang": {}}).intent == "T10"


@pytest.mark.parametrize("cau", ["Hãng nào đúng giờ nhất ở JFK?", "Giải thích ngày bất thường", "Tháng nào đúng giờ nhất?"])
def test_router_khong_nham_sang_t10(cau):
    from ai.router import dinh_tuyen
    assert dinh_tuyen(cau, {"hang": {}}).intent != "T10"


@pytest.mark.skipif(shutil.which("az") is None, reason="chưa cài Azure CLI")
def test_tich_hop_t10_khop_csv_mining():
    """Số trong Power BI phải bằng mining/output (đã kiểm 08/12/2026)."""
    import csv
    try:
        pbi = PowerBI(nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS}))
        f = theo_id(dt.t10_data_mining(pbi, NG))
    except LoiToken:
        pytest.skip("chưa đăng nhập az")
    goc = __import__("pathlib").Path(__file__).resolve().parents[2] / "mining" / "output"
    for r in csv.DictReader(open(goc / "cluster_profile.csv", encoding="utf-8")):
        k = int(r["cluster"])
        assert f[f"nhom{k}_ngay"]["value"] == int(r["days"]) and f[f"nhom{k}_q8"]["value"] == int(r["q8_anomaly_days"])
        assert f[f"nhom{k}_tre"]["value"] == pytest.approx(float(r["late_rate"]) * 100, abs=1e-9)
    for r in csv.DictReader(open(goc / "model_metrics.csv", encoding="utf-8")):
        assert f[f"auc_mh{r['model'][0]}"]["value"] == pytest.approx(float(r["auc_test"]), abs=1e-9)


def test_mo_ta_nhom_theo_luat_so_voi_muc_ca_nam():
    from ai.dax_templates import mo_ta_nhom
    # (trễ, hủy) so với mức cả năm trễ 24,47%, hủy 2,45%, ngưỡng hủy hàng loạt 10%
    cac = lambda t, h: mo_ta_nhom(t, h, 0.2447, 0.0245, 10.0)
    assert "đều thấp hơn mức cả năm" in cac(0.16, 0.007)
    assert "cao hơn mức cả năm nhưng tỷ lệ trễ dưới 1,5 lần" in cac(0.306, 0.042)
    assert cac(0.4815, 0.062).startswith("nhóm trễ nhiều")
    assert cac(0.397, 0.536).startswith("nhóm hủy hàng loạt")
    assert "một chỉ số cao hơn và một chỉ số thấp hơn" in cac(0.30, 0.01)


def test_t10_gan_mo_ta_va_ti_so_cho_tung_nhom():
    cum = [{"cluster": 0, "days": 182, "flights": 167011, "cancel_rate": 0.0069, "late_rate": 0.1631, "q8_anomaly_days": 0},
           {"cluster": 3, "days": 27, "flights": 25349, "cancel_rate": 0.0621, "late_rate": 0.4815, "q8_anomaly_days": 11}]
    mh = [{"model": "1. lịch bay", "auc_test": 0.62, "avg_precision_test": 0.32}]
    f = theo_id(dt.t10_data_mining(GiaPBI(cum, mh, [{"tre": 0.2447, "huy": 0.0245}]), NG))
    from ai.facts import hien_thi
    assert "đều thấp hơn mức cả năm" in f["nhom0_tre_so_nam"]["label"] and f["nhom3_tre_so_nam"]["label"].startswith("Nhóm 3 là nhóm trễ nhiều")
    assert hien_thi(f["nhom3_tre_so_nam"]) == "1,97 lần" and hien_thi(f["nen_tre_nam"]) == "24,47%" and f["nhom3_tre_so_nam"]["kind"] == "insight"
    assert f["ctx_he_so_tre_nhieu"]["kind"] == "context" and f["ctx_nguong_huy_hang_loat"]["value"] == 10


def test_t10_khong_co_muc_ca_nam_thi_bo_mo_ta_nhung_van_chay():
    cum = [{"cluster": 0, "days": 182, "flights": 167011, "cancel_rate": 0.0069, "late_rate": 0.1631, "q8_anomaly_days": 0}]
    f = theo_id(dt.t10_data_mining(GiaPBI(cum, [], [{}]), NG))
    assert "nhom0_ngay" in f and "nhom0_tre_so_nam" not in f
