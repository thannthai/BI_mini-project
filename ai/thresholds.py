"""Ngưỡng nghiệp vụ dùng trong facts. Nguồn Power BI lấy ngưỡng từ chính DAX và cột của mô hình (xem dax_templates.nguong_powerbi);
KHAI_BAO là danh sách khóa, giá trị mặc định trùng sql/18_meta_seed.sql.
"""
from dataclasses import dataclass, field


# tên trong business_rule -> (giá trị mặc định, kiểu)
KHAI_BAO = {
    "late_threshold_min": (15, int),
    "min_flights_per_group": (500, int),
    "anomaly_cancel_rate_pct": (10.0, float),
    "anomaly_ontime_rate_pct": (50.0, float),
    "rain_precip_gt": (0.0, float),
    "low_visib_max_mi": (3.0, float),
    "strong_wind_min_mph": (20.7, float),
    "plane_age_young_max_years": (5, int),
    "plane_age_old_min_years": (15, int),
}


@dataclass(frozen=True)
class Nguong:
    gia_tri: dict = field(default_factory=dict)
    nguon: str = "mặc định"  # "business_rule" hoặc "mặc định"

    def __getitem__(self, ten):
        return self.gia_tri[ten]


def mac_dinh() -> Nguong:
    return Nguong({k: v for k, (v, _) in KHAI_BAO.items()}, "mặc định")
