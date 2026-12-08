"""Kiểm tra hàm so sánh của scripts/doi_chieu_dax_csv.py thật sự bắt được số lệch (không phải luôn báo khớp)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from doi_chieu_dax_csv import so_sanh  # noqa: E402


def test_khop_va_lech_va_thieu():
    csv = {"n_all": 336776, "otp_year": 0.7553047845399058, "avg_arr_delay": 6.89537675731489, "chi_co_o_pandas": 1}
    dax = {"n_all": 336776, "otp_year": 0.7553047845399058, "avg_arr_delay": 6.89537675731489}
    so, lech, thieu = so_sanh(dax, csv)
    assert so == 3 and lech == [] and thieu == ["chi_co_o_pandas"]
    dax_sai = {**dax, "n_all": 336775, "otp_year": 0.7554}
    so, lech, _ = so_sanh(dax_sai, csv)
    assert sorted(i for i, *_ in lech) == ["n_all", "otp_year"]
    assert so_sanh({"n_all": None}, {"n_all": 1})[1] != []  # DAX trả về trống cũng là lệch
