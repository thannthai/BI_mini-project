"""Q9 (A): phân cụm 365 ngày vận hành bằng k-means, rồi so với ngày bất thường của Q8.

Chạy tại gốc repo:  python3 mining/day_clusters.py
Đọc data/, ghi kết quả vào mining/output/ (day_cluster.csv, cluster_profile.csv, k_selection.csv, day_clusters.json).
Thêm tham số --write-sql để ghi cả vào schema mining của SQL Server (mining.day_cluster, cluster_profile, k_selection).
"""
import argparse
import json

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from common import OUT, SEED, load_flights, load_weather, ny_date
from sql_writer import frame_to_rows, write_results

ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
ap.add_argument("--write-sql", action="store_true",
                help="ghi thêm kết quả vào schema mining của SQL Server (cần sql/23 và biến SQL_MINING_*, xem mining/sql_writer.py)")
args = ap.parse_args()

OUT.mkdir(exist_ok=True)
f = load_flights()
w = load_weather()

# ---- Đặc trưng theo ngày (ngày theo giờ New York; flights.month/day vốn là giờ New York)
g = f.groupby(["month", "day"])
day = pd.DataFrame({
    "flights": g.size(),
    "cancel_rate": g["cancelled"].mean(),                       # mẫu số: mọi chuyến
    "late_rate": g["late"].sum() / g["has_arr"].sum(),          # mẫu số: chuyến có arr_delay
})
w["date"] = ny_date(w["time_hour"])
w["dt"] = pd.to_datetime(w["date"])
w["month"], w["day"] = w["dt"].dt.month, w["dt"].dt.day
wd = w[w["dt"].dt.year == 2013].groupby(["month", "day"]).agg(
    rain_share=("precip", lambda s: (s.dropna() > 0).mean()),   # tỷ lệ giờ có mưa
    visib_mean=("visib", "mean"),
    wind_mean=("wind_speed", "mean"),
)
day = day.join(wd, how="left")
n_days = len(day)
missing_weather_days = int(day[["rain_share", "visib_mean", "wind_mean"]].isna().any(axis=1).sum())
day = day.dropna()
print(f"ngày: {n_days}, ngày thiếu thời tiết bị loại: {missing_weather_days}, dùng để phân cụm: {len(day)}")

# ---- Ngày bất thường theo Q8 (ngưỡng đặt tay): hủy >= 10% hoặc đúng giờ < 50%
ontime_rate = 1 - day["late_rate"]
day["q8_anomaly"] = (day["cancel_rate"] >= 0.10) | (ontime_rate < 0.50)

features = ["cancel_rate", "late_rate", "rain_share", "visib_mean", "wind_mean"]
Z = StandardScaler().fit_transform(day[features])

# ---- Chọn số cụm k: elbow (inertia) và silhouette, k = 2..8
rows = []
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(Z)
    rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(Z, km.labels_)})
ksel = pd.DataFrame(rows)
print(ksel.round(4).to_string(index=False))
# Chọn k có silhouette cao nhất trong 3..6 (k = 2 chỉ chia đôi "bình thường / xấu", không đủ để gọi là "các kiểu ngày")
cand = ksel[(ksel.k >= 3) & (ksel.k <= 6)]
K = int(cand.loc[cand.silhouette.idxmax(), "k"])
print("k được chọn:", K)

km = KMeans(n_clusters=K, n_init=20, random_state=SEED).fit(Z)
day["cluster_raw"] = km.labels_

# Đánh số lại cụm theo mức gián đoạn tăng dần (0 = nhẹ nhất ... K-1 = nặng nhất) để nhãn ổn định, dễ đọc
order = day.groupby("cluster_raw")["cancel_rate"].mean().sort_values().index.tolist()
remap = {old: new for new, old in enumerate(order)}
day["cluster"] = day["cluster_raw"].map(remap)

# ---- Độ ổn định: chạy lại với 10 seed khác, so bằng Adjusted Rand Index
aris = []
for s in range(1, 11):
    other = KMeans(n_clusters=K, n_init=20, random_state=s).fit(Z).labels_
    aris.append(adjusted_rand_score(day["cluster_raw"], other))
stab = {"ari_min": float(min(aris)), "ari_mean": float(np.mean(aris))}
print("độ ổn định (ARI so với seed khác): min %.3f, trung bình %.3f" % (stab["ari_min"], stab["ari_mean"]))

# ---- Hồ sơ từng cụm (tính trên 365 ngày; tỷ lệ gộp theo số chuyến, không lấy trung bình của tỷ lệ ngày)
fl = f.merge(day[["cluster"]].reset_index(), on=["month", "day"], how="inner")
gc = fl.groupby("cluster")
prof = pd.DataFrame({
    "days": day.groupby("cluster").size(),
    "flights": gc.size(),
    "cancel_rate": gc["cancelled"].mean(),
    "late_rate": gc["late"].sum() / gc["has_arr"].sum(),
    "ontime_rate": gc["ontime"].sum() / gc["has_arr"].sum(),
    "rain_share_mean": day.groupby("cluster")["rain_share"].mean(),
    "visib_mean": day.groupby("cluster")["visib_mean"].mean(),
    "wind_mean": day.groupby("cluster")["wind_mean"].mean(),
    "q8_anomaly_days": day.groupby("cluster")["q8_anomaly"].sum(),
})
prof["share_flights"] = prof["flights"] / prof["flights"].sum()
print(prof.round(4).to_string())

# ---- So với Q8: nhóm "gián đoạn nặng" = các cụm có tỷ lệ trễ >= 1,5 lần mức cả năm
# (quy tắc mô tả đặt SAU khi xem hồ sơ cụm, nên chỉ dùng để so sánh với Q8, không dùng để kết luận)
annual_late = float(f["late"].sum() / f["has_arr"].sum())
heavy = [int(c) for c in prof.index[prof["late_rate"] >= 1.5 * annual_late]]
in_heavy = day["cluster"].isin(heavy)
a, b = int(day["q8_anomaly"].sum()), int(in_heavy.sum())
both = int((in_heavy & day["q8_anomaly"]).sum())
cmp_ = {
    "annual_late_rate": annual_late, "heavy_clusters": heavy,
    "q8_days": a, "heavy_days": b, "overlap_days": both,
    "q8_not_in_heavy": a - both, "heavy_not_q8": b - both, "jaccard": both / (a + b - both),
}
print("so với Q8:", cmp_)

# ---- Ghi kết quả
day.reset_index().assign(date=lambda d: pd.to_datetime(dict(year=2013, month=d.month, day=d.day)).dt.date)[
    ["date", "month", "day", "flights", *features, "q8_anomaly", "cluster"]
].to_csv(OUT / "day_cluster.csv", index=False)
prof.reset_index().to_csv(OUT / "cluster_profile.csv", index=False)
ksel.to_csv(OUT / "k_selection.csv", index=False)
json.dump({"n_days": n_days, "days_used": int(len(day)), "days_missing_weather": missing_weather_days,
           "weather_dropped_wind": int(w.attrs.get("dropped_wind", -1)),
           "k": K, "stability": stab, "compare_q8": cmp_,
           "profile": json.loads(prof.reset_index().to_json(orient="records"))},
          open(OUT / "day_clusters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("đã ghi", OUT)

if args.write_sql:
    days_df = day.reset_index().assign(full_date=lambda d: pd.to_datetime(dict(year=2013, month=d.month, day=d.day)).dt.date)
    counts = write_results("mining_day_clusters.py", {
        "day_cluster": frame_to_rows(days_df.rename(columns={"cluster": "cluster_id"})),
        "cluster_profile": frame_to_rows(prof.reset_index().rename(columns={"cluster": "cluster_id"}),
                                         extra=lambda r: {"is_heavy_cluster": int(r["cluster_id"]) in heavy}),
        "k_selection": frame_to_rows(ksel, extra=lambda r: {"is_chosen": int(r["k"]) == K}),
    })
    print("đã ghi vào SQL Server (schema mining):", counts)
