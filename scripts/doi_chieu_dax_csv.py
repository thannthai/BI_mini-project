"""Đối chiếu độc lập: số do mẫu DAX T1..T8 (Power BI) lấy về so với số tính lại từ 5 CSV gốc bằng pandas.

Nguồn pandas không dùng dw, dbt hay DAX nên độc lập với cả hai. Định nghĩa theo CLAUDE.md (đúng giờ: arr_delay < 15; trễ: >= 15;
hủy: dep_time NA; thời tiết nối theo (origin, time_hour); tuổi máy bay = 2013 - planes.year). Chỉ đọc, không ghi vào data/.
Cần `az login`. Chạy từ thư mục gốc dự án:
    .venv/bin/python scripts/doi_chieu_dax_csv.py            # in bảng và ghi docs/DOI_CHIEU_DAX_CSV.md
    .venv/bin/python scripts/doi_chieu_dax_csv.py --khong-ghi
Thoát với mã 1 nếu có số lệch.
"""
import argparse
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from ai.config import nap_cau_hinh  # noqa: E402
from ai.dax_templates import MAU_DAX, danh_muc_dax, nguong_powerbi  # noqa: E402
from ai.powerbi import PowerBI  # noqa: E402

DATASET = "b85123da-a390-447f-a5f6-afe16153a0b7"
DUNG_SAI_TL = 1e-9   # tỷ lệ
DUNG_SAI_PHUT = 1e-6  # độ trễ trung bình
MIN_NHOM = 500


def doc_du_lieu():
    d = GOC / "data"
    f = pd.read_csv(d / "nyc_flights.csv", na_values=["NA"], keep_default_na=False)
    w = pd.read_csv(d / "nyc_weather.csv", na_values=["NA"], keep_default_na=False)
    p = pd.read_csv(d / "nyc_planes.csv", na_values=["NA"], keep_default_na=False)
    f["time_hour"] = pd.to_datetime(f.time_hour)
    w["time_hour"] = pd.to_datetime(w.time_hour)
    f["huy"] = f.dep_time.isna()
    f["co_den"] = f.arr_delay.notna()
    f["tre"] = f.arr_delay >= 15
    f["dung_gio"] = f.co_den & ~f.tre
    f["da_cat_canh"] = f.dep_time.notna()
    f["tre_cat_canh"] = f.da_cat_canh & (f.dep_delay >= 15)
    w = w.drop_duplicates(["origin", "time_hour"])
    f = f.merge(w[["origin", "time_hour", "precip", "visib", "wind_speed"]], on=["origin", "time_hour"], how="left")
    p = p.assign(tuoi=2013 - p.year)[["tailnum", "tuoi"]]
    f = f.merge(p, on="tailnum", how="left")
    f["nhom_tuoi"] = pd.cut(f.tuoi, [-1, 4, 14, 1000], labels=["New", "Medium", "Old"])  # mới < 5, cũ >= 15
    return f


def ti_le(a, b):
    return None if not b else float(a) / float(b)


def kpi_nhom(g):
    return {"n": len(g), "n_cancel": int(g.huy.sum()), "n_arr": int(g.co_den.sum()), "n_ontime": int(g.dung_gio.sum()),
            "n_late": int(g.tre.sum()), "otp": ti_le(g.dung_gio.sum(), g.co_den.sum()), "late": ti_le(g.tre.sum(), g.co_den.sum()),
            "cancel": ti_le(g.huy.sum(), len(g)), "avg": float(g.arr_delay.mean()),
            "dep_late": ti_le(g.tre_cat_canh.sum(), g.da_cat_canh.sum())}


def tham_chieu(f) -> dict:
    """Trả về {mẫu: {id fact: giá trị}} tính bằng pandas."""
    r = {}
    k = kpi_nhom(f)
    r["T1"] = {"n_all": k["n"], "n_cancel": k["n_cancel"], "n_arr": k["n_arr"], "n_ontime": k["n_ontime"], "n_late": k["n_late"],
               "otp_year": k["otp"], "late_rate_year": k["late"], "cancel_rate_year": k["cancel"], "dep_late_rate_year": k["dep_late"],
               "avg_arr_delay": k["avg"], "median_arr_delay": float(f.arr_delay.median()), "p95_arr_delay": float(f.arr_delay.quantile(0.95))}
    t2 = {}
    for m, g in f.groupby("month"):
        x = kpi_nhom(g)
        for ten, khoa in (("n", "n"), ("n_cancel", "n_cancel"), ("n_ontime", "n_ontime"), ("n_late", "n_late"), ("otp", "otp"),
                          ("late", "late"), ("cancel", "cancel"), ("avg", "avg")):
            t2[f"thang{m}_{ten}"] = x[khoa]
    r["T2"] = t2
    t3 = {}
    for hang, g in f[f.origin == "JFK"].groupby("carrier"):
        if len(g) >= MIN_NHOM:
            x = kpi_nhom(g)
            for ten in ("n", "n_ontime", "n_late", "otp", "n_cancel", "cancel"):
                t3[f"jfk_{hang.lower()}_{ten}"] = x[ten]
    r["T3"] = t3
    t4 = {}
    for gio, g in f.groupby("hour"):
        if len(g) >= MIN_NHOM:
            x = kpi_nhom(g)
            for ten in ("n", "n_ontime", "n_late", "otp", "n_cancel", "cancel", "avg"):
                t4[f"gio{gio}_{ten}"] = x[ten]
    r["T4"] = t4
    t5 = {}
    xep = sorted(((d, kpi_nhom(g)) for d, g in f.groupby("dest") if len(g) >= MIN_NHOM and g.co_den.sum()),
                 key=lambda x: (-(x[1]["n_late"] / x[1]["n_arr"]), x[0]))
    for d, x in xep[:5]:
        t5[f"den_{d.lower()}_n"], t5[f"den_{d.lower()}_late"] = x["n"], x["late"]
    t5["so_diem_den_du_dieu_kien"] = len(xep)
    r["T5"] = t5
    t6 = {}
    dk = {"mua": (f.precip.notna(), f.precip > 0),
          "tam_nhin": (f.visib.notna(), f.visib <= 3.0),
          "gio_manh": (f.wind_speed.notna() & (f.wind_speed <= 200), f.wind_speed >= 20.7)}
    for ma, (co_quan_sat, co_yeu_to) in dk.items():
        for co, g in f[co_quan_sat].groupby(co_yeu_to[co_quan_sat]):
            x = kpi_nhom(g)
            h = f"{ma}_{'co' if co else 'khong'}"
            t6[f"{h}_n"], t6[f"{h}_dep_late"], t6[f"{h}_n_cancel"], t6[f"{h}_cancel"] = x["n"], x["dep_late"], x["n_cancel"], x["cancel"]
    t6["n_khong_co_thoi_tiet"] = int((~dk["mua"][0]).sum())
    r["T6"] = t6
    t7 = {}
    for hang, g in f[f.nhom_tuoi.isin(["New", "Old"])].groupby("carrier", observed=True):
        for nhom, gg in g.groupby("nhom_tuoi", observed=True):
            if len(gg) >= MIN_NHOM:
                x = kpi_nhom(gg)
                t7[f"{hang.lower()}_{nhom.lower()}_n"], t7[f"{hang.lower()}_{nhom.lower()}_late"] = x["n"], x["late"]
        mo, cu = g[g.nhom_tuoi == "New"], g[g.nhom_tuoi == "Old"]
        if len(mo) >= MIN_NHOM and len(cu) >= MIN_NHOM:
            t7[f"{hang.lower()}_chenh_cu_moi"] = 100 * (cu.tre.sum() / cu.co_den.sum() - mo.tre.sum() / mo.co_den.sum())
    t7["do_phu_tuoi"] = float(f.nhom_tuoi.notna().mean())
    r["T7"] = t7
    t8 = {}
    ng = f.groupby(["year", "month", "day"])
    ngay = pd.DataFrame({"n": ng.size(), "huy": ng.huy.sum(), "arr": ng.co_den.sum(), "dung": ng.dung_gio.sum()})
    ngay["huy_tl"], ngay["otp"] = ngay.huy / ngay.n, ngay.dung / ngay.arr
    bat_thuong = ngay[(ngay.huy_tl >= 0.10) | (ngay.otp < 0.50)].sort_values(["huy_tl", "otp"], ascending=[False, True])
    t8["so_ngay_bat_thuong"] = len(bat_thuong)
    for ma, (co_quan_sat, co_yeu_to) in {"mua": dk["mua"], "tam_nhin": dk["tam_nhin"], "gio": dk["gio_manh"]}.items():
        t8[f"nen_{ma}"] = float(co_yeu_to[co_quan_sat].mean())
    for (y, m, d), x in bat_thuong.head(10).iterrows():
        t8[f"ngay_{y}_{m:02d}_{d:02d}_huy"], t8[f"ngay_{y}_{m:02d}_{d:02d}_otp"] = x.huy_tl, x.otp
    r["T8"] = t8
    return r


def chay_dax(pbi: PowerBI):
    ng, dm = nguong_powerbi(), danh_muc_dax(pbi)
    ket = {}
    for mau, kw in (("T1", {}), ("T2", {}), ("T3", {"san_bay_di": "JFK", "dm": dm}), ("T4", {}), ("T5", {}), ("T6", {}),
                    ("T7", {"dm": dm}), ("T8", {})):
        ket[mau] = {f["id"]: f["value"] for f in MAU_DAX[mau](pbi, ng, **kw).facts if f["kind"] != "context"}
    return ket


def so_sanh(dax: dict, csv: dict):
    """Chỉ so các id mà pandas có tính. Trả về (số đã so, danh sách lệch, id pandas có mà DAX không có)."""
    so, lech, thieu = 0, [], []
    for i, v_csv in csv.items():
        if i not in dax:
            thieu.append(i)
            continue
        v = dax[i]
        so += 1
        dung_sai = DUNG_SAI_PHUT if i.endswith(("avg", "avg_arr_delay")) else DUNG_SAI_TL
        if i.endswith("_chenh_cu_moi"):
            dung_sai = 1e-7
        ok = v is not None and v_csv is not None and math.isclose(v, v_csv, rel_tol=dung_sai, abs_tol=dung_sai)
        if not ok:
            lech.append((i, v, v_csv))
    return so, lech, thieu


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--khong-ghi", action="store_true", help="chỉ in, không ghi docs/DOI_CHIEU_DAX_CSV.md")
    a = ap.parse_args(argv)
    cfg = nap_cau_hinh(moi_truong={"POWERBI_DATASET_ID": DATASET})
    csv, dax = tham_chieu(doc_du_lieu()), chay_dax(PowerBI(cfg))
    dong, tong_lech = [], 0
    chi_tiet = []
    for mau in ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"):
        so, lech, thieu = so_sanh(dax[mau], csv[mau])
        tong_lech += len(lech) + len(thieu)
        dong.append(f"| {mau} | {so} | {len(lech)} | {len(thieu)} | {'khớp' if not lech and not thieu else 'LỆCH'} |")
        chi_tiet += [f"- {mau} `{i}`: DAX {v!r}, pandas {c!r}" for i, v, c in lech] + [f"- {mau} `{i}`: pandas có, DAX không có" for i in thieu]
    noi_dung = [
        "# Đối chiếu độc lập: DAX (Power BI) so với pandas trên CSV gốc", "",
        f"Sinh tự động bởi `scripts/doi_chieu_dax_csv.py` lúc {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC; không có số nào gõ tay.",
        f"Nguồn DAX: dataset `{DATASET}` (bản Import của TV3). Nguồn đối chứng: 5 CSV trong `data/`, tính bằng pandas, không qua dw hay dbt.",
        f"Dung sai: tỷ lệ {DUNG_SAI_TL:g}, độ trễ trung bình {DUNG_SAI_PHUT:g}; số đếm phải bằng nhau tuyệt đối.", "",
        "| Mẫu | Số giá trị đã so | Lệch | pandas có, DAX không | Kết luận |", "|---|---:|---:|---:|---|", *dong, ""]
    if chi_tiet:
        noi_dung += ["## Chi tiết các chỗ lệch", "", *chi_tiet, ""]
    van_ban = "\n".join(noi_dung)
    print(van_ban)
    if not a.khong_ghi:
        (GOC / "docs" / "DOI_CHIEU_DAX_CSV.md").write_text(van_ban, encoding="utf-8")
    return 1 if tong_lech else 0


if __name__ == "__main__":
    sys.exit(main())
