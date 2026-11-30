"""Độ nhạy của quy tắc "ngày bất thường" (Q8) theo ngưỡng.

Quy tắc hiện tại (Mục 1.4 báo cáo): ngày bất thường = tỷ lệ hủy >= 10% HOẶC tỷ lệ đúng giờ < 50%.
Script đổi từng ngưỡng và cho biết: số ngày bất thường, phần chuyến và phần chuyến hủy nằm trong các ngày đó,
và mức trùng với các nhóm "trễ nhiều" của phân cụm (kết quả mining/day_clusters.py, không dùng ngưỡng nào).

Chạy tại gốc repo:  python3 mining/threshold_sensitivity.py   (cần chạy mining/day_clusters.py trước để có day_cluster.csv)
Ghi mining/output/threshold_sensitivity.csv.
"""
import json

import pandas as pd

from common import OUT, load_flights

f = load_flights()
g = f.groupby(["month", "day"])
day = pd.DataFrame({
    "flights": g.size(),
    "cancelled": g["cancelled"].sum(),
    "cancel_rate": g["cancelled"].mean(),                             # mẫu số: mọi chuyến (Mục 1.5)
    "ontime_rate": g["ontime"].sum() / g["has_arr"].sum(),            # mẫu số: chuyến có arr_delay
}).reset_index()
assert len(day) == 365
total_flights, total_cancel = int(day.flights.sum()), int(day.cancelled.sum())

# Nhóm "trễ nhiều" của phân cụm (kết quả đã chạy; không phụ thuộc ngưỡng Q8)
clu = json.load(open(OUT / "day_clusters.json", encoding="utf-8"))
heavy_ids = clu["compare_q8"]["heavy_clusters"]
dc = pd.read_csv(OUT / "day_cluster.csv")
heavy_days = set(zip(dc.loc[dc.cluster.isin(heavy_ids), "month"], dc.loc[dc.cluster.isin(heavy_ids), "day"]))
used_days = set(zip(dc.month, dc.day))                                # 364 ngày có thời tiết (31/12 bị loại khỏi phân cụm)


def summarize(mask, label_c, label_o):
    sel = day[mask]
    keys = set(zip(sel.month, sel.day))
    k = keys & used_days                                              # so sánh với phân cụm chỉ trên 364 ngày
    both = len(k & heavy_days)
    return {
        "cancel_threshold": label_c, "ontime_threshold": label_o,
        "anomaly_days": int(mask.sum()),
        "share_flights_pct": round(sel.flights.sum() / total_flights * 100, 1),
        "share_cancels_pct": round(sel.cancelled.sum() / total_cancel * 100, 1),
        "overlap_with_heavy_clusters": both,
        "precision_pct": round(both / len(k) * 100, 1) if k else None,                 # trong các ngày bất thường, bao nhiêu % thuộc nhóm trễ nhiều
        "recall_pct": round(both / len(heavy_days) * 100, 1),                           # trong các ngày thuộc nhóm trễ nhiều, bao nhiêu % bị bắt
    }


rows = []
CANCEL = [0.05, 0.08, 0.10, 0.15, 0.20]
ONTIME = [0.40, 0.50, 0.60]
for c in CANCEL:
    for o in ONTIME:
        rows.append(summarize((day.cancel_rate >= c) | (day.ontime_rate < o), c, o))
# từng điều kiện riêng
for c in CANCEL:
    rows.append(summarize(day.cancel_rate >= c, c, None))
for o in ONTIME:
    rows.append(summarize(day.ontime_rate < o, None, o))
res = pd.DataFrame(rows)
res.to_csv(OUT / "threshold_sensitivity.csv", index=False)

pd.set_option("display.width", 200)
print(f"365 ngày; tổng chuyến {total_flights}; tổng chuyến hủy {total_cancel}; nhóm 'trễ nhiều' = cụm {heavy_ids} ({len(heavy_days)} ngày)")
print("\nMỗi điều kiện riêng:")
print(res[res.cancel_threshold.isna() | res.ontime_threshold.isna()].to_string(index=False, na_rep="-"))
print("\nQuy tắc HOẶC (cột = ngưỡng đúng giờ, hàng = ngưỡng hủy) - số ngày bất thường:")
both = res.dropna(subset=["cancel_threshold", "ontime_threshold"])
print(both.pivot(index="cancel_threshold", columns="ontime_threshold", values="anomaly_days").to_string())
print("\nTrùng với nhóm trễ nhiều: precision% (ngày bất thường thuộc nhóm trễ nhiều):")
print(both.pivot(index="cancel_threshold", columns="ontime_threshold", values="precision_pct").to_string())
print("\nrecall% (ngày của nhóm trễ nhiều bị quy tắc bắt):")
print(both.pivot(index="cancel_threshold", columns="ontime_threshold", values="recall_pct").to_string())
cur = both[(both.cancel_threshold == 0.10) & (both.ontime_threshold == 0.50)].iloc[0]
print("\nQuy tắc hiện tại (hủy >= 10% HOẶC đúng giờ < 50%):", cur.to_dict())
