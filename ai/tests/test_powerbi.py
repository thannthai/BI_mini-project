"""Kiểm thử ai/powerbi.py bằng giả lập (không gọi mạng). Một test tích hợp gọi thật, tự bỏ qua nếu không có az hoặc chưa đăng nhập."""
import json
import shutil
import subprocess

import pytest

from ai import powerbi
from ai.config import LoiCauHinh, nap_cau_hinh
from ai.powerbi import LoiDax, LoiPowerBI, LoiToken, PowerBI, kiem_tra_dax

DS = "b85123da-a390-447f-a5f6-afe16153a0b7"


def cfg(**env):
    return nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DS, **env})


def tra_ve(rows, ma=200):
    return ma, {}, json.dumps({"results": [{"tables": [{"rows": rows}]}]})


class Gia:
    """Hàng đợi phản hồi giả; ghi lại các lần gọi."""
    def __init__(self, *phan_hoi):
        self.phan_hoi, self.goi = list(phan_hoi), []

    def __call__(self, url, token, body, timeout=60.0):
        self.goi.append((url, token, body))
        return self.phan_hoi.pop(0)


def tao(post, **kw):
    n = {"dem": 0}

    def token():
        n["dem"] += 1
        return f"tok{n['dem']}", 10_000.0

    return PowerBI(cfg(), lay_token_fn=token, post=post, ngu=lambda s: None, dong_ho=lambda: 0.0, **kw), n


def test_cau_hinh_mac_dinh_va_kiem_tra():
    with pytest.raises(LoiCauHinh):
        nap_cau_hinh(moi_truong={}).can_powerbi()
    with pytest.raises(LoiCauHinh):
        cfg(POWERBI_DATASET_ID="abc/../x").can_powerbi()
    cfg().can_powerbi()


@pytest.mark.parametrize("dax", ['EVALUATE ROW("a", [Total Flights])', "  evaluate VALUES(dim_date[month])",
                                 'DEFINE MEASURE fact_flight[x] = 1 EVALUATE ROW("a", [x])',
                                 '// ghi chú\nEVALUATE ROW("evaluate", 1)'])
def test_dax_hop_le(dax):
    kiem_tra_dax(dax)


@pytest.mark.parametrize("dax", ["SELECT 1", "", 'EVALUATE ROW("a",1) EVALUATE ROW("b",2)', "CALCULATE(1)"])
def test_dax_bi_chan(dax):
    with pytest.raises(LoiDax):
        kiem_tra_dax(dax)


def test_ket_qua_gon_ten_cot_va_dung_url_body():
    post = Gia(tra_ve([{"[TotalFlights]": 336776, "dim_date[month_name]": "Jan", "[On-Time Rate]": None}]))
    pbi, _ = tao(post)
    kq = pbi.chay('EVALUATE ROW("TotalFlights", [Total Flights])')
    assert kq.rows == [{"TotalFlights": 336776, "month_name": "Jan", "On-Time Rate": None}]
    assert kq.dataset_id == DS and kq.thoi_diem_utc.endswith("Z")
    url, token, body = post.goi[0]
    assert url == f"https://api.powerbi.com/v1.0/myorg/datasets/{DS}/executeQueries"
    assert token == "tok1" and body["serializerSettings"] == {"includeNulls": True} and len(body["queries"]) == 1


def test_cot_trung_ten_giu_ten_day_du():
    pbi, _ = tao(Gia(tra_ve([{"dim_a[x]": 1, "dim_b[x]": 2}])))
    assert pbi.query('EVALUATE ROW("a", 1)') == [{"dim_a[x]": 1, "dim_b[x]": 2}]


def test_token_duoc_dung_lai_va_lam_moi_khi_gan_het_han():
    pbi, n = tao(Gia(tra_ve([]), tra_ve([])))
    pbi.query("EVALUATE ROW(\"a\",1)")
    pbi.query("EVALUATE ROW(\"a\",1)")
    assert n["dem"] == 1
    pbi._token = ("cu", -1.0)
    pbi._post = Gia(tra_ve([]))
    pbi.query("EVALUATE ROW(\"a\",1)")
    assert n["dem"] == 2


def test_401_lay_token_moi_dung_mot_lan():
    post = Gia((401, {}, "{}"), tra_ve([{"[a]": 1}]))
    pbi, n = tao(post)
    assert pbi.query("EVALUATE ROW(\"a\",1)") == [{"a": 1}]
    assert n["dem"] == 2 and post.goi[1][1] == "tok2"
    pbi2, _ = tao(Gia((401, {}, "{}"), (401, {}, "{}")))
    with pytest.raises(LoiPowerBI) as e:
        pbi2.query("EVALUATE ROW(\"a\",1)")
    assert e.value.ma_http == 401 and "az login" in str(e.value)


def test_429_thu_lai_roi_thanh_cong_hoac_bo_cuoc():
    ngu = []
    pbi, _ = tao(Gia((429, {"Retry-After": "3"}, ""), tra_ve([{"[a]": 1}])))
    pbi._ngu = ngu.append
    assert pbi.query("EVALUATE ROW(\"a\",1)") == [{"a": 1}] and ngu == [3.0]
    pbi2, _ = tao(Gia(*[(429, {}, "")] * 5))
    with pytest.raises(LoiPowerBI) as e:
        pbi2.query("EVALUATE ROW(\"a\",1)")
    assert e.value.ma_http == 429


@pytest.mark.parametrize("ma,tu", [(403, "Build"), (404, "POWERBI_DATASET_ID"), (400, "DAX")])
def test_ma_loi_http(ma, tu):
    body = json.dumps({"error": {"code": "X", "message": "chi tiết lỗi"}})
    pbi, _ = tao(Gia((ma, {}, body)))
    with pytest.raises(LoiPowerBI) as e:
        pbi.query("EVALUATE ROW(\"a\",1)")
    assert e.value.ma_http == ma and tu in str(e.value) and "chi tiết lỗi" in str(e.value)


def test_loi_dax_trong_than_200():
    body = json.dumps({"results": [{"error": {"code": "DAX", "message": "sai measure"}}]})
    pbi, _ = tao(Gia((200, {}, body)))
    with pytest.raises(LoiPowerBI, match="sai measure"):
        pbi.query("EVALUATE ROW(\"a\",1)")


def test_dat_gioi_han_dong_bi_bao_loi():
    pbi, _ = tao(Gia(tra_ve([{"[a]": 1}] * powerbi.MAX_DONG)))
    with pytest.raises(LoiPowerBI, match="giới hạn"):
        pbi.query("EVALUATE VALUES(dim_date[month])")


def test_chan_dax_truoc_khi_goi_mang():
    post = Gia()
    pbi, n = tao(post)
    with pytest.raises(LoiDax):
        pbi.query("SELECT 1")
    assert post.goi == [] and n["dem"] == 0


def test_token_khong_lo_trong_thong_bao_loi():
    pbi, _ = tao(Gia((403, {}, "Bearer tok1 bị từ chối")))
    with pytest.raises(LoiPowerBI) as e:
        pbi.query("EVALUATE ROW(\"a\",1)")
    assert "tok1" not in str(e.value)


def test_lay_token_thanh_cong_va_that_bai():
    ok = lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=json.dumps({"accessToken": "T", "expires_on": 123}), stderr="")
    assert powerbi.lay_token(ok) == ("T", 123.0)
    loi = lambda *a, **k: subprocess.CompletedProcess(a, 1, stdout="", stderr="secret-stderr")
    with pytest.raises(LoiToken) as e:
        powerbi.lay_token(loi)
    assert "secret" not in str(e.value) and "az login" in str(e.value)

    def khong_co(*a, **k):
        raise FileNotFoundError
    with pytest.raises(LoiToken, match="Azure CLI"):
        powerbi.lay_token(khong_co)


@pytest.mark.skipif(shutil.which("az") is None, reason="chưa cài Azure CLI")
def test_tich_hop_ba_kpi_dataset_nhom():
    """Gọi thật dataset nhóm (đã nghiệm thu 07/12/2026: 336.776 / 0,7553 / 0,0245)."""
    try:
        pbi = PowerBI(cfg())
        r = pbi.query('EVALUATE ROW("TotalFlights", [Total Flights], "OnTimeRate", [On-Time Rate], "CancellationRate", [Cancellation Rate])')
    except LoiToken:
        pytest.skip("chưa đăng nhập az")
    assert len(r) == 1 and r[0]["TotalFlights"] == 336776
    assert round(r[0]["OnTimeRate"], 4) == 0.7553 and round(r[0]["CancellationRate"], 4) == 0.0245
