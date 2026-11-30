"""Nạp dữ liệu và định nghĩa dùng chung cho phần data mining.

Chỉ đọc data/, không ghi gì vào data/. Mọi định nghĩa bám CLAUDE.md và Mục 1.5 báo cáo:
- Trạng thái chuyến: hủy = dep_time NA; trễ = arr_delay >= 15; đúng giờ = arr_delay < 15.
- Tỷ lệ trễ dùng mẫu số là chuyến có arr_delay; tỷ lệ hủy dùng tất cả chuyến.
- Ghép thời tiết theo (origin, time_hour UTC), không theo giờ New York (có 6 dòng trùng ngày 2013-11-03).
- Dòng thời tiết có wind_speed > 200 bị loại (quy tắc R4, giống scripts/findings_from_csv.py).
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = Path(__file__).resolve().parent / "output"
LATE_MIN = 15          # ngưỡng trễ (phút), Mục 1.5
SEED = 0               # cố định để chạy lại ra cùng kết quả


def load_flights() -> pd.DataFrame:
    f = pd.read_csv(DATA / "nyc_flights.csv", na_values=["NA"], keep_default_na=False)
    f["time_hour"] = pd.to_datetime(f["time_hour"], utc=True)
    f["cancelled"] = f["dep_time"].isna()
    f["has_arr"] = f["arr_delay"].notna()
    f["late"] = f["arr_delay"] >= LATE_MIN
    f["ontime"] = f["has_arr"] & ~f["late"]
    return f


def load_weather() -> pd.DataFrame:
    w = pd.read_csv(DATA / "nyc_weather.csv", na_values=["NA"], keep_default_na=False)
    w["time_hour"] = pd.to_datetime(w["time_hour"], utc=True)
    n0 = len(w)
    w = w[w["wind_speed"].isna() | (w["wind_speed"] <= 200)]
    n_wind = n0 - len(w)
    w = w.drop_duplicates(["origin", "time_hour"])
    w.attrs["dropped_wind"] = n_wind
    w.attrs["dropped_dup"] = n0 - n_wind - len(w)
    return w


def ny_date(ts: pd.Series) -> pd.Series:
    """Ngày theo giờ New York từ mốc UTC."""
    return ts.dt.tz_convert("America/New_York").dt.date
