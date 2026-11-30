"""Q9 (B): đo mức liên quan của các yếu tố với việc chuyến bị trễ khi đến (arr_delay >= 15 phút).

Chạy tại gốc repo:  python3 mining/delay_classifier.py            (đọc CSV, mặc định)
                    python3 mining/delay_classifier.py --source dw  (đọc kho dữ liệu dw, đúng báo cáo mục 4.6)
- Mục tiêu: late (arr_delay >= 15), chỉ chuyến có arr_delay (đúng định nghĩa KPI, Mục 1.5).
- Chia theo thời gian: huấn luyện tháng 1-9, kiểm tra tháng 10-12 (không xáo trộn ngẫu nhiên).
- Không dùng 'tháng' làm đặc trưng: tập kiểm tra là các tháng chưa từng xuất hiện khi huấn luyện.
- So 3 nhóm đặc trưng: lịch bay -> + hãng/sân bay đi -> + thời tiết. Độ đo: ROC AUC trên tập kiểm tra.
- Mức quan trọng: permutation importance (AUC giảm bao nhiêu khi xáo trộn một đặc trưng) trên tập kiểm tra.
Kết quả chỉ nói về mức liên quan, không phải nhân quả và không dùng để dự báo vận hành.
Ghi vào mining/output/: model_metrics.csv, feature_importance.csv, delay_classifier.json.
Thêm tham số --write-sql để ghi cả vào schema mining của SQL Server (mining.model_metrics, feature_importance).
"""
import argparse
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

from common import OUT, SEED
from data_sources import load_flight_features
from sql_writer import frame_to_rows, write_results

ap = argparse.ArgumentParser(description=__doc__.strip().split("\n")[0])
ap.add_argument("--write-sql", action="store_true",
                help="ghi thêm kết quả vào schema mining của SQL Server (cần sql/23 và biến SQL_MINING_*, xem mining/sql_writer.py)")
ap.add_argument("--source", choices=["csv", "dw"], default="csv",
                help="nguồn dữ liệu: csv (mặc định, đọc data/) hoặc dw (nối fact_flight với các dimension trong SQL Server)")
args = ap.parse_args()

OUT.mkdir(exist_ok=True)
d = load_flight_features(args.source)                        # chỉ chuyến có arr_delay; đã sắp theo khóa tự nhiên
no_weather = int(d["temp"].isna().sum())
print(f"nguồn dữ liệu: {args.source}; mẫu: {len(d)} chuyến có arr_delay; không ghép được thời tiết: {no_weather} (mô hình xử lý NaN trực tiếp)")

SCHEDULE = ["hour", "dow", "distance"]
CARRIER_ORIGIN = ["carrier", "origin"]
WEATHER = ["temp", "humid", "wind_speed", "precip", "visib"]
CATS = {"carrier", "origin"}

for c in CATS:
    d[c] = d[c].astype("category")

train, test = d[d.month <= 9], d[d.month >= 10]
print(f"huấn luyện (tháng 1-9): {len(train)} chuyến, tỷ lệ trễ {train.y.mean():.4f}; "
      f"kiểm tra (tháng 10-12): {len(test)} chuyến, tỷ lệ trễ {test.y.mean():.4f}")


def fit(cols):
    m = HistGradientBoostingClassifier(max_iter=150, random_state=SEED,
                                       categorical_features=[c in CATS for c in cols])
    return m.fit(train[cols], train.y)


rows = []
for name, cols in [("1. lịch bay (giờ, thứ, khoảng cách)", SCHEDULE),
                   ("2. + hãng, sân bay đi", SCHEDULE + CARRIER_ORIGIN),
                   ("3. + thời tiết", SCHEDULE + CARRIER_ORIGIN + WEATHER)]:
    m = fit(cols)
    p = m.predict_proba(test[cols])[:, 1]
    rows.append({"model": name, "n_features": len(cols), "auc_test": roc_auc_score(test.y, p),
                 "avg_precision_test": average_precision_score(test.y, p),
                 "baseline_late_rate_test": test.y.mean()})
metrics = pd.DataFrame(rows)
print(metrics.round(4).to_string(index=False))

# ---- Permutation importance (mô hình đầy đủ), tính trên tập kiểm tra
ALL = SCHEDULE + CARRIER_ORIGIN + WEATHER
full = fit(ALL)
rng = np.random.RandomState(SEED)
base_auc = roc_auc_score(test.y, full.predict_proba(test[ALL])[:, 1])


def perm_drop(cols, repeats=5):
    """AUC giảm trung bình khi xáo trộn cùng lúc các cột trong 'cols' (giữ nguyên quan hệ giữa chúng)."""
    drops = []
    for _ in range(repeats):
        X = test[ALL].copy()
        idx = rng.permutation(len(X))
        for c in cols:
            X[c] = X[c].values[idx] if c not in CATS else X[c].iloc[idx].values
        drops.append(base_auc - roc_auc_score(test.y, full.predict_proba(X)[:, 1]))
    return float(np.mean(drops)), float(np.std(drops))


imp = []
for c in ALL:
    mu, sd = perm_drop([c])
    imp.append({"feature": c, "group": "thời tiết" if c in WEATHER else "hãng/sân bay" if c in CATS else "lịch bay",
                "auc_drop": mu, "auc_drop_sd": sd})
for name, cols in [("[nhóm] thời tiết (5 cột)", WEATHER), ("[nhóm] hãng + sân bay đi", CARRIER_ORIGIN),
                   ("[nhóm] lịch bay", SCHEDULE)]:
    mu, sd = perm_drop(cols)
    imp.append({"feature": name, "group": "nhóm", "auc_drop": mu, "auc_drop_sd": sd})
imp = pd.DataFrame(imp).sort_values("auc_drop", ascending=False)
print("AUC mô hình đầy đủ:", round(base_auc, 4))
print(imp.round(4).to_string(index=False))

metrics.to_csv(OUT / "model_metrics.csv", index=False)
imp.to_csv(OUT / "feature_importance.csv", index=False)
json.dump({"source": args.source, "n_flights": int(len(d)), "no_weather_match": no_weather,
           "n_train": int(len(train)), "n_test": int(len(test)),
           "late_rate_train": float(train.y.mean()), "late_rate_test": float(test.y.mean()),
           "auc_full": float(base_auc),
           "metrics": json.loads(metrics.to_json(orient="records")),
           "importance": json.loads(imp.to_json(orient="records"))},
          open(OUT / "delay_classifier.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("đã ghi", OUT)

if args.write_sql:
    counts = write_results("mining_delay_classifier.py", {
        "model_metrics": frame_to_rows(metrics.rename(columns={"model": "model_name"})),
        "feature_importance": frame_to_rows(imp.rename(columns={"group": "feature_group"})),
    })
    print("đã ghi vào SQL Server (schema mining):", counts)
