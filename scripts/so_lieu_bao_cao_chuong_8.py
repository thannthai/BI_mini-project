"""Tính các số liệu và biểu đồ cho Chương 8 (EDA) và các chương sau từ 5 CSV gốc bằng pandas (chỉ đọc, không ghi vào data/).

Mọi con số trong báo cáo ở các mục 8.1 đến 8.5, 9.4, 9.5, 11.1, 11.2 lấy từ tệp JSON do script này sinh ra.
Định nghĩa theo mục 1.5 và 1.4 của báo cáo: đúng giờ arr_delay < 15, trễ >= 15, hủy dep_time NA; ngày bất thường: hủy >= 10% hoặc đúng giờ < 50%.

Chạy từ thư mục gốc dự án:
    .venv/bin/python scripts/so_lieu_bao_cao_chuong_8.py
Kết quả: docs/report/so_lieu/so_lieu_chuong_8.json và các hình docs/report/hinh/hinh_8_*.png
"""
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

GOC = Path(__file__).resolve().parent.parent
DATA = GOC / "data"
RA = GOC / "docs" / "report"
(RA / "so_lieu").mkdir(parents=True, exist_ok=True)
(RA / "hinh").mkdir(parents=True, exist_ok=True)
MIN_NHOM = 500
THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
XANH, DO, XAM = "#2F5597", "#C0392B", "#7F7F7F"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.alpha": 0.25, "figure.dpi": 130})


def doc():
    f = pd.read_csv(DATA / "nyc_flights.csv", na_values=["NA"], keep_default_na=False)
    w = pd.read_csv(DATA / "nyc_weather.csv", na_values=["NA"], keep_default_na=False)
    p = pd.read_csv(DATA / "nyc_planes.csv", na_values=["NA"], keep_default_na=False)
    al = pd.read_csv(DATA / "nyc_airlines.csv", na_values=["NA"], keep_default_na=False)
    ap = pd.read_csv(DATA / "nyc_airports.csv", na_values=["NA"], keep_default_na=False)
    f["time_hour"] = pd.to_datetime(f.time_hour)
    w["time_hour"] = pd.to_datetime(w.time_hour)
    f["huy"] = f.dep_time.isna()
    f["co_den"] = f.arr_delay.notna()
    f["tre"] = f.arr_delay >= 15
    f["dung_gio"] = f.co_den & ~f.tre
    f["da_cat_canh"] = f.dep_time.notna()
    f["tre_cc"] = f.da_cat_canh & (f.dep_delay >= 15)
    f["ngay"] = pd.to_datetime(dict(year=f.year, month=f.month, day=f.day))
    f["thu"] = f.ngay.dt.day_of_week
    w = w.drop_duplicates(["origin", "time_hour"])
    f = f.merge(w[["origin", "time_hour", "precip", "visib", "wind_speed"]], on=["origin", "time_hour"], how="left")
    pl = p.assign(tuoi=2013 - p.year)[["tailnum", "tuoi"]]
    f = f.merge(pl, on="tailnum", how="left")
    f["nhom_tuoi"] = pd.cut(f.tuoi, [-1, 4, 14, 1000], labels=["Mới", "Trung bình", "Cũ"])
    return f, w, p, al, ap


def tl(a, b):
    return None if not b else float(a) / float(b)


def kpi(g):
    return {"n": int(len(g)), "huy": tl(g.huy.sum(), len(g)), "dung_gio": tl(g.dung_gio.sum(), g.co_den.sum()),
            "tre": tl(g.tre.sum(), g.co_den.sum()), "tre_cc": tl(g.tre_cc.sum(), g.da_cat_canh.sum()),
            "tb_dep": float(g.dep_delay.mean()), "tb_arr": float(g.arr_delay.mean()), "n_huy": int(g.huy.sum()),
            "n_co_den": int(g.co_den.sum())}


def thong_ke(s):
    q = s.quantile([0.01, 0.05, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
    return {"n": int(s.count()), "tb": float(s.mean()), "do_lech": float(s.std()), "min": float(s.min()), "p1": float(q[0.01]),
            "p5": float(q[0.05]), "p25": float(q[0.25]), "trung_vi": float(q[0.5]), "p75": float(q[0.75]), "p90": float(q[0.9]),
            "p95": float(q[0.95]), "p99": float(q[0.99]), "max": float(s.max()), "do_xien": float(s.skew()),
            "som": tl((s < 0).sum(), len(s)), "tu_15": tl((s >= 15).sum(), len(s)), "tu_60": tl((s >= 60).sum(), len(s)),
            "tu_120": tl((s >= 120).sum(), len(s)), "tu_180": tl((s >= 180).sum(), len(s)), "n_tu_180": int((s >= 180).sum())}


def ci_hieu(p1, n1, p2, n2):
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    d = 100 * (p1 - p2)
    return d, d - 196 * se, d + 196 * se


def main():
    f, w, p, al, ap = doc()
    ten_hang = dict(zip(al.carrier, al.name))
    ra = {"tong_chuyen": int(len(f))}

    # ---- 8.1 phân bố độ trễ
    ra["dep"], ra["arr"] = thong_ke(f.dep_delay.dropna()), thong_ke(f.arr_delay.dropna())
    ra["trang_thai"] = {"dung_gio": int(f.dung_gio.sum()), "tre": int(f.tre.sum()), "huy": int(f.huy.sum()),
                        "khong_den": int((f.da_cat_canh & ~f.co_den).sum())}
    ra["kpi_nam"] = kpi(f)
    ra["kpi_nam"]["trung_vi_arr"] = float(f.arr_delay.median())
    ra["kpi_nam"]["p95_arr"] = float(f.arr_delay.quantile(0.95))
    ra["tu_p95_tro_len"] = {"n": int((f.arr_delay > ra["kpi_nam"]["p95_arr"]).sum()), "mau": int(f.co_den.sum())}

    # ---- 8.2 theo thời gian
    ra["thang"] = {int(m): kpi(g) for m, g in f.groupby("month")}
    ra["thu"] = {THU[int(t)]: kpi(g) for t, g in f.groupby("thu")}
    gio = {int(h): kpi(g) for h, g in f.groupby("hour") if len(g) >= MIN_NHOM}
    ra["gio"] = gio
    ra["gio_it_chuyen"] = {int(h): int(len(g)) for h, g in f.groupby("hour") if len(g) < MIN_NHOM}
    ra["gio_cao_nhat_trong_dep"] = max(gio.items(), key=lambda x: x[1]["tre_cc"])[0]
    ra["gio_cao_nhat_tb_dep"] = max(gio.items(), key=lambda x: x[1]["tb_dep"])[0]

    # ---- 8.3 hãng, sân bay đi, điểm đến
    hang = {c: {**kpi(g), "ten": ten_hang.get(c, c)} for c, g in f.groupby("carrier")}
    ra["hang"] = hang
    ra["san_bay_di"] = {o: kpi(g) for o, g in f.groupby("origin")}
    den = {d: kpi(g) for d, g in f.groupby("dest") if len(g) >= MIN_NHOM and g.co_den.sum()}
    ra["so_diem_den"] = int(f.dest.nunique())
    ra["so_diem_den_du"] = len(den)
    xep = sorted(den.items(), key=lambda x: -x[1]["tre"])
    ra["den_tre_nhieu"] = [{"ma": d, **v} for d, v in xep[:5]]
    ra["den_tre_it"] = [{"ma": d, **v} for d, v in xep[-5:][::-1]]
    ra["tre_chung_den"] = tl(sum(v["tre"] * v["n_co_den"] for v in den.values()), sum(v["n_co_den"] for v in den.values()))
    q2 = {}
    for o, go in f.groupby("origin"):
        t = {c: kpi(g) for c, g in go.groupby("carrier") if len(g) >= MIN_NHOM and g.co_den.sum()}
        cao, thap = max(t.items(), key=lambda x: x[1]["dung_gio"]), min(t.items(), key=lambda x: x[1]["dung_gio"])
        q2[o] = {"so_hang": len(t), "cao": {"hang": cao[0], "dung_gio": cao[1]["dung_gio"], "n_co_den": cao[1]["n_co_den"]},
                 "thap": {"hang": thap[0], "dung_gio": thap[1]["dung_gio"], "n_co_den": thap[1]["n_co_den"]}}
    ra["hang_theo_san_bay"] = q2

    # ---- 8.4 outlier
    dd, aa = f.dep_delay.dropna(), f.arr_delay.dropna()

    def iqr(s):
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        return {"q1": float(q1), "q3": float(q3), "can_duoi": float(lo), "can_tren": float(hi), "n": int(((s < lo) | (s > hi)).sum()),
                "ti_le": tl(((s < lo) | (s > hi)).sum(), len(s)), "n_tren": int((s > hi).sum()), "n_duoi": int((s < lo).sum())}
    ra["iqr"] = {"dep": iqr(dd), "arr": iqr(aa)}
    imax = f.loc[f.arr_delay.idxmax()]
    ra["tre_cuc_lon"] = {"dep_tu_180": int((dd >= 180).sum()), "arr_tu_180": int((aa >= 180).sum()),
                         "dep_tu_300": int((dd >= 300).sum()), "arr_tu_300": int((aa >= 300).sum()),
                         "dep_max": float(dd.max()), "arr_max": float(aa.max()),
                         "chuyen_arr_max": {"hang": imax.carrier, "so_hieu": int(imax.flight), "ngay": str(imax.ngay.date()), "origin": imax.origin}}
    ra["som"] = {"dep_am": int((dd < 0).sum()), "arr_am": int((aa < 0).sum()), "dep_min": float(dd.min()), "arr_min": float(aa.min()),
                 "dep_am_ti_le": tl((dd < 0).sum(), len(dd)), "arr_am_ti_le": tl((aa < 0).sum(), len(aa))}
    ws = w.wind_speed.dropna().sort_values(ascending=False)
    wf = f.merge(w[["origin", "time_hour", "wind_speed"]].rename(columns={"wind_speed": "w2"}), on=["origin", "time_hour"], how="left")
    ra["thoi_tiet_ngoai_le"] = {"wind_max": float(ws.iloc[0]), "wind_ke_tiep": float(ws.iloc[1]), "n_tren_200": int((w.wind_speed > 200).sum()),
                                "chuyen_bi_anh_huong": int((wf.w2 > 200).sum()), "precip_max": float(w.precip.max()),
                                "visib_min": float(w.visib.min()), "visib_max": float(w.visib.max()), "temp_min": float(w.temp.min()),
                                "temp_max": float(w.temp.max()), "humid_min": float(w.humid.min()), "humid_max": float(w.humid.max())}

    # ---- 8.5 giả thuyết và 9.4
    # H1: đỉnh trễ cất cánh theo giờ của từng sân bay
    h1 = {}
    for o, go in f.groupby("origin"):
        t = {int(h): kpi(g) for h, g in go.groupby("hour") if len(g) >= MIN_NHOM}
        cao = max(t.items(), key=lambda x: x[1]["tre_cc"])
        huy = max(t.items(), key=lambda x: x[1]["huy"])
        h1[o] = {"gio_tre_cao": cao[0], "tre_cc": cao[1]["tre_cc"], "n": cao[1]["n"], "gio_huy_cao": huy[0], "huy": huy[1]["huy"]}
    ra["H1"] = h1
    # H2: thời tiết
    dk = {"mua": (f.precip.notna(), f.precip > 0), "tam_nhin": (f.visib.notna(), f.visib <= 3.0),
          "gio_manh": (f.wind_speed.notna() & (f.wind_speed <= 200), f.wind_speed >= 20.7)}
    h2 = {}
    for ten, (qs, co) in dk.items():
        g = f[qs]
        c, k = g[co[qs]], g[~co[qs]]
        h2[ten] = {"co": kpi(c), "khong": kpi(k), "chenh_tre_cc_pp": 100 * (kpi(c)["tre_cc"] - kpi(k)["tre_cc"]),
                   "chenh_huy_pp": 100 * (kpi(c)["huy"] - kpi(k)["huy"]), "n_hop_le": int(len(g)), "n_thieu": int(len(f) - len(g)),
                   "ti_le_co": tl(len(c), len(g))}
    ra["H2"] = h2
    # H3: tuổi máy bay
    h3 = {}
    for c in ("DL", "UA", "US", "WN"):
        g = f[f.carrier == c]
        mo, cu = g[g.nhom_tuoi == "Mới"], g[g.nhom_tuoi == "Cũ"]
        d, lo, hi = ci_hieu(cu.tre.sum() / cu.co_den.sum(), cu.co_den.sum(), mo.tre.sum() / mo.co_den.sum(), mo.co_den.sum())
        h3[c] = {"n_moi": int(len(mo)), "n_cu": int(len(cu)), "chenh_pp": d, "ci_thap": lo, "ci_cao": hi,
                 "tre_moi": tl(mo.tre.sum(), mo.co_den.sum()), "tre_cu": tl(cu.tre.sum(), cu.co_den.sum())}
    ra["H3"] = h3
    ra["tuoi"] = {"co_tuoi": int(f.nhom_tuoi.notna().sum()), "ti_le_phu": tl(f.nhom_tuoi.notna().sum(), len(f)),
                  "moi": int((f.nhom_tuoi == "Mới").sum()), "tb": int((f.nhom_tuoi == "Trung bình").sum()), "cu": int((f.nhom_tuoi == "Cũ").sum()),
                  "khong_tuoi": int(f.nhom_tuoi.isna().sum())}
    ra["thieu_tuoi_theo_hang"] = {c: tl(g.nhom_tuoi.isna().sum(), len(g)) for c, g in f.groupby("carrier") if c in ("MQ", "AA")}
    # H4 / Q8: ngày bất thường
    ng = f.groupby("ngay")
    ngay = pd.DataFrame({"n": ng.size(), "huy": ng.huy.sum(), "arr": ng.co_den.sum(), "dung": ng.dung_gio.sum()})
    ngay["huy_tl"], ngay["otp"] = ngay.huy / ngay.n, ngay.dung / ngay.arr
    ngay["bt"] = (ngay.huy_tl >= 0.10) | (ngay.otp < 0.50)
    f["ngay_bt"] = f.ngay.map(ngay.bt)
    bt, th = f[f.ngay_bt], f[~f.ngay_bt]
    ra["Q8"] = {"so_ngay": int(ngay.bt.sum()), "tong_ngay": int(len(ngay)), "chuyen_bt": int(len(bt)), "ti_le_chuyen": tl(len(bt), len(f)),
                "huy_bt": int(bt.huy.sum()), "ti_le_huy": tl(bt.huy.sum(), f.huy.sum()), "otp_bt": tl(bt.dung_gio.sum(), bt.co_den.sum()),
                "otp_th": tl(th.dung_gio.sum(), th.co_den.sum()), "chi_huy": int(((ngay.huy_tl >= 0.10) & ~(ngay.otp < 0.50)).sum()),
                "chi_dung_gio": int((~(ngay.huy_tl >= 0.10) & (ngay.otp < 0.50)).sum()), "ca_hai": int(((ngay.huy_tl >= 0.10) & (ngay.otp < 0.50)).sum())}
    wt = f[f.precip.notna()]
    ra["Q8"]["thoi_tiet"] = {k: {"bt": tl(wt[wt.ngay_bt][c].sum() if False else (wt[wt.ngay_bt].eval(e)).sum(), len(wt[wt.ngay_bt])),
                                 "th": tl((wt[~wt.ngay_bt].eval(e)).sum(), len(wt[~wt.ngay_bt]))}
                             for k, c, e in (("mua", None, "precip > 0"), ("tam_nhin", None, "visib <= 3"), ("gio_manh", None, "wind_speed >= 20.7"))}
    minh_hoa = {}
    for d in ("2013-02-08", "2013-02-09", "2013-03-06", "2013-12-14", "2013-01-16"):
        g = f[f.ngay == pd.Timestamp(d)]
        gw = g[g.precip.notna()]
        minh_hoa[d] = {"n": int(len(g)), "huy": tl(g.huy.sum(), len(g)), "otp": tl(g.dung_gio.sum(), g.co_den.sum()),
                       "mua": tl((gw.precip > 0).sum(), len(gw)), "tam_nhin": tl((gw.visib <= 3).sum(), len(gw)),
                       "gio_manh": tl((gw.wind_speed >= 20.7).sum(), len(gw)), "gio_tb": float(gw.wind_speed.mean())}
    ra["Q8"]["ngay_minh_hoa"] = minh_hoa
    ra["Q8"]["ti_so_thoi_tiet"] = {k: ra["Q8"]["thoi_tiet"][k]["bt"] / ra["Q8"]["thoi_tiet"][k]["th"] for k in ra["Q8"]["thoi_tiet"]}
    top = ngay[ngay.bt].sort_values(["huy_tl", "otp"], ascending=[False, True]).head(10)
    ra["Q8"]["top10_huy"] = [{"ngay": str(i.date()), "huy": float(r.huy_tl), "otp": float(r.otp), "n": int(r.n)} for i, r in top.iterrows()]
    hh = {}
    for c, g in bt.groupby("carrier"):
        hh[c] = int(g.huy.sum())
    ra["Q8"]["huy_theo_hang"] = dict(sorted(hh.items(), key=lambda x: -x[1])[:5])

    # ---- 11.2 độ phủ dữ liệu
    ra["do_phu"] = {"thieu_thoi_tiet": int(f.precip.isna().sum()), "thieu_tailnum": int(f.tailnum.isna().sum()),
                    "tailnum_khong_khop": int((f.tailnum.notna() & ~f.tailnum.isin(p.tailnum)).sum()),
                    "dest_khong_co_trong_airports": int((~f.dest.isin(ap.faa)).sum()),
                    "wind_gust_thieu": tl(w.wind_gust.isna().sum(), len(w)), "pressure_thieu": tl(w.pressure.isna().sum(), len(w)),
                    "planes_speed_thieu": tl(p.speed.isna().sum(), len(p)), "dep_cuoi_nam_khong_tt": int(f[f.precip.isna()].time_hour.max() >= pd.Timestamp("2013-12-30", tz="UTC"))}
    ra["khong_den"] = {"n": int((f.da_cat_canh & ~f.co_den).sum()), "co_arr_time": int((f.da_cat_canh & ~f.co_den & f.arr_time.notna()).sum()),
                       "co_air_time": int((f.da_cat_canh & ~f.co_den & f.air_time.notna()).sum())}

    # ---- hình
    h = RA / "hinh"
    fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.4))
    for a, s, t, mau in ((ax[0], dd, "Độ trễ cất cánh (phút)", XANH), (ax[1], aa, "Độ trễ khi đến (phút)", DO)):
        v = s[(s >= s.quantile(0.01)) & (s <= s.quantile(0.99))]
        a.hist(v, bins=np.arange(v.min(), v.max() + 5, 5), color=mau, alpha=0.85)
        a.axvline(s.median(), color="black", ls="--", lw=1, label=f"trung vị {s.median():.0f}")
        a.axvline(15, color=XAM, ls=":", lw=1.2, label="ngưỡng 15 phút")
        a.set_title(t); a.set_xlabel("phút (hiển thị từ phân vị 1 đến 99)"); a.set_ylabel("số chuyến"); a.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(h / "hinh_8_1_phan_bo_tre.png"); plt.close(fig)

    m = pd.DataFrame(ra["thang"]).T
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    ax.plot(m.index.astype(int), 100 * m.tre, "o-", color=DO, label="Tỷ lệ trễ khi đến (%)")
    ax.plot(m.index.astype(int), 100 * m.huy, "s-", color=XANH, label="Tỷ lệ hủy (%)")
    ax.set_xticks(range(1, 13)); ax.set_xlabel("Tháng"); ax.set_ylabel("%"); ax.legend(); ax.set_title("Tỷ lệ trễ và hủy theo tháng, năm 2013")
    fig.tight_layout(); fig.savefig(h / "hinh_8_2_theo_thang.png"); plt.close(fig)

    g = pd.DataFrame(ra["gio"]).T
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    ax.bar(g.index.astype(int), 100 * g.tre_cc, color=XANH, alpha=0.9)
    ax.set_xlabel("Giờ cất cánh theo lịch"); ax.set_ylabel("Tỷ lệ trễ cất cánh (%)"); ax.set_title("Tỷ lệ trễ cất cánh theo giờ (chỉ các giờ từ 500 chuyến)")
    fig.tight_layout(); fig.savefig(h / "hinh_8_2_theo_gio.png"); plt.close(fig)

    hg = pd.DataFrame(ra["hang"]).T.sort_values("dung_gio")
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    ax.barh(hg.index, 100 * hg.dung_gio.astype(float), color=XANH, alpha=0.9)
    for i, (c, r) in enumerate(hg.iterrows()):
        ax.text(100 * r.dung_gio + 0.4, i, f"{int(r.n):,}".replace(",", "."), va="center", fontsize=7.5, color=XAM)
    ax.axvline(100 * ra["kpi_nam"]["dung_gio"], color=DO, ls="--", lw=1, label="mức cả năm")
    ax.set_xlabel("Tỷ lệ đúng giờ (%); số bên phải là số chuyến"); ax.set_title("Tỷ lệ đúng giờ theo hãng"); ax.legend(loc="lower right")
    ax.set_xlim(60, 100); fig.tight_layout(); fig.savefig(h / "hinh_8_3_theo_hang.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.boxplot([dd, aa], tick_labels=["Độ trễ cất cánh", "Độ trễ khi đến"], showfliers=True, orientation="horizontal",
               flierprops=dict(marker=".", markersize=2, alpha=0.25, markeredgecolor=XAM))
    ax.axvline(180, color=DO, ls="--", lw=1.2, label="ngưỡng cực lớn 180 phút")
    ax.set_xlabel("phút"); ax.legend(); ax.set_title("Phân bố độ trễ và các giá trị ngoài hộp")
    fig.tight_layout(); fig.savefig(h / "hinh_8_4_boxplot.png"); plt.close(fig)

    # hình data mining từ mining/output
    mo = GOC / "mining" / "output"
    ks = pd.read_csv(mo / "k_selection.csv")
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
    ax[0].plot(ks.k, ks.inertia, "o-", color=XANH); ax[0].set_title("Elbow (tổng bình phương trong nhóm)"); ax[0].set_xlabel("số nhóm k")
    ax[1].plot(ks.k, ks.silhouette, "o-", color=DO); ax[1].axvspan(2.5, 6.5, color=XAM, alpha=0.12, label="k được xét (3 đến 6)")
    ax[1].set_title("Silhouette"); ax[1].set_xlabel("số nhóm k"); ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(h / "hinh_8_7_chon_k.png"); plt.close(fig)
    cp = pd.read_csv(mo / "cluster_profile.csv")
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    ax[0].bar(cp.cluster.astype(str), 100 * cp.late_rate, color=DO, alpha=0.9)
    ax[0].axhline(100 * ra["kpi_nam"]["tre"], color="black", ls="--", lw=1, label="mức cả năm")
    ax[0].set_title("Tỷ lệ trễ theo nhóm (%)"); ax[0].set_xlabel("nhóm"); ax[0].legend(fontsize=8)
    ax[1].bar(cp.cluster.astype(str), cp.days, color=XANH, alpha=0.9)
    for i, r in cp.iterrows():
        ax[1].text(i, r.days + 2, f"{int(r.q8_anomaly_days)} ngày Q8", ha="center", fontsize=8, color=XAM)
    ax[1].set_title("Số ngày mỗi nhóm (kèm số ngày Q8)"); ax[1].set_xlabel("nhóm")
    fig.tight_layout(); fig.savefig(h / "hinh_8_7_ho_so_nhom.png"); plt.close(fig)
    fi = pd.read_csv(mo / "feature_importance.csv")
    fi = fi[fi.group == "nhóm"].sort_values("auc_drop")
    fig, ax = plt.subplots(figsize=(7, 2.6))
    ax.barh(fi.feature, fi.auc_drop, xerr=fi.auc_drop_sd, color=XANH, alpha=0.9)
    ax.set_xlabel("AUC giảm khi xáo trộn nhóm yếu tố (trên tập kiểm tra)"); ax.set_title("Mức quan trọng theo nhóm yếu tố")
    fig.tight_layout(); fig.savefig(h / "hinh_8_8_muc_quan_trong.png"); plt.close(fig)
    dc = pd.read_csv(mo / "day_cluster.csv")
    ra["day_cluster_cot"] = list(dc.columns)
    # Mục 7.5: viết lại logic của model mart_day_features bằng pandas rồi so từng ngày với day_cluster.csv do script mining tính
    wm = w[w.wind_speed.isna() | (w.wind_speed <= 200)].copy() if "year" in w.columns else None
    if wm is None:
        wr = pd.read_csv(DATA / "nyc_weather.csv", na_values=["NA"], keep_default_na=False)
        wm = wr[wr.wind_speed.isna() | (wr.wind_speed <= 200)].copy()
    wm["ngay"] = pd.to_datetime(dict(year=wm.year, month=wm.month, day=wm.day))
    gw = wm.groupby("ngay")
    mart = pd.DataFrame({"flights": ng.size(), "cancel_rate": ng.huy.mean(), "late_rate": ng.tre.sum() / ng.co_den.sum(),
                         "rain_share": gw.apply(lambda x: (x.precip.dropna() > 0).mean()), "visib_mean": gw.visib.mean(), "wind_mean": gw.wind_speed.mean()})
    dcx = dc.assign(date=pd.to_datetime(dc["date"])).set_index("date")
    jn = dcx.join(mart, rsuffix="_mart", how="left")
    ra["mart_vs_csv"] = {"ngay_mart": int(len(mart)), "ngay_co_thoi_tiet": int(mart.rain_share.notna().sum()),
                         "ngay_thieu_thoi_tiet": [str(d.date()) for d in mart[mart.rain_share.isna()].index], "tong_chuyen_mart": int(mart.flights.sum()),
                         "ngay_trong_csv": int(len(dcx)), "tong_chuyen_csv": int(dcx.flights.sum()),
                         "lech_toi_da": {c: float((jn[c] - jn[c + "_mart"]).abs().max()) for c in ("flights", "cancel_rate", "late_rate", "rain_share", "visib_mean", "wind_mean")}}

    (RA / "so_lieu" / "so_lieu_chuong_8.json").write_text(json.dumps(ra, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print("đã ghi so_lieu_chuong_8.json và", len(list(h.glob('hinh_8_*.png'))), "hình")


if __name__ == "__main__":
    main()
