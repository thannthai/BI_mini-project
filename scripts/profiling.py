"""Profiling 5 file CSV trong data/ (nycflights13).

Chạy: python3 scripts/profiling.py
Kết quả in ra stdout (dạng Markdown). Script chỉ đọc data/, không ghi gì vào đó.
Mọi số liệu trong docs/data_profiling.md lấy từ output của script này.
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FILES = ["flights", "weather", "planes", "airports", "airlines"]
NATURAL_KEY = ["year", "month", "day", "carrier", "flight", "origin", "sched_dep_time"]
LATE_THRESHOLD = 15  # phút, theo mục 1.5 của report_outline.md
LOCAL_TZ = "America/New_York"


def load(name: str) -> pd.DataFrame:
    # Chỉ coi chuỗi "NA" là thiếu; tắt các giá trị NA mặc định của pandas
    # để không vô tình biến chuỗi khác (vd. "", "null") thành NA
    df = pd.read_csv(
        DATA_DIR / f"nyc_{name}.csv",
        na_values=["NA"],
        keep_default_na=False,
    )
    if "time_hour" in df.columns:
        df["time_hour"] = pd.to_datetime(df["time_hour"], utc=True)
    return df


def n(x) -> str:
    return f"{int(x):,}"


def pct(part, whole) -> str:
    return f"{100 * part / whole:.2f}%" if whole else "n/a"


def table(rows, headers):
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")
    print()


def h(title: str):
    print(f"\n## {title}\n")


# ---------------------------------------------------------------------------
# 1. Tổng quan từng file
# ---------------------------------------------------------------------------
def overview(dfs: dict):
    h("1. Tổng quan từng file")
    rows = []
    for k, d in dfs.items():
        # Đọc text thô để biết cấu hình Flat File Source của SSIS: ký tự ngoài ASCII, trường có dấu ngoặc kép
        raw = (DATA_DIR / f"nyc_{k}.csv").read_text(encoding="utf-8").splitlines()[1:]
        non_ascii = sum(any(ord(ch) > 127 for ch in line) for line in raw)
        quoted = sum('"' in line for line in raw)
        rows.append([f"nyc_{k}.csv", n(len(d)), len(d.columns), n(d.duplicated().sum()), n(non_ascii), n(quoted)])
    table(rows, ["File", "Số dòng", "Số cột", "Dòng trùng hoàn toàn", "Dòng có ký tự ngoài ASCII", "Dòng có dấu ngoặc kép"])
    for name, df in dfs.items():
        print(f"### nyc_{name}.csv\n")
        rows = []
        for col in df.columns:
            s = df[col]
            na = s.isna().sum()
            # Chuỗi rỗng không bị coi là NA vì keep_default_na=False, đếm riêng
            empty = (s == "").sum() if s.dtype == object or pd.api.types.is_string_dtype(s) else 0
            if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
                lo, hi = s.min(), s.max()
            else:
                lo = hi = ""
            rows.append([col, str(s.dtype), n(na), pct(na, len(df)), n(empty), lo, hi, n(s.nunique())])
        table(rows, ["Cột", "Kiểu", "NA", "% NA", "Chuỗi rỗng", "Min", "Max", "Số giá trị khác nhau"])


# ---------------------------------------------------------------------------
# 2. Natural key của flights
# ---------------------------------------------------------------------------
def natural_key(f: pd.DataFrame):
    h("2. Natural key của flights")
    candidates = [
        NATURAL_KEY,
        NATURAL_KEY + ["dest"],
        NATURAL_KEY + ["tailnum"],
        NATURAL_KEY + ["dest", "tailnum"],
        ["carrier", "flight", "origin", "time_hour"],
        ["carrier", "flight", "time_hour"],
        ["year", "month", "day", "carrier", "flight"],
    ]
    rows = []
    for key in candidates:
        # dropna=False để NA trong tailnum vẫn tính là một giá trị
        dup_rows = f.duplicated(subset=key, keep=False).sum()
        dup_groups = f[f.duplicated(subset=key, keep=False)].groupby(key, dropna=False).ngroups
        rows.append([", ".join(key), n(dup_rows), n(dup_groups), "có" if dup_rows == 0 else "không"])
    table(rows, ["Khóa thử", "Số dòng nằm trong nhóm trùng", "Số nhóm trùng", "Unique?"])

    dups = f[f.duplicated(subset=NATURAL_KEY, keep=False)].sort_values(NATURAL_KEY)
    if len(dups):
        print("Ví dụ dòng trùng theo natural key gốc (tối đa 6 dòng):\n")
        cols = NATURAL_KEY + ["dep_time", "dest", "tailnum"]
        table(dups[cols].head(6).values.tolist(), cols)


# ---------------------------------------------------------------------------
# 3. Trạng thái chuyến (mục 1.5)
# ---------------------------------------------------------------------------
def flight_status(f: pd.DataFrame) -> pd.Series:
    status = pd.Series("on_time", index=f.index)
    status[f["arr_delay"] >= LATE_THRESHOLD] = "late"
    status[f["dep_time"].notna() & f["arr_delay"].isna()] = "departed_no_arrival"
    status[f["dep_time"].isna()] = "cancelled"
    return status


def status_section(f: pd.DataFrame):
    h("3. Trạng thái chuyến (mục 1.5)")
    status = flight_status(f)
    counts = status.value_counts()
    order = ["on_time", "late", "departed_no_arrival", "cancelled"]
    table([[s, n(counts.get(s, 0)), pct(counts.get(s, 0), len(f))] for s in order], ["Trạng thái", "Số chuyến", "Tỷ lệ"])

    has_arr = f["arr_delay"].notna()
    print(f"Chuyến có arr_delay (mẫu số tỷ lệ đúng giờ): {n(has_arr.sum())}")
    print(f"Tỷ lệ đúng giờ trên mẫu số này: {pct((status == 'on_time').sum(), has_arr.sum())}\n")

    # Kiểm tra chéo: hủy (dep_time NA) nhưng vẫn có dữ liệu khác?
    cancelled = f[status == "cancelled"]
    table(
        [[c, n(cancelled[c].notna().sum())] for c in ["dep_delay", "arr_time", "arr_delay", "air_time", "tailnum"]],
        ["Cột (trong nhóm hủy)", "Số dòng có giá trị"],
    )

    g = f[status == "departed_no_arrival"]
    print(f"### Nhóm cất cánh nhưng thiếu arr_delay: {n(len(g))} chuyến\n")
    table(
        [[c, n(g[c].notna().sum()), pct(g[c].notna().sum(), len(g))] for c in ["dep_delay", "arr_time", "air_time", "tailnum"]],
        ["Cột", "Số dòng có giá trị", "Tỷ lệ"],
    )
    by_carrier = pd.DataFrame({"so_chuyen": g["carrier"].value_counts()})
    by_carrier["tong_chuyen_hang"] = f["carrier"].value_counts().reindex(by_carrier.index)
    by_carrier["ty_le"] = [pct(a, b) for a, b in zip(by_carrier["so_chuyen"], by_carrier["tong_chuyen_hang"])]
    print("Theo hãng (tỷ lệ = trên tổng chuyến của hãng):\n")
    table([[i, n(r.so_chuyen), n(r.tong_chuyen_hang), r.ty_le] for i, r in by_carrier.iterrows()],
          ["Hãng", "Số chuyến", "Tổng chuyến của hãng", "Tỷ lệ"])
    by_month = g["month"].value_counts().sort_index()
    print("Theo tháng:\n")
    table([[m, n(c)] for m, c in by_month.items()], ["Tháng", "Số chuyến"])


# ---------------------------------------------------------------------------
# 4. Tính nhất quán và phân bố độ trễ
# ---------------------------------------------------------------------------
def hhmm_to_min(s: pd.Series) -> pd.Series:
    return (s // 100) * 60 + (s % 100)


def consistency(f: pd.DataFrame):
    h("4. Tính nhất quán và phân bố độ trễ")
    rows = []
    for col in ["dep_time", "sched_dep_time", "arr_time", "sched_arr_time"]:
        s = f[col].dropna()
        hh, mm = s // 100, s % 100
        invalid = ((hh > 24) | (mm > 59) | (s < 0)).sum()
        is_2400 = (s == 2400).sum()
        rows.append([col, n(len(s)), n(invalid), n(is_2400), s.min(), s.max()])
    table(rows, ["Cột", "Số giá trị", "HHMM không hợp lệ", "Bằng 2400", "Min", "Max"])

    # dep_delay so với dep_time - sched_dep_time (đổi HHMM sang phút)
    d = f[f["dep_time"].notna() & f["dep_delay"].notna()]
    diff = hhmm_to_min(d["dep_time"]) - hhmm_to_min(d["sched_dep_time"])
    exact = (diff == d["dep_delay"]).sum()
    wrapped = ((diff != d["dep_delay"]) & ((diff - d["dep_delay"]) % 1440 == 0)).sum()
    other = len(d) - exact - wrapped
    table(
        [["Khớp trực tiếp", n(exact), pct(exact, len(d))],
         ["Khớp khi cộng/trừ 24 giờ (qua nửa đêm)", n(wrapped), pct(wrapped, len(d))],
         ["Không khớp", n(other), pct(other, len(d))]],
        ["dep_delay so với dep_time - sched_dep_time", "Số chuyến", "Tỷ lệ"],
    )

    a = f[f["arr_time"].notna() & f["dep_time"].notna()]
    overnight = (a["arr_time"] < a["dep_time"]).sum()
    print(f"Chuyến có arr_time < dep_time: {n(overnight)} / {n(len(a))} ({pct(overnight, len(a))})\n")


def arr_time_timezone(f: pd.DataFrame, ap: pd.DataFrame):
    # Nếu arr_time là giờ địa phương nơi đến thì (arr_time - dep_time) - air_time
    # sẽ lệch theo múi giờ của sân bay đến; nếu là giờ New York thì không lệch theo tz
    print("### arr_time theo giờ nơi đi hay nơi đến?\n")
    d = f[f["arr_time"].notna() & f["dep_time"].notna() & f["air_time"].notna()]
    d = d.merge(ap[["faa", "tz"]], left_on="dest", right_on="faa", how="inner")
    elapsed = (hhmm_to_min(d["arr_time"]) - hhmm_to_min(d["dep_time"])) % 1440
    d = d.assign(gap=elapsed - d["air_time"])
    g = d.groupby("tz")["gap"].agg(["size", "median"]).reset_index()
    table([[int(r.tz), n(r["size"]), f"{r['median']:.0f}"] for _, r in g.iterrows()],
          ["tz sân bay đến (giờ so với UTC)", "Số chuyến", "Trung vị (arr_time - dep_time) - air_time (phút)"])

    # Kiểm tra cột hour/minute có đúng là tách từ sched_dep_time
    hm_ok = ((f["hour"] == f["sched_dep_time"] // 100) & (f["minute"] == f["sched_dep_time"] % 100)).sum()
    print(f"hour/minute khớp sched_dep_time: {n(hm_ok)} / {n(len(f))}\n")

    rows = []
    for col in ["dep_delay", "arr_delay"]:
        s = f[col].dropna()
        q1, q3 = s.quantile([0.25, 0.75])
        fence = q3 + 1.5 * (q3 - q1)
        rows.append([
            col, n(len(s)), f"{s.mean():.2f}", f"{s.median():.0f}", f"{s.quantile(0.95):.0f}",
            f"{s.quantile(0.99):.0f}", s.min(), s.max(),
            f"{n((s < 0).sum())} ({pct((s < 0).sum(), len(s))})",
            f"{fence:.1f}", f"{n((s > fence).sum())} ({pct((s > fence).sum(), len(s))})",
            f"{n((s >= 180).sum())} ({pct((s >= 180).sum(), len(s))})",
            f"{n((s >= 600).sum())} ({pct((s >= 600).sum(), len(s))})",
        ])
    table(rows, ["Cột (phút)", "Số giá trị", "Trung bình", "Trung vị", "P95", "P99", "Min", "Max",
                 "Giá trị âm", "Ngưỡng IQR trên", "Vượt ngưỡng IQR", ">= 180 phút", ">= 600 phút"])

    top = f.nlargest(5, "dep_delay")[["year", "month", "day", "carrier", "flight", "origin", "dest", "dep_delay", "arr_delay"]]
    print("5 chuyến có dep_delay lớn nhất:\n")
    table(top.values.tolist(), list(top.columns))


# ---------------------------------------------------------------------------
# 5. Khả năng ghép với các bảng khác
# ---------------------------------------------------------------------------
def joinability(dfs: dict):
    h("5. Khả năng ghép với các bảng khác")
    f, w, p, ap, al = (dfs[k] for k in FILES)
    total = len(f)

    tail_na = f["tailnum"].isna()
    tail_miss = ~tail_na & ~f["tailnum"].isin(p["tailnum"])
    dest_miss = ~f["dest"].isin(ap["faa"])
    origin_miss = ~f["origin"].isin(ap["faa"])
    carrier_miss = ~f["carrier"].isin(al["carrier"])
    wkey = pd.MultiIndex.from_frame(w[["origin", "time_hour"]])
    fkey = pd.MultiIndex.from_frame(f[["origin", "time_hour"]])
    weather_miss = ~fkey.isin(wkey)

    rows = [
        ["tailnum = NA", n(tail_na.sum()), pct(tail_na.sum(), total), "-"],
        ["tailnum không có trong planes", n(tail_miss.sum()), pct(tail_miss.sum(), total), n(f.loc[tail_miss, "tailnum"].nunique())],
        ["dest không có trong airports", n(dest_miss.sum()), pct(dest_miss.sum(), total), ", ".join(sorted(f.loc[dest_miss, "dest"].unique()))],
        ["origin không có trong airports", n(origin_miss.sum()), pct(origin_miss.sum(), total), "-"],
        ["carrier không có trong airlines", n(carrier_miss.sum()), pct(carrier_miss.sum(), total), "-"],
        ["(origin, time_hour) không có trong weather", n(weather_miss.sum()), pct(weather_miss.sum(), total), n(f.loc[weather_miss, ["origin", "time_hour"]].drop_duplicates().shape[0])],
    ]
    table(rows, ["Kiểm tra", "Số chuyến", "Tỷ lệ trên tổng chuyến", "Giá trị khác nhau / danh sách"])

    print("tailnum không có trong planes, theo hãng:\n")
    vc = f.loc[tail_miss, "carrier"].value_counts()
    tot = f["carrier"].value_counts()
    table([[c, n(v), pct(v, tot[c])] for c, v in vc.items()], ["Hãng", "Số chuyến", "Tỷ lệ trên chuyến của hãng"])

    print("Chuyến không ghép được weather, theo sân bay đi:\n")
    table([[o, n(v)] for o, v in f.loc[weather_miss, "origin"].value_counts().items()], ["origin", "Số chuyến"])
    after_last = weather_miss & (f["time_hour"] > w["time_hour"].max())
    print(f"Trong đó, chuyến có time_hour sau giờ weather cuối cùng ({w['time_hour'].max()}): {n(after_last.sum())}")
    print(f"Còn lại (rơi vào giờ thiếu giữa năm): {n(weather_miss.sum() - after_last.sum())}\n")

    # Độ phủ tuổi máy bay: chuyến ghép được planes và planes.year không NA
    merged = f[["tailnum"]].merge(p[["tailnum", "year"]].rename(columns={"year": "manufacture_year"}), on="tailnum", how="left")
    has_age = merged["manufacture_year"].notna().sum()
    print(f"Chuyến có năm sản xuất máy bay (tính được tuổi máy bay): {n(has_age)} / {n(total)} ({pct(has_age, total)})\n")


# ---------------------------------------------------------------------------
# 6. weather
# ---------------------------------------------------------------------------
def weather_section(w: pd.DataFrame):
    h("6. weather")
    # Năm 2013 theo giờ New York, quy ra UTC
    start = pd.Timestamp("2013-01-01 00:00", tz=LOCAL_TZ).tz_convert("UTC")
    end = pd.Timestamp("2014-01-01 00:00", tz=LOCAL_TZ).tz_convert("UTC")
    expected = int((end - start) / pd.Timedelta(hours=1))
    print(f"Số giờ trong năm 2013 (giờ New York, tính theo UTC): {n(expected)}\n")
    print(f"time_hour min/max: {w['time_hour'].min()} / {w['time_hour'].max()}\n")

    rows = []
    for o, g in w.groupby("origin"):
        in_range = g[(g["time_hour"] >= start) & (g["time_hour"] < end)]
        distinct = in_range["time_hour"].nunique()
        rows.append([o, n(len(g)), n(distinct), n(expected - distinct), pct(expected - distinct, expected)])
    table(rows, ["origin", "Số dòng", "Số giờ khác nhau trong năm", "Số giờ thiếu", "Tỷ lệ thiếu"])

    # Phân loại giờ thiếu: trước giờ đầu tiên, sau giờ cuối cùng, hay ở giữa năm
    all_hours = pd.date_range(start, end, freq="h", inclusive="left")
    rows = []
    for o, g in w.groupby("origin"):
        missing = all_hours.difference(pd.DatetimeIndex(g["time_hour"]))
        first, last = g["time_hour"].min(), g["time_hour"].max()
        head = (missing < first).sum()
        tail = (missing > last).sum()
        # Đoạn thiếu liên tiếp dài nhất ở giữa năm
        mid = missing[(missing > first) & (missing < last)]
        runs = (pd.Series(mid).diff() != pd.Timedelta(hours=1)).cumsum() if len(mid) else pd.Series(dtype=int)
        longest = runs.value_counts().max() if len(mid) else 0
        rows.append([o, n(head), n(tail), n(len(mid)), n(longest)])
    table(rows, ["origin", "Thiếu ở đầu năm (giờ)", "Thiếu ở cuối năm (giờ)", "Thiếu giữa năm (giờ)", "Đoạn thiếu liên tiếp dài nhất giữa năm (giờ)"])

    dup = w.duplicated(subset=["origin", "time_hour"], keep=False).sum()
    dup_local = w.duplicated(subset=["origin", "year", "month", "day", "hour"], keep=False).sum()
    print(f"Dòng trùng khóa (origin, time_hour): {n(dup)}")
    print(f"Dòng trùng khóa (origin, year, month, day, hour): {n(dup_local)}\n")
    if dup_local:
        cols = ["origin", "year", "month", "day", "hour", "time_hour"]
        dl = w[w.duplicated(subset=cols[:-1], keep=False)].sort_values(cols)[cols]
        table(dl.values.tolist(), cols)

    # Kiểm tra year/month/day/hour có phải giờ New York của time_hour
    local = w["time_hour"].dt.tz_convert(LOCAL_TZ)
    ok = ((local.dt.year == w["year"]) & (local.dt.month == w["month"]) & (local.dt.day == w["day"]) & (local.dt.hour == w["hour"])).sum()
    print(f"year/month/day/hour khớp time_hour đổi sang giờ New York: {n(ok)} / {n(len(w))}\n")

    rows = []
    for col in ["temp", "dewp", "humid", "wind_dir", "wind_speed", "wind_gust", "precip", "pressure", "visib"]:
        s = w[col]
        rows.append([col, n(s.isna().sum()), pct(s.isna().sum(), len(w)), s.min(), f"{s.median():.2f}", f"{s.quantile(0.99):.2f}", s.max()])
    table(rows, ["Cột", "NA", "% NA", "Min", "Trung vị", "P99", "Max"])

    top = w.nlargest(3, "wind_speed")[["origin", "year", "month", "day", "hour", "wind_speed", "wind_gust"]]
    print("3 dòng wind_speed lớn nhất:\n")
    table(top.values.tolist(), list(top.columns))
    print(f"humid > 100: {n((w['humid'] > 100).sum())}; wind_dir ngoài 0-360: {n(((w['wind_dir'] < 0) | (w['wind_dir'] > 360)).sum())}\n")


# ---------------------------------------------------------------------------
# 7. planes, 8. airlines
# ---------------------------------------------------------------------------
def planes_airlines(p: pd.DataFrame, al: pd.DataFrame):
    h("7. planes")
    table(
        [[c, n(p[c].isna().sum()), pct(p[c].isna().sum(), len(p))] for c in ["year", "speed"]],
        ["Cột", "NA", "% NA"],
    )
    print(f"tailnum trùng: {n(p['tailnum'].duplicated().sum())}\n")

    h("8. airlines")
    table(al[al["carrier"].isin(["US", "AA"])].values.tolist(), ["carrier", "name"])


# ---------------------------------------------------------------------------
# 9. Đơn vị batch và lệch giờ New York / UTC
# ---------------------------------------------------------------------------
def batching(f: pd.DataFrame):
    h("9. Đơn vị batch cho Incremental Load")
    date = pd.to_datetime(f[["year", "month", "day"]])
    by_month = f.groupby("month").size()
    table([[m, n(c)] for m, c in by_month.items()], ["Tháng", "Số chuyến"])
    print(f"Theo tháng: min {n(by_month.min())}, max {n(by_month.max())}, trung bình {by_month.mean():,.0f}\n")

    # Tuần bắt đầu thứ Hai; tuần đầu và cuối năm không đủ 7 ngày
    week_start = (date - pd.to_timedelta(date.dt.dayofweek, unit="D")).dt.date
    by_week = f.groupby(week_start).size()
    full = by_week.iloc[1:-1]
    print(f"Theo tuần (thứ Hai đến Chủ nhật): {len(by_week)} tuần; tuần đầu {by_week.index[0]} có {n(by_week.iloc[0])} chuyến, tuần cuối {by_week.index[-1]} có {n(by_week.iloc[-1])} chuyến")
    print(f"Các tuần đủ 7 ngày: min {n(full.min())} (tuần {full.idxmin()}), max {n(full.max())} (tuần {full.idxmax()}), trung bình {full.mean():,.0f}\n")

    by_day = f.groupby(date).size()
    print(f"Theo ngày: {len(by_day)} ngày, min {n(by_day.min())}, max {n(by_day.max())}\n")

    # So sánh year/month/day/hour (giờ New York) với time_hour (UTC)
    local = f["time_hour"].dt.tz_convert(LOCAL_TZ)
    same_local = ((local.dt.year == f["year"]) & (local.dt.month == f["month"]) & (local.dt.day == f["day"]) & (local.dt.hour == f["hour"])).sum()
    utc = f["time_hour"]
    diff_day = ((utc.dt.year != f["year"]) | (utc.dt.month != f["month"]) | (utc.dt.day != f["day"])).sum()
    diff_month = ((utc.dt.year != f["year"]) | (utc.dt.month != f["month"])).sum()
    diff_year = (utc.dt.year != f["year"]).sum()
    table(
        [["time_hour đổi sang giờ New York khớp year/month/day/hour", n(same_local), pct(same_local, len(f))],
         ["Ngày theo UTC khác ngày theo giờ New York", n(diff_day), pct(diff_day, len(f))],
         ["Tháng theo UTC khác tháng theo giờ New York", n(diff_month), pct(diff_month, len(f))],
         ["Năm theo UTC khác năm theo giờ New York", n(diff_year), pct(diff_year, len(f))]],
        ["So sánh", "Số chuyến", "Tỷ lệ"],
    )


def main():
    dfs = {name: load(name) for name in FILES}
    overview(dfs)
    natural_key(dfs["flights"])
    status_section(dfs["flights"])
    consistency(dfs["flights"])
    arr_time_timezone(dfs["flights"], dfs["airports"])
    joinability(dfs)
    weather_section(dfs["weather"])
    planes_airlines(dfs["planes"], dfs["airlines"])
    batching(dfs["flights"])


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    np.set_printoptions(suppress=True)
    main()
