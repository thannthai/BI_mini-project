"""Nhận xét do code tính (insights): đối chiếu với facts gốc và tính độc lập. Chạy trên Power BI thật (cần `az login`; tự bỏ qua nếu không có)."""
import statistics

import pytest

from ai import insights
from ai import dax_templates as T
from ai.config import nap_cau_hinh
from ai.facts import hien_thi
from ai.powerbi import LoiPowerBI, LoiToken, PowerBI


@pytest.fixture(scope="module")
def env():
    try:
        db = PowerBI(nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": "b85123da-a390-447f-a5f6-afe16153a0b7"}))
        db.query('EVALUATE ROW("a", 1)')
    except (LoiToken, LoiPowerBI, FileNotFoundError) as e:
        pytest.skip(f"không gọi được Power BI: {e}")
    yield db, T.nguong_powerbi(), T.danh_muc_dax(db)


def lay(kq, id):
    return next(f for f in kq.facts if f["id"] == id)


def test_moi_nhan_xet_la_kind_insight_va_co_dinh_nghia(env):
    db, ng, dm = env
    for kq in (T.t2_kpi_theo_thang(db, ng), T.t3_hang_theo_san_bay(db, ng, "JFK", dm), T.t4_theo_gio(db, ng), T.t5_diem_den(db, ng),
               T.t6_thoi_tiet(db, ng), T.t7_tuoi_may_bay(db, ng, dm=dm), T.t8_ngay_bat_thuong(db, ng)):
        ins = [f for f in kq.facts if f["kind"] == "insight"]
        assert ins, kq.mau_id
        assert all(f["definition"] for f in ins), (kq.mau_id, [f["id"] for f in ins if not f["definition"]])


def test_t3_chenh_lech_nhat_quan(env):
    db, ng, dm = env
    kq = T.t3_hang_theo_san_bay(db, ng, "JFK", dm)
    cao, thap = lay(kq, "jfk_otp_cuc_tri_cao")["value"], lay(kq, "jfk_otp_cuc_tri_thap")["value"]
    chung = lay(kq, "jfk_otp_chung")["value"]
    assert lay(kq, "jfk_chenh_cao_thap")["value"] == pytest.approx((cao - thap) * 100)
    assert lay(kq, "jfk_chenh_cao_so_voi_chung")["value"] == pytest.approx((cao - chung) * 100)
    assert lay(kq, "jfk_so_hang_du_dieu_kien")["value"] == 9
    assert 0 < lay(kq, "jfk_so_hang_tren_muc_chung")["value"] < 9


def test_t6_pp_va_gap_khop_facts_goc(env):
    db, ng, _ = env
    kq = T.t6_thoi_tiet(db, ng)
    co, kh = lay(kq, "mua_co_dep_late")["value"], lay(kq, "mua_khong_dep_late")["value"]
    assert lay(kq, "chenh_mua_dep_late")["value"] == pytest.approx((co - kh) * 100)
    assert round(lay(kq, "chenh_mua_dep_late")["value"], 2) == 19.03
    assert lay(kq, "gap_mua_dep_late")["value"] == pytest.approx(co / kh)
    assert lay(kq, "yeu_to_noi_bat_dep_late")["entities"] == ["mưa"]


def test_t6_mot_yeu_to_khong_co_noi_bat(env):
    kq = T.t6_thoi_tiet(env[0], env[1], yeu_to="mua")
    assert not [f for f in kq.facts if f["id"] == "yeu_to_noi_bat_dep_late"]


def test_t2_nhan_xet_thang(env):
    db, ng, _ = env
    kq = T.t2_kpi_theo_thang(db, ng)
    assert lay(kq, "thang_otp_cao_nhat")["entities"] == ["tháng 9"] and lay(kq, "thang_otp_thap_nhat")["entities"] == ["tháng 12"]
    mot = T.t2_kpi_theo_thang(db, ng, 12)
    assert lay(mot, "chenh_otp_thang_so_voi_nam")["value"] == pytest.approx(
        (lay(mot, "thang12_otp")["value"] - lay(mot, "nen_otp_nam")["value"]) * 100)


def test_t4_buoi_toi_thap_hon_buoi_sang(env):
    kq = T.t4_theo_gio(env[0], env[1])
    assert "tối" in lay(kq, "phan_otp_thap_nhat")["label"] and "sáng" in lay(kq, "phan_otp_cao_nhat")["label"]


def test_t8_noi_bat_chi_khi_cao_hon_nen(env):
    kq = T.t8_ngay_bat_thuong(env[0], env[1])
    for f in kq.facts:
        if f["id"].startswith("noi_bat_"):
            assert f["value"] > 1, f["id"]
    assert not [f for f in kq.facts if f["id"] == "noi_bat_2013_06_28"]
    assert lay(kq, "noi_bat_2013_02_09")["entities"] == ["2013-02-09", "chuyến có gió mạnh"]


def test_t8_tuong_quan_trong_khoang_va_khop_tinh_lai(env):
    db, ng, _ = env
    kq = T.t8_ngay_bat_thuong(db, ng)
    r = lay(kq, "tuong_quan_mua_huy")["value"]
    assert -1 <= r <= 1
    # tính lại độc lập từ CSV gốc bằng pandas (không qua Power BI)
    import pandas as pd
    from pathlib import Path
    d = Path(__file__).resolve().parents[2] / "data"
    f = pd.read_csv(d / "nyc_flights.csv", na_values=["NA"], keep_default_na=False)
    w = pd.read_csv(d / "nyc_weather.csv", na_values=["NA"], keep_default_na=False).drop_duplicates(["origin", "time_hour"])
    f = f.merge(w[["origin", "time_hour", "precip"]], on=["origin", "time_hour"], how="left")
    f["huy"], f["quan_sat"], f["mua"] = f.dep_time.isna(), f.precip.notna(), f.precip > 0
    ng_ = f.groupby(["year", "month", "day"])
    ngay = pd.DataFrame({"n": ng_.size(), "huy": ng_.huy.sum(), "quan_sat": ng_.quan_sat.sum(), "mua": ng_.mua.sum()})
    ngay = ngay[ngay.quan_sat > 0]  # ngày không có quan sát thời tiết nào thì bỏ qua
    assert r == pytest.approx(statistics.correlation(list(ngay.mua / ngay.quan_sat), list(ngay.huy / ngay.n)))


def test_tuong_quan_truong_hop_bien():
    assert insights.tuong_quan([1, 1, 1], [1, 2, 3]) is None   # phương sai bằng 0
    assert insights.tuong_quan([1, 2], [1, 2]) is None         # quá ít dữ liệu
    assert insights.tuong_quan([1, 2, 3, None], [2, 4, 6, 8]) == pytest.approx(1.0)
