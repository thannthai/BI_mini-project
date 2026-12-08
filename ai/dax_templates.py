"""Mẫu DAX T1..T8: lấy số từ semantic model Power BI (executeQueries), trả về cùng kiểu KetQuaMau như bản SQL.

Mọi số đếm đều là measure có sẵn của TV3 (`Total Flights`, `Cancelled Flights`, `Valid Arrivals`, `On-Time Flights`,
`Late Arrivals`, `Valid Departures`, `Late Departures`, `Avg Arrival Delay`...) nên cùng định nghĩa với dashboard. Tỷ lệ do
code chia từ các số đếm (đúng công thức `DIVIDE` của measure), nhờ đó facts giữ mẫu số cho bước kiểm chứng.
LLM không viết DAX; giá trị người dùng chọn chỉ đi qua danh sách cho phép rồi vào TREATAS.
"""
import re
from datetime import date

from ai import insights
from ai.facts import kiem_tra_facts, tao_fact, ti_le
from ai.powerbi import PowerBI
from ai.templates import (
    PHAN_NGAY_VN, SAN_BAY_DI, YEU_TO_THOI_TIET, KetQuaMau, ThamSoKhongHopLe, _caveat_nhom, _chi_so, _cuc_tri, _id, xay_t1, xay_t8,
)
from ai.thresholds import Nguong

NGUON_NGUONG = "semantic model Power BI (ngưỡng nằm trong DAX và cột của mô hình)"
KHOA_DEM = ("n", "n_cancel", "n_arr", "n_ontime", "n_late", "n_dep", "n_dep_late")
# (tên cột kết quả, measure của TV3)
DEM = (("n", "Total Flights"), ("n_cancel", "Cancelled Flights"), ("n_arr", "Valid Arrivals"), ("n_ontime", "On-Time Flights"),
       ("n_late", "Late Arrivals"), ("n_dep", "Valid Departures"), ("n_dep_late", "Late Departures"), ("avg_arr", "Avg Arrival Delay"))
# Bộ lọc dữ liệu thời tiết giống hệt các measure Rain/Visibility/Wind trên dashboard (bỏ chuyến thiếu quan sát; gió bỏ giá trị > 200)
LOC_THOI_TIET = {
    "mua": ("NOT ISBLANK(dim_weather[precip_in])",),
    "tam_nhin": ("NOT ISBLANK(dim_weather[visib_mi])",),
    "gio_manh": ("NOT ISBLANK(dim_weather[wind_speed_mph])", "dim_weather[wind_speed_mph] <= 200"),
}
COT_CO_THOI_TIET = {"mua": "is_raining", "tam_nhin": "is_low_visibility", "gio_manh": "is_strong_wind"}
_AN_TOAN = re.compile(r"^[A-Za-z0-9 .&'_-]{1,60}$")


def nguong_powerbi() -> Nguong:
    """Ngưỡng của nguồn Power BI. 15 phút, 500 chuyến, 10% và 50% lấy từ chính DAX của mô hình; ngưỡng thời tiết và tuổi máy bay
    kiểm bằng truy vấn giá trị cực trị của cột cờ (tầm nhìn thấp tối đa 3 dặm, gió mạnh từ 20,7 dặm/giờ, mưa khi precip > 0;
    máy bay mới tối đa 4 tuổi, cũ từ 15 tuổi)."""
    return Nguong({
        "late_threshold_min": 15, "min_flights_per_group": 500, "anomaly_cancel_rate_pct": 10.0, "anomaly_ontime_rate_pct": 50.0,
        "rain_precip_gt": 0.0, "low_visib_max_mi": 3.0, "strong_wind_min_mph": 20.7,
        "plane_age_young_max_years": 5, "plane_age_old_min_years": 15,
    }, NGUON_NGUONG)


class _Chay:
    """Chạy DAX, ghi lại câu lệnh và thời điểm của lần gọi gần nhất để đưa vào KetQuaMau."""

    def __init__(self, pbi: PowerBI):
        self.pbi, self.nk, self.cuoi = pbi, [], None

    def __call__(self, dax: str) -> list:
        kq = self.pbi.chay(dax)
        self.nk.append(" ".join(dax.split()))
        self.cuoi = kq
        return kq.rows

    def ket_qua(self, mau_id, tham_so, facts, ngon_ngu="DAX") -> KetQuaMau:
        nguon = {"dataset_id": self.cuoi.dataset_id, "thoi_diem_utc": self.cuoi.thoi_diem_utc} if self.cuoi else {}
        return KetQuaMau(mau_id, tham_so, facts, self.nk, NGUON_NGUONG, ngon_ngu, nguon)


def _lit(v: str) -> str:
    if not isinstance(v, str) or not _AN_TOAN.match(v):
        raise ThamSoKhongHopLe(f"giá trị không hợp lệ: {v!r}")
    return '"' + v.replace('"', '""') + '"'


def _treatas(gia_tri: list, cot: str) -> str:
    return "TREATAS({" + ", ".join(_lit(v) for v in gia_tri) + "}, " + cot + ")"


def _dem(*loc_kf: str) -> str:
    """Danh sách cột số đếm của SUMMARIZECOLUMNS; `loc_kf` bọc từng measure bằng KEEPFILTERS (cho nhóm thời tiết)."""
    def boc(m):
        if not loc_kf:
            return f"[{m}]"
        return f"CALCULATE([{m}], " + ", ".join(f"KEEPFILTERS({k})" for k in loc_kf) + ")"
    return ", ".join(f'"{a}", {boc(m)}' for a, m in DEM)


def _so(r: dict) -> dict:
    """Số đếm trống (BLANK) nghĩa là 0 chuyến; độ trễ trung bình trống giữ None."""
    ra = dict(r)
    for k in KHOA_DEM:
        ra[k] = int(ra.get(k) or 0)
    return ra


def _nhom(chay, ng, cot: list, loc: tuple = (), loc_nho=True) -> list:
    phan = ", ".join([*cot, *loc, _dem()])
    dong = [_so(r) for r in chay(f"EVALUATE SUMMARIZECOLUMNS({phan})")]
    if loc_nho:
        dong = [r for r in dong if r["n"] >= int(ng["min_flights_per_group"])]
    return dong


def _ten_cot(c: str) -> str:
    return re.search(r"\[([^\]]+)\]$", c).group(1)


def danh_muc_dax(pbi: PowerBI) -> dict:
    """Giá trị hợp lệ lấy từ mô hình: hãng (mã -> tên), sân bay đi, điểm đến có chuyến."""
    hang = {r["carrier"]: r["airline_name"] for r in pbi.query(
        'EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier], dim_airline[airline_name], "n", [Total Flights])')}
    den = {r["dest_faa"] for r in pbi.query('EVALUATE SUMMARIZECOLUMNS(dim_dest_airport[dest_faa], "n", [Total Flights])')}
    return {"hang": hang, "san_bay_di": list(SAN_BAY_DI), "diem_den": den}


# ---------- T1 ----------
def t1_kpi_ca_nam(pbi: PowerBI, ng: Nguong) -> KetQuaMau:
    chay = _Chay(pbi)
    dax = ('EVALUATE ROW("n_all", [Total Flights], "n_cancel", [Cancelled Flights], "n_arr", [Valid Arrivals], '
           '"n_ontime", [On-Time Flights], "n_late", [Late Arrivals], "n_dep", [Valid Departures], "n_dep_late", [Late Departures], '
           '"avg_arr", [Avg Arrival Delay], "median_arr", [Median Arrival Delay], "p95_arr", [P95 Arrival Delay])')
    r = chay(dax)[0]
    d = {k: int(r.get(k) or 0) for k in ("n_all", "n_cancel", "n_arr", "n_ontime", "n_late", "n_dep", "n_dep_late")}
    d["avg_arr"] = r.get("avg_arr")
    kq = xay_t1(d, {"median_arr": r.get("median_arr"), "p95_arr": r.get("p95_arr")}, ng, chay.nk, "DAX")
    return chay.ket_qua("T1", {}, kq.facts)


# ---------- T2 ----------
def t2_kpi_theo_thang(pbi: PowerBI, ng: Nguong, thang: int | None = None) -> KetQuaMau:
    if thang is not None and not (isinstance(thang, int) and 1 <= thang <= 12):
        raise ThamSoKhongHopLe("thang phải là số nguyên từ 1 đến 12")
    chay = _Chay(pbi)
    dong = sorted(({**r, "thang": r["month"]} for r in _nhom(chay, ng, ["dim_date[month]"], loc_nho=False)), key=lambda r: r["thang"])
    facts = []
    for r in dong:
        if thang and r["thang"] != thang:
            continue
        facts += _chi_so(f"thang{r['thang']}", f"trong tháng {r['thang']}", r, ng,
                         ["n", "n_cancel", "n_ontime", "n_late", "otp", "late", "cancel", "avg"], thuc_the=[f"tháng {r['thang']}"])
    facts += insights.t2(dong, thang)
    if thang:
        facts.append(tao_fact("ctx_thang", "Tháng được hỏi", thang, "number", loai="context"))
    kiem_tra_facts(facts)
    return chay.ket_qua("T2", {"thang": thang}, facts)


# ---------- T3 ----------
def t3_hang_theo_san_bay(pbi: PowerBI, ng: Nguong, san_bay_di: str, dm: dict | None = None) -> KetQuaMau:
    dm = dm or danh_muc_dax(pbi)
    if san_bay_di not in dm["san_bay_di"]:
        raise ThamSoKhongHopLe(f"san_bay_di phải thuộc {dm['san_bay_di']}")
    chay = _Chay(pbi)
    cv, kw = _caveat_nhom(ng)
    dong = sorted(({**r, "ma": r["carrier"], "ten": r["airline_name"]} for r in _nhom(
        chay, ng, ["dim_airline[carrier]", "dim_airline[airline_name]"],
        (_treatas([san_bay_di], "dim_origin_airport[origin_faa]"),))), key=lambda r: r["ma"])
    facts = []
    for r in dong:
        nhan = f"của hãng {r['ma']} ({r['ten']}) tại sân bay {san_bay_di}"
        facts += _chi_so(f"{san_bay_di}_{r['ma']}", nhan, r, ng, ["n", "n_ontime", "n_late", "otp", "n_cancel", "cancel"], caveat=cv,
                         tu_khoa=kw, thuc_the=[r["ma"], san_bay_di])
    facts += _cuc_tri(facts, f"{san_bay_di}_otp", f"Tỷ lệ đúng giờ tại {san_bay_di}", dong, ("n_ontime", "n_arr"),
                      lambda r: [r["ma"], san_bay_di], lambda r: f"hãng {r['ma']} ({r['ten']})", cv, kw)
    facts += insights.t3(dong, san_bay_di, cv, kw)
    facts.append(tao_fact("ctx_san_bay", "Sân bay đi được hỏi", None, "number", loai="context", thuc_the=[san_bay_di]))
    kiem_tra_facts(facts)
    return chay.ket_qua("T3", {"san_bay_di": san_bay_di}, facts)


# ---------- T4 ----------
def t4_theo_gio(pbi: PowerBI, ng: Nguong, san_bay_di: str | None = None) -> KetQuaMau:
    if san_bay_di is not None and san_bay_di not in SAN_BAY_DI:
        raise ThamSoKhongHopLe(f"san_bay_di phải thuộc {list(SAN_BAY_DI)}")
    chay = _Chay(pbi)
    cv, kw = _caveat_nhom(ng)
    loc = (_treatas([san_bay_di], "dim_origin_airport[origin_faa]"),) if san_bay_di else ()
    dong = sorted(({**r, "gio": r["hour"], "phan": r["day_part"]} for r in _nhom(
        chay, ng, ["dim_time_of_day[hour]", "dim_time_of_day[day_part]"], loc)), key=lambda r: r["gio"])
    pham_vi = f"tại sân bay {san_bay_di}" if san_bay_di else "tại cả ba sân bay"
    facts = []
    for r in dong:
        nhan = f"cho các chuyến lên lịch cất cánh lúc {r['gio']} giờ ({PHAN_NGAY_VN.get(r['phan'], r['phan'])}) {pham_vi}"
        facts += _chi_so(f"gio{r['gio']}", nhan, r, ng, ["n", "n_ontime", "n_late", "otp", "n_cancel", "cancel", "avg"], caveat=cv,
                         tu_khoa=kw, thuc_the=[f"{r['gio']} giờ"] + ([san_bay_di] if san_bay_di else []))
    facts += _cuc_tri(facts, "gio_otp", f"Tỷ lệ đúng giờ theo giờ cất cánh {pham_vi}", dong, ("n_ontime", "n_arr"),
                      lambda r: [f"{r['gio']} giờ"], lambda r: f"{r['gio']} giờ", cv, kw)
    dong_phan = sorted(({**r, "phan": r["day_part"]} for r in _nhom(chay, ng, ["dim_time_of_day[day_part]"], loc)), key=lambda r: r["phan"])
    facts += insights.t4(dong, dong_phan, pham_vi, cv, kw, san_bay_di)
    kiem_tra_facts(facts)
    return chay.ket_qua("T4", {"san_bay_di": san_bay_di}, facts)


# ---------- T5 ----------
def t5_diem_den(pbi: PowerBI, ng: Nguong, top: int = 5) -> KetQuaMau:
    if not (isinstance(top, int) and 1 <= top <= 20):
        raise ThamSoKhongHopLe("top phải là số nguyên từ 1 đến 20")
    chay = _Chay(pbi)
    cv, kw = _caveat_nhom(ng)
    dong = [{**r, "ma": r["dest_faa"], "ten": r["dest_airport_name"]} for r in _nhom(
        chay, ng, ["dim_dest_airport[dest_faa]", "dim_dest_airport[dest_airport_name]"])]
    dong = [r for r in dong if r["n_arr"]]
    dong.sort(key=lambda r: (-(r["n_late"] / r["n_arr"]), r["ma"]))
    chon = dong[:top]
    nhan_xet = insights.t5(dong, chon, cv, kw)
    facts = []
    for r in chon:
        ten = r["ten"] if r["ten"] and r["ten"] != "Unknown Airport" else None
        nhan = f"của điểm đến {r['ma']}" + (f" ({ten})" if ten else "")
        cv_r = cv if ten else cv + "; điểm đến này không có trong bảng sân bay nên chỉ có mã"
        fs = _chi_so(f"den_{r['ma']}", nhan, r, ng, ["n", "late"], caveat=cv_r, tu_khoa=kw, thuc_the=[r["ma"]])
        for f in fs:
            if f["id"].endswith("_late"):
                f["kind"] = "insight"
                f["definition"] += "; điểm đến thuộc nhóm đầu bảng do code xếp hạng"
        facts += fs
    facts += nhan_xet
    facts.append(tao_fact("ctx_top", "Số điểm đến được liệt kê", len(chon), "number", loai="context"))
    facts.append(tao_fact("so_diem_den_du_dieu_kien", "Số điểm đến đủ điều kiện so sánh", len(dong), "count",
                          dinh_nghia=f"điểm đến có từ {int(ng['min_flights_per_group'])} chuyến"))
    kiem_tra_facts(facts)
    return chay.ket_qua("T5", {"top": top}, facts)


# ---------- T6 ----------
def t6_thoi_tiet(pbi: PowerBI, ng: Nguong, yeu_to: str | None = None) -> KetQuaMau:
    if yeu_to is not None and yeu_to not in YEU_TO_THOI_TIET:
        raise ThamSoKhongHopLe(f"yeu_to phải thuộc {list(YEU_TO_THOI_TIET)}")
    chay = _Chay(pbi)
    cv = "đã loại các chuyến không có dữ liệu thời tiết"
    facts, nhom_tt, ten_tt = [], {}, {}
    for ma, (_, ten, khi_co, khi_khong) in YEU_TO_THOI_TIET.items():
        if yeu_to and ma != yeu_to:
            continue
        cot = COT_CO_THOI_TIET[ma]
        dong = [_so(r) for r in chay(f"EVALUATE SUMMARIZECOLUMNS(dim_weather[{cot}], {_dem(*LOC_THOI_TIET[ma])})")]
        dong = sorted(({**r, "co": bool(r[cot])} for r in dong if r["n"]), key=lambda r: r["co"])
        ten_tt[ma] = ten
        nhom_tt[ma] = {int(r["co"]): r for r in dong}
        for r in dong:
            nhan = f"khi {khi_co if r['co'] else khi_khong}"
            facts += _chi_so(f"{ma}_{'co' if r['co'] else 'khong'}", nhan, r, ng, ["n", "dep_late", "n_cancel", "cancel"],
                             caveat=cv, tu_khoa=["loại"])
    facts += insights.t6(nhom_tt, ten_tt)
    d = chay('EVALUATE ROW("n", [Total Flights] - [Rain Total Flights])')[0]
    facts.append(tao_fact("n_khong_co_thoi_tiet", "Số chuyến không có dữ liệu thời tiết (đã loại khỏi so sánh)", int(d["n"] or 0), "count"))
    facts.append(tao_fact("ctx_tam_nhin", "Ngưỡng tầm nhìn thấp (dặm)", ng["low_visib_max_mi"], "number", so_chu_so=0, loai="context"))
    facts.append(tao_fact("ctx_gio_manh", "Ngưỡng gió mạnh (dặm/giờ)", ng["strong_wind_min_mph"], "number", so_chu_so=1, loai="context"))
    facts.append(tao_fact("ctx_ngung_tre", "Ngưỡng trễ cất cánh (phút)", int(ng["late_threshold_min"]), "number", loai="context"))
    kiem_tra_facts(facts)
    return chay.ket_qua("T6", {"yeu_to": yeu_to}, facts)


# ---------- T7: chỉ so máy bay mới với cũ trong từng hãng (như dashboard H3); bỏ nhóm trung bình ----------
def t7_tuoi_may_bay(pbi: PowerBI, ng: Nguong, hang: str | None = None, dm: dict | None = None) -> KetQuaMau:
    dm = dm or danh_muc_dax(pbi)
    if hang is not None and hang not in dm["hang"]:
        raise ThamSoKhongHopLe(f"hang phải thuộc {sorted(dm['hang'])}")
    chay = _Chay(pbi)
    tre, cu = int(ng["plane_age_young_max_years"]), int(ng["plane_age_old_min_years"])
    cv = (f"chỉ so sánh máy bay mới với máy bay cũ (bỏ nhóm trung bình), chỉ gồm chuyến có thông tin tuổi máy bay "
          f"và nhóm từ {int(ng['min_flights_per_group'])} chuyến trở lên")
    kw = ["thông tin tuổi", str(int(ng["min_flights_per_group"]))]
    ten_tuoi = {"New": f"mới (dưới {tre} tuổi)", "Old": f"cũ ({cu} tuổi trở lên)"}
    loc = [_treatas(["New", "Old"], "dim_plane[age_group]")]
    if hang:
        loc.append(_treatas([hang], "dim_airline[carrier]"))
    dong = sorted(({**r, "ma": r["carrier"], "ten": r["airline_name"], "nhom": r["age_group"]} for r in _nhom(
        chay, ng, ["dim_airline[carrier]", "dim_airline[airline_name]", "dim_plane[age_group]"], tuple(loc))),
        key=lambda r: (r["ma"], r["nhom"]))
    facts = []
    for r in dong:
        nhan = f"của hãng {r['ma']} với máy bay {ten_tuoi[r['nhom']]}"
        facts += _chi_so(f"{r['ma']}_{r['nhom']}", nhan, r, ng, ["n", "late"], caveat=cv, tu_khoa=kw, thuc_the=[r["ma"]])
    facts += insights.t7(dong, tre, cu, cv, kw)
    # khoảng tin cậy 95% của chênh lệch cũ trừ mới: measure Age CI Low/High pp của TV3 (cùng số với bảng H3 trên dashboard)
    ci_loc = ", " + _treatas([hang], "dim_airline[carrier]") if hang else ""
    for r in chay('EVALUATE SUMMARIZECOLUMNS(dim_airline[carrier]' + ci_loc + ', "thap", [Age CI Low pp], "cao", [Age CI High pp])'):
        if r.get("thap") is None or r.get("cao") is None:
            continue
        for khoa, nhan, v in (("thap", "cận dưới", r["thap"]), ("cao", "cận trên", r["cao"])):
            facts.append(tao_fact(_id(r["carrier"], "ci", khoa), f"Khoảng tin cậy 95% của chênh lệch tỷ lệ trễ cũ trừ mới của hãng {r['carrier']}: {nhan}",
                                  v, "pp", dinh_nghia="khoảng tin cậy 95% của chênh lệch hai tỷ lệ (điểm phần trăm), measure Age CI của Power BI; chỉ là sự đi kèm",
                                  loai="insight", caveat=cv, tu_khoa_caveat=kw, thuc_the=[r["carrier"]]))
    cp = chay('EVALUATE ROW("n", [Total Flights], "co", CALCULATE([Total Flights], KEEPFILTERS(dim_plane[age_group] IN {"New", "Medium", "Old"})))')[0]
    facts.append(tao_fact("do_phu_tuoi", "Tỷ lệ chuyến có thông tin tuổi máy bay", ti_le(cp["co"], cp["n"]), "ratio", mau_so=cp["n"],
                          dinh_nghia="số chuyến có tuổi máy bay / tổng số chuyến; các chuyến còn lại bị loại"))
    kiem_tra_facts(facts)
    return chay.ket_qua("T7", {"hang": hang}, facts)


# ---------- T8 ----------
def _ngay(s) -> date:
    return date.fromisoformat(str(s)[:10])


TEN_YEU_TO_DAX = (("mua", "n_mua", "chuyến có mưa", "n_wx_mua"), ("tam_nhin", "n_tam_nhin", "chuyến có tầm nhìn thấp", "n_wx_tam_nhin"),
                  ("gio", "n_gio", "chuyến có gió mạnh", "n_wx_gio"))


def t8_ngay_bat_thuong(pbi: PowerBI, ng: Nguong, gioi_han: int = 10) -> KetQuaMau:
    if not (isinstance(gioi_han, int) and 1 <= gioi_han <= 20):
        raise ThamSoKhongHopLe("gioi_han phải là số nguyên từ 1 đến 20")
    chay = _Chay(pbi)

    def co(ma, cot):  # số chuyến có yếu tố, đúng công thức của measure Rain/Visibility/Wind Exposure Rate
        return "CALCULATE([Total Flights], " + ", ".join(f"KEEPFILTERS({k})" for k in (*LOC_THOI_TIET[ma], f"dim_weather[{cot}] = TRUE()")) + ")"

    dax = ("EVALUATE SUMMARIZECOLUMNS(dim_date[full_date], "
           '"n", [Total Flights], "n_cancel", [Cancelled Flights], "n_arr", [Valid Arrivals], "n_ontime", [On-Time Flights], '
           f'"n_wx_mua", [Rain Total Flights], "n_mua", {co("mua", "is_raining")}, '
           f'"n_wx_tam_nhin", [Visibility Total Flights], "n_tam_nhin", {co("tam_nhin", "is_low_visibility")}, '
           f'"n_wx_gio", [Wind Total Flights], "n_gio", {co("gio_manh", "is_strong_wind")})')
    dong = []
    for r in chay(dax):
        x = {k: int(v or 0) for k, v in r.items() if k != "full_date"}
        x["ngay"] = _ngay(r["full_date"])
        dong.append(x)
    dong.sort(key=lambda r: r["ngay"])
    kq = xay_t8(dong, ng, chay.nk, gioi_han, TEN_YEU_TO_DAX, "DAX")
    return chay.ket_qua("T8", {"gioi_han": gioi_han}, kq.facts)


# ---------- T10: data mining (Q9), đọc hai bảng của trang Data Mining trong Power BI ----------
GHI_CHU_NGUON_MINING = ("Hai bảng data mining (Cluster Profile, Classifier Metrics) được nhúng vào mô hình từ kết quả CSV của TV4 (mining/output), "
                        "không đọc trực tiếp từ schema mining và không tự cập nhật.")
CAVEAT_MINING = "kết quả data mining chỉ mô tả mức đi kèm, không dùng để dự báo và không chứng minh nguyên nhân"
KW_MINING = ["đi kèm", "dự báo"]
CAVEAT_AUC = CAVEAT_MINING + "; AUC đo trên tập kiểm tra gồm các chuyến cuối năm"
KW_AUC = [*KW_MINING, "tập kiểm tra"]


# Luật mô tả nhóm ngày: so với mức cả năm. Ngưỡng 1,5 lần là luật "nhóm trễ nhiều" của báo cáo mining (đặt SAU khi xem kết quả,
# nên chỉ dùng để mô tả và so sánh); 10% hủy là ngưỡng ngày bất thường Q8 (anomaly_cancel_rate_pct).
HE_SO_TRE_NHIEU = 1.5


def mo_ta_nhom(tre: float, huy: float, tre_nam: float, huy_nam: float, huy_hang_loat: float) -> str:
    """Mô tả một nhóm ngày bằng luật rõ ràng, so với mức cả năm (tỷ lệ ở dạng 0..1)."""
    tre_nhieu = tre_nam > 0 and tre >= HE_SO_TRE_NHIEU * tre_nam
    if huy >= huy_hang_loat / 100 and tre_nhieu:
        return "nhóm hủy hàng loạt (tỷ lệ hủy từ ngưỡng ngày bất thường) và trễ nhiều (từ 1,5 lần mức cả năm)"
    if tre_nhieu:
        return "nhóm trễ nhiều (tỷ lệ trễ từ 1,5 lần mức cả năm)"
    if tre > tre_nam and huy > huy_nam:
        return "nhóm có tỷ lệ trễ và hủy cao hơn mức cả năm nhưng tỷ lệ trễ dưới 1,5 lần"
    if tre <= tre_nam and huy <= huy_nam:
        return "nhóm có tỷ lệ trễ và hủy đều thấp hơn mức cả năm"
    return "nhóm có một chỉ số cao hơn và một chỉ số thấp hơn mức cả năm"


def _ma_mo_hinh(ten) -> str:
    """'3. + thời tiết' -> '3' (số thứ tự mô hình ở đầu tên); không có số thì dùng tên đã chuẩn hóa."""
    so = re.match(r"\s*(\d+)", str(ten))
    return so.group(1) if so else _id(str(ten))


def _cuc_tri_nhom(dong, khoa):
    """Nhóm có giá trị `khoa` lớn nhất (hòa thì lấy nhóm có số thứ tự nhỏ hơn)."""
    return max(dong, key=lambda r: (r[khoa], -r["cluster"]))


def t10_data_mining(pbi: PowerBI, ng: Nguong) -> KetQuaMau:  # 3 truy vấn: 2 bảng mining + mức cả năm
    chay = _Chay(pbi)
    nhom = sorted(({**r, "cluster": int(r["cluster"]), "days": int(r["days"]), "flights": int(r["flights"]),
                    "q8": int(r["q8_anomaly_days"] or 0)} for r in chay("EVALUATE 'Cluster Profile'")), key=lambda r: r["cluster"])
    mo_hinh = list(chay("EVALUATE 'Classifier Metrics'"))
    nen = (chay('EVALUATE ROW("tre", [Late Arrival Rate], "huy", [Cancellation Rate])') or [{}])[0]  # measure có sẵn của TV3
    tre_nam, huy_nam = nen.get("tre"), nen.get("huy")
    facts = []
    for r in nhom:
        k, td = r["cluster"], [f"nhóm {r['cluster']}"]
        kw = dict(caveat=CAVEAT_MINING, tu_khoa_caveat=KW_MINING, thuc_the=td)
        facts += [
            tao_fact(f"nhom{k}_ngay", f"Số ngày của nhóm {k}", r["days"], "count", dinh_nghia="số ngày vận hành thuộc nhóm do thuật toán gom theo mức giống nhau", **kw),
            tao_fact(f"nhom{k}_chuyen", f"Số chuyến của nhóm {k}", r["flights"], "count", dinh_nghia="tổng số chuyến của các ngày trong nhóm", **kw),
            tao_fact(f"nhom{k}_tre", f"Tỷ lệ trễ của nhóm {k}", r["late_rate"] * 100, "percent", so_chu_so=2, dinh_nghia="số chuyến trễ / số chuyến có dữ liệu đến, gộp các ngày trong nhóm", **kw),
            tao_fact(f"nhom{k}_huy", f"Tỷ lệ hủy của nhóm {k}", r["cancel_rate"] * 100, "percent", so_chu_so=2, dinh_nghia="số chuyến hủy / tổng số chuyến, gộp các ngày trong nhóm", **kw),
            tao_fact(f"nhom{k}_q8", f"Số ngày bất thường (Q8) nằm trong nhóm {k}", r["q8"], "count", dinh_nghia="ngày có tỷ lệ hủy từ 10% hoặc đúng giờ dưới 50% nằm trong nhóm", **kw),
        ]
    if nhom and tre_nam and huy_nam:  # mô tả từng nhóm bằng so sánh với mức cả năm (code tính, không để AI tự đoán)
        huy_hl = float(ng["anomaly_cancel_rate_pct"])
        facts.append(tao_fact("nen_tre_nam", "Tỷ lệ trễ cả năm (mức nền để so sánh các nhóm ngày)", tre_nam * 100, "percent", so_chu_so=2,
                              dinh_nghia="số chuyến trễ / số chuyến có dữ liệu đến trong cả năm (measure Late Arrival Rate của Power BI)"))
        facts.append(tao_fact("nen_huy_nam", "Tỷ lệ hủy cả năm (mức nền để so sánh các nhóm ngày)", huy_nam * 100, "percent", so_chu_so=2,
                              dinh_nghia="số chuyến hủy / tổng số chuyến trong cả năm (measure Cancellation Rate của Power BI)"))
        facts.append(tao_fact("ctx_he_so_tre_nhieu", "Ngưỡng gọi là nhóm trễ nhiều (gấp bao nhiêu lần mức cả năm)", HE_SO_TRE_NHIEU, "times", so_chu_so=1,
                              loai="context", dinh_nghia="luật mô tả nhóm của báo cáo mining, đặt sau khi xem kết quả nên chỉ dùng để mô tả"))
        facts.append(tao_fact("ctx_nguong_huy_hang_loat", "Ngưỡng tỷ lệ hủy của ngày bất thường (%)", huy_hl, "number", so_chu_so=0, loai="context"))
        for r in nhom:
            k, mt = r["cluster"], mo_ta_nhom(r["late_rate"], r["cancel_rate"], tre_nam, huy_nam, huy_hl)
            kw = dict(loai="insight", caveat=CAVEAT_MINING, tu_khoa_caveat=KW_MINING, thuc_the=[f"nhóm {k}"])
            facts.append(tao_fact(f"nhom{k}_tre_so_nam", f"Nhóm {k} là {mt}. Tỷ lệ trễ của nhóm so với mức cả năm", r["late_rate"] / tre_nam, "times",
                                  so_chu_so=2, dinh_nghia="tỷ lệ trễ của nhóm chia tỷ lệ trễ cả năm; mô tả loại nhóm do code xác định theo luật so với mức cả năm", **kw))
            facts.append(tao_fact(f"nhom{k}_huy_so_nam", f"Tỷ lệ hủy của nhóm {k} so với mức cả năm", r["cancel_rate"] / huy_nam, "times",
                                  so_chu_so=2, dinh_nghia="tỷ lệ hủy của nhóm chia tỷ lệ hủy cả năm", **kw))
    if nhom:
        cao_tre, cao_huy, nhieu_q8 = _cuc_tri_nhom(nhom, "late_rate"), _cuc_tri_nhom(nhom, "cancel_rate"), _cuc_tri_nhom(nhom, "q8")
        for ma, r, nhan, v, dv, dn in (
                ("nhom_tre_cao_nhat", cao_tre, "Nhóm có tỷ lệ trễ cao nhất", cao_tre["late_rate"] * 100, "percent", "nhóm có tỷ lệ trễ cao nhất do code xác định"),
                ("nhom_huy_cao_nhat", cao_huy, "Nhóm có tỷ lệ hủy cao nhất", cao_huy["cancel_rate"] * 100, "percent", "nhóm có tỷ lệ hủy cao nhất do code xác định"),
                ("nhom_q8_nhieu_nhat", nhieu_q8, "Nhóm chứa nhiều ngày bất thường (Q8) nhất", nhieu_q8["q8"], "count", "nhóm chứa nhiều ngày bất thường nhất do code xác định")):
            facts.append(tao_fact(ma, f"{nhan}: nhóm {r['cluster']}", v, dv, so_chu_so=2 if dv == "percent" else 0, dinh_nghia=dn, loai="insight", caveat=CAVEAT_MINING,
                                  tu_khoa_caveat=KW_MINING, thuc_the=[f"nhóm {r['cluster']}"]))
        facts.append(tao_fact("tong_q8", "Tổng số ngày bất thường (Q8) trong các nhóm", sum(r["q8"] for r in nhom), "count",
                              dinh_nghia="cộng cột số ngày bất thường của mọi nhóm"))
        facts.append(tao_fact("ctx_so_nhom", "Số nhóm ngày", len(nhom), "number", so_chu_so=0, loai="context"))
        facts.append(tao_fact("ctx_tong_ngay", "Tổng số ngày được phân nhóm", sum(r["days"] for r in nhom), "number", so_chu_so=0, loai="context"))
    for r in mo_hinh:
        ten = str(r["model"])
        ma = _ma_mo_hinh(ten)
        kw = dict(caveat=CAVEAT_AUC, tu_khoa_caveat=KW_AUC, thuc_the=[f"mô hình {ma}"])
        facts.append(tao_fact(f"auc_mh{ma}", f"AUC của mô hình {ten}", r["auc_test"], "number", so_chu_so=2,
                              dinh_nghia="khả năng phân biệt chuyến trễ với chuyến không trễ trên tập kiểm tra; 0,5 là mức đoán mò, 1 là hoàn hảo", **kw))
        facts.append(tao_fact(f"ap_mh{ma}", f"Độ chính xác trung bình (average precision) của mô hình {ten}", r["avg_precision_test"], "number",
                              so_chu_so=2, dinh_nghia="độ chính xác trung bình của mô hình khi xếp hạng chuyến theo khả năng trễ, trên tập kiểm tra", **kw))
    if len(mo_hinh) > 1:  # nhận xét do code xác định, để câu trả lời được dùng "cao nhất" có căn cứ
        tot = max(mo_hinh, key=lambda r: r["auc_test"])
        facts.append(tao_fact("mh_auc_cao_nhat", f"Mô hình có AUC cao nhất: {tot['model']}", tot["auc_test"], "number", so_chu_so=2,
                              dinh_nghia="mô hình có AUC lớn nhất trong các mô hình được so sánh, do code xác định", loai="insight",
                              caveat=CAVEAT_AUC, tu_khoa_caveat=KW_AUC, thuc_the=[f"mô hình {_ma_mo_hinh(tot['model'])}"]))
    if mo_hinh:
        facts.append(tao_fact("ctx_auc_doan_mo", "AUC của cách đoán mò", 0.5, "number", so_chu_so=1, loai="context",
                              dinh_nghia="AUC bằng 0,5 nghĩa là mô hình không phân biệt được hơn việc đoán ngẫu nhiên"))
    kiem_tra_facts(facts)
    kq = chay.ket_qua("T10", {}, facts)
    kq.nguon_so_lieu["ghi_chu"] = GHI_CHU_NGUON_MINING
    return kq


MAU_DAX = {"T1": t1_kpi_ca_nam, "T2": t2_kpi_theo_thang, "T3": t3_hang_theo_san_bay, "T4": t4_theo_gio,
           "T5": t5_diem_den, "T6": t6_thoi_tiet, "T7": t7_tuoi_may_bay, "T8": t8_ngay_bat_thuong, "T10": t10_data_mining}
