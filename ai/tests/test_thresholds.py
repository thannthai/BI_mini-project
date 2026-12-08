from ai.thresholds import KHAI_BAO, mac_dinh


def test_mac_dinh_dung_seed():
    n = mac_dinh()
    assert n["late_threshold_min"] == 15 and n["min_flights_per_group"] == 500
    assert n["strong_wind_min_mph"] == 20.7 and n.nguon == "mặc định"
    assert set(n.gia_tri) == set(KHAI_BAO)
