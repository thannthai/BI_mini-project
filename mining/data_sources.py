"""Nguồn dữ liệu cho mô hình phân loại chuyến trễ (delay_classifier.py): CSV hoặc kho dữ liệu dw.

Cả hai nguồn cho ra CÙNG một bảng, mỗi dòng một chuyến CÓ arr_delay (đúng định nghĩa KPI, Mục 1.5), cùng tên cột:
  month, day, carrier, flight, origin, sched_dep_time   (khóa tự nhiên của chuyến, dùng để sắp xếp)
  hour, dow, distance                                    (lịch bay; dow: 0 = thứ Hai ... 6 = Chủ nhật)
  temp, humid, wind_speed, precip, visib                 (thời tiết tại sân bay đi lúc cất cánh; NaN nếu không ghép được)
  y                                                       (1 nếu trễ: arr_delay >= 15 phút)

Nguồn dw (báo cáo mục 4.6, câu hỏi Q9) nối fact_flight với các dimension. Chỉ dùng các cột không đổi giữa dw bản cũ
và bản mới của Chương 4: fact_flight.date_key, sched_dep_hour_key, airline_key, origin_airport_key, weather_key,
flight_status_key, flight_number, sched_dep_time, distance_miles; dim_flight_status.status_code ('late', 'on_time');
dim_date.month/day_of_month/day_of_week; dim_time_of_day.hour; dim_airline.carrier; dim_airport.faa; dim_weather.*.

Dữ liệu luôn được sắp theo khóa tự nhiên trước khi trả về: mô hình có yếu tố ngẫu nhiên phụ thuộc thứ tự dòng, nên
sắp cố định giúp hai nguồn (và các lần chạy) cho cùng kết quả.
"""
import pandas as pd

from common import load_flights, load_weather
from sql_writer import read_dw

KEY = ["month", "day", "carrier", "flight", "origin", "sched_dep_time"]
COLUMNS = KEY + ["hour", "dow", "distance", "temp", "humid", "wind_speed", "precip", "visib", "y"]
FLOAT_COLS = ["temp", "humid", "wind_speed", "precip", "visib"]
INT_COLS = ["month", "day", "flight", "sched_dep_time", "hour", "dow", "distance", "y"]

DW_QUERY = """
SELECT d.month                         AS month,
       d.day_of_month                  AS day,
       a.carrier                       AS carrier,
       f.flight_number                 AS flight,
       o.faa                           AS origin,
       f.sched_dep_time                AS sched_dep_time,
       t.hour                          AS hour,
       d.day_of_week - 1               AS dow,
       f.distance_miles                AS distance,
       w.temp_f                        AS temp,
       w.humid_pct                     AS humid,
       w.wind_speed_mph                AS wind_speed,
       w.precip_in                     AS precip,
       w.visib_mi                      AS visib,
       CASE WHEN s.status_code = 'late' THEN 1 ELSE 0 END AS y
FROM dw.fact_flight AS f
INNER JOIN dw.dim_date          AS d ON d.date_key = f.date_key
INNER JOIN dw.dim_time_of_day   AS t ON t.sched_dep_hour_key = f.sched_dep_hour_key
INNER JOIN dw.dim_airline       AS a ON a.airline_key = f.airline_key
INNER JOIN dw.dim_airport       AS o ON o.airport_key = f.origin_airport_key
INNER JOIN dw.dim_flight_status AS s ON s.flight_status_key = f.flight_status_key
LEFT  JOIN dw.dim_weather       AS w ON w.weather_key = f.weather_key      -- weather_key = -1 (Unknown): các cột thời tiết là NULL
WHERE s.status_code IN ('late', 'on_time')                                   -- chỉ chuyến có arr_delay
"""


def _from_csv() -> pd.DataFrame:
    f = load_flights()
    w = load_weather()
    d = f[f["has_arr"]].copy()
    d = d.merge(w[["origin", "time_hour", "temp", "humid", "wind_speed", "precip", "visib"]],
                on=["origin", "time_hour"], how="left")                  # ghép theo (origin, time_hour UTC)
    d["dow"] = pd.to_datetime(dict(year=d.year, month=d.month, day=d.day)).dt.day_of_week
    d["y"] = d["late"].astype(int)
    return d[COLUMNS]


def _from_dw() -> pd.DataFrame:
    return read_dw(DW_QUERY)


def load_flight_features(source: str = "csv") -> pd.DataFrame:
    if source not in ("csv", "dw"):
        raise ValueError("source phải là 'csv' hoặc 'dw'")
    d = _from_csv() if source == "csv" else _from_dw()
    d = d[COLUMNS].copy()
    for c in INT_COLS:
        d[c] = d[c].astype("int64")
    for c in FLOAT_COLS:
        d[c] = d[c].astype("float64")
    for c in ("carrier", "origin"):
        d[c] = d[c].astype(str)
    if d.duplicated(KEY).any():
        raise ValueError("khóa tự nhiên của chuyến bị trùng: không thể sắp xếp cố định")
    return d.sort_values(KEY).reset_index(drop=True)
