"""Phần dùng chung của các mẫu truy vấn (T1..T8, T10): kiểu kết quả, hằng số và các hàm dựng facts.

Số liệu lấy từ semantic model Power BI bằng DAX (xem dax_templates.py); module này chỉ dựng facts từ các số đã lấy về.
LLM không viết truy vấn. Ngưỡng nằm ở thresholds.py.
"""
import re
from dataclasses import dataclass, field

from ai import insights
from ai.facts import hien_thi, kiem_tra_facts, tao_fact, ti_le
from ai.thresholds import Nguong

@dataclass
class KetQuaMau:
    mau_id: str
    tham_so: dict
    facts: list
    sql: list = field(default_factory=list)  # các câu truy vấn đã chạy (DAX; `ngon_ngu` ghi loại truy vấn)
    nguon_nguong: str = ""
    ngon_ngu: str = "DAX"
    nguon_so_lieu: dict = field(default_factory=dict)  # với DAX: dataset_id và thời điểm gọi API (để ghi "số liệu tại thời điểm...")

class ThamSoKhongHopLe(ValueError):
    """Tham số của mẫu truy vấn không nằm trong danh sách cho phép."""

SAN_BAY_DI = ("EWR", "JFK", "LGA")
PHAN_NGAY_VN = {"Night": "đêm", "Morning": "sáng", "Afternoon": "chiều", "Evening": "tối"}
YEU_TO_THOI_TIET = {  # tham số -> (cột trong dim_weather, tên, khi có, khi không)
    "mua": ("is_raining", "mưa", "có mưa", "không mưa"),
    "tam_nhin": ("is_low_visibility", "tầm nhìn thấp", "tầm nhìn thấp", "tầm nhìn bình thường"),
    "gio_manh": ("is_strong_wind", "gió mạnh", "gió mạnh", "gió không mạnh"),
}

def _id(*phan) -> str:
    return re.sub(r"\W+", "_", "_".join(str(p) for p in phan)).strip("_").lower()

def _chi_so(tien_to, nhan, r, ng, ten_chi_so, *, caveat=None, tu_khoa=None, thuc_the=None):
    """Các fact của một nhóm. ten_chi_so thuộc: n, n_cancel, n_ontime, n_late, otp, late, cancel, dep_late, avg."""
    thr = int(ng["late_threshold_min"])
    kw = dict(caveat=caveat, tu_khoa_caveat=tu_khoa, thuc_the=thuc_the)
    xay = {
        "n": lambda: tao_fact(_id(tien_to, "n"), f"Số chuyến {nhan}", r["n"], "count",
                              dinh_nghia="số chuyến thuộc nhóm", **kw),
        "n_cancel": lambda: tao_fact(_id(tien_to, "n_cancel"), f"Số chuyến bị hủy {nhan}", r["n_cancel"], "count",
                                     dinh_nghia="số chuyến không có dep_time (is_cancelled) thuộc nhóm", **kw),
        "n_ontime": lambda: tao_fact(_id(tien_to, "n_ontime"), f"Số chuyến đúng giờ {nhan}", r["n_ontime"], "count",
                                     dinh_nghia=f"số chuyến có arr_delay < {thr} phút thuộc nhóm", **kw),
        "n_late": lambda: tao_fact(_id(tien_to, "n_late"), f"Số chuyến trễ {nhan}", r["n_late"], "count",
                                   dinh_nghia=f"số chuyến có arr_delay >= {thr} phút thuộc nhóm", **kw),
        "otp": lambda: tao_fact(_id(tien_to, "otp"), f"Tỷ lệ đúng giờ {nhan}", ti_le(r["n_ontime"], r["n_arr"]), "ratio",
                                mau_so=r["n_arr"], dinh_nghia="số chuyến đúng giờ / số chuyến có dữ liệu đến", **kw),
        "late": lambda: tao_fact(_id(tien_to, "late"), f"Tỷ lệ trễ {nhan}", ti_le(r["n_late"], r["n_arr"]), "ratio",
                                 mau_so=r["n_arr"], dinh_nghia="số chuyến trễ / số chuyến có dữ liệu đến", **kw),
        "cancel": lambda: tao_fact(_id(tien_to, "cancel"), f"Tỷ lệ hủy {nhan}", ti_le(r["n_cancel"], r["n"]), "ratio",
                                   mau_so=r["n"], dinh_nghia="số chuyến hủy / tổng số chuyến của nhóm", **kw),
        "dep_late": lambda: tao_fact(_id(tien_to, "dep_late"), f"Tỷ lệ trễ cất cánh {nhan}", ti_le(r["n_dep_late"], r["n_dep"]),
                                     "ratio", mau_so=r["n_dep"],
                                     dinh_nghia=f"số chuyến có dep_delay >= {thr} phút / số chuyến đã cất cánh", **kw),
        "avg": lambda: tao_fact(_id(tien_to, "avg"), f"Độ trễ đến trung bình {nhan} (phút)", r["avg_arr"], "minutes",
                                so_chu_so=2, mau_so=r["n_arr"], dinh_nghia="trung bình arr_delay của chuyến có dữ liệu đến", **kw),
    }
    return [xay[t]() for t in ten_chi_so]

def _caveat_nhom(ng):
    n = int(ng["min_flights_per_group"])
    return f"chỉ tính các nhóm từ {n} chuyến trở lên", [str(n)]

def _cuc_tri(facts, tien_to, nhan, hang_du_lieu, khoa_chi_so, thuc_the_cua, ten_cua, caveat=None, tu_khoa=None):
    """Fact 'cao nhất'/'thấp nhất' do code chọn, để LLM không phải tự xếp hạng."""
    ra = []
    co = [(r, ti_le(r[khoa_chi_so[0]], r[khoa_chi_so[1]])) for r in hang_du_lieu if r[khoa_chi_so[1]]]
    if len(co) < 2:
        return ra
    cao = max(co, key=lambda x: x[1])
    thap = min(co, key=lambda x: x[1])
    for ten, (r, v) in (("cao nhất", cao), ("thấp nhất", thap)):
        ra.append(tao_fact(_id(tien_to, "cuc_tri", "cao" if ten == "cao nhất" else "thap"),
                           f"{nhan} {ten} trong các nhóm: {ten_cua(r)}", v, "ratio", mau_so=r[khoa_chi_so[1]],
                           dinh_nghia="nhóm có giá trị " + ten + " do code xác định", thuc_the=thuc_the_cua(r),
                           caveat=caveat, tu_khoa_caveat=tu_khoa, loai="insight"))
    return ra

def xay_t1(d: dict, p: dict, ng: Nguong, nk: list, ngon_ngu: str = "DAX") -> KetQuaMau:
    """Dựng facts T1 từ số đếm `d` (n_all, n_cancel, n_arr, n_ontime, n_late, n_dep, n_dep_late, avg_arr) và phân vị `p`
    (median_arr, p95_arr)."""
    nguong_tre = int(ng["late_threshold_min"])
    n_all, n_cancel, n_arr = d["n_all"], d["n_cancel"], d["n_arr"]
    facts = [
        tao_fact("n_all", "Tổng số chuyến bay", n_all, "count", dinh_nghia="số dòng của fact_flight (mỗi dòng một chuyến theo lịch)"),
        tao_fact("n_cancel", "Số chuyến bị hủy", n_cancel, "count", dinh_nghia="chuyến không có dep_time (is_cancelled)"),
        tao_fact("n_arr", "Số chuyến có dữ liệu đến", n_arr, "count", dinh_nghia="chuyến có arr_delay; là mẫu số của tỷ lệ đúng giờ và tỷ lệ trễ"),
        tao_fact("n_ontime", "Số chuyến đúng giờ", d["n_ontime"], "count", dinh_nghia=f"arr_delay < {nguong_tre} phút"),
        tao_fact("n_late", "Số chuyến trễ", d["n_late"], "count", dinh_nghia=f"arr_delay >= {nguong_tre} phút"),
        tao_fact("otp_year", "Tỷ lệ đúng giờ cả năm", ti_le(d["n_ontime"], n_arr), "ratio", mau_so=n_arr,
                 dinh_nghia="số chuyến đúng giờ / số chuyến có dữ liệu đến"),
        tao_fact("late_rate_year", "Tỷ lệ trễ cả năm", ti_le(d["n_late"], n_arr), "ratio", mau_so=n_arr,
                 dinh_nghia="số chuyến trễ / số chuyến có dữ liệu đến"),
        tao_fact("cancel_rate_year", "Tỷ lệ hủy cả năm", ti_le(n_cancel, n_all), "ratio", mau_so=n_all,
                 dinh_nghia="số chuyến hủy / tổng số chuyến"),
        tao_fact("dep_late_rate_year", "Tỷ lệ trễ cất cánh cả năm", ti_le(d["n_dep_late"], d["n_dep"]), "ratio", mau_so=d["n_dep"],
                 dinh_nghia=f"số chuyến có dep_delay >= {nguong_tre} phút / số chuyến đã cất cánh"),
        tao_fact("avg_arr_delay", "Độ trễ đến trung bình (phút)", d["avg_arr"], "minutes", so_chu_so=2, mau_so=n_arr,
                 dinh_nghia="trung bình arr_delay trên chuyến có dữ liệu đến"),
        tao_fact("median_arr_delay", "Độ trễ đến trung vị (phút)", p["median_arr"], "minutes", so_chu_so=0, mau_so=n_arr,
                 dinh_nghia="trung vị arr_delay; số âm nghĩa là đến sớm"),
        tao_fact("p95_arr_delay", "Độ trễ đến P95 (phút)", p["p95_arr"], "minutes", so_chu_so=0, mau_so=n_arr,
                 dinh_nghia="95% chuyến có độ trễ đến thấp hơn mức này"),
        tao_fact("ctx_late_threshold", "Ngưỡng chuyến trễ (phút)", nguong_tre, "number", loai="context",
                 dinh_nghia="ngưỡng phân biệt đúng giờ và trễ"),
    ]
    kiem_tra_facts(facts)
    return KetQuaMau("T1", {}, facts, nk, ng.nguon, ngon_ngu)



def xay_t8(dong, ng: Nguong, nk: list, gioi_han: int, ten_yt, ngon_ngu: str = "DAX") -> KetQuaMau:
    """Dựng facts T8 từ các dòng theo ngày.

    ten_yt: [(mã, khóa số chuyến có yếu tố, tên, khóa mẫu số riêng của yếu tố)].
    """
    huy_thr, dg_thr = float(ng["anomaly_cancel_rate_pct"]), float(ng["anomaly_ontime_rate_pct"])
    khoa_tong = {"n"} | {k for t in ten_yt for k in (t[1], t[3])}
    tong = {k: sum(r[k] for r in dong) for k in khoa_tong}
    nen = {t[0]: ti_le(tong[t[1]], tong[t[3]]) for t in ten_yt}
    bat_thuong = []
    for r in dong:
        huy = ti_le(r["n_cancel"], r["n"])
        dg = ti_le(r["n_ontime"], r["n_arr"])
        if (huy is not None and huy * 100 >= huy_thr) or (dg is not None and dg * 100 < dg_thr):
            bat_thuong.append((r, huy, dg))
    bat_thuong.sort(key=lambda x: (-(x[1] or 0), x[2] if x[2] is not None else 1))
    facts = [
        tao_fact("so_ngay_bat_thuong", "Số ngày bất thường trong năm", len(bat_thuong), "count",
                 dinh_nghia=f"ngày có tỷ lệ hủy từ {huy_thr:g}% hoặc tỷ lệ đúng giờ dưới {dg_thr:g}%"),
        tao_fact("ctx_huy_thr", "Ngưỡng tỷ lệ hủy của ngày bất thường (%)", huy_thr, "number", so_chu_so=0, loai="context"),
        tao_fact("ctx_dg_thr", "Ngưỡng tỷ lệ đúng giờ của ngày bất thường (%)", dg_thr, "number", so_chu_so=0, loai="context"),
        tao_fact("ctx_gioi_han", "Số ngày được liệt kê (xếp theo tỷ lệ hủy giảm dần)", min(gioi_han, len(bat_thuong)), "number", loai="context"),
    ]
    for t in ten_yt:
        ma, nhan = t[0], t[2]
        facts.append(tao_fact(f"nen_{ma}", f"Tỷ lệ {nhan} trong cả năm (mức nền)", nen[ma], "ratio", mau_so=tong[t[3]],
                              dinh_nghia="trên các chuyến có dữ liệu thời tiết"))
    cv = "chỉ nói đi kèm, dữ liệu không chứng minh nguyên nhân"
    for r, huy, dg in bat_thuong[:gioi_han]:
        ngay = r["ngay"].isoformat()
        p = f"ngay_{ngay}"
        td = [ngay]
        facts.append(tao_fact(_id(p, "huy"), f"Tỷ lệ hủy ngày {ngay}", huy, "ratio", mau_so=r["n"], dinh_nghia="số chuyến hủy / tổng số chuyến trong ngày", thuc_the=td))
        facts.append(tao_fact(_id(p, "otp"), f"Tỷ lệ đúng giờ ngày {ngay}", dg, "ratio", mau_so=r["n_arr"] or None,
                              dinh_nghia="số chuyến đúng giờ / số chuyến có dữ liệu đến trong ngày", thuc_the=td) if dg is not None
                     else tao_fact(_id(p, "otp"), f"Tỷ lệ đúng giờ ngày {ngay} (không có chuyến nào có dữ liệu đến)", None, "ratio", thuc_the=td))
        for t in ten_yt:
            ma, khoa, nhan = t[0], t[1], t[2]
            v = ti_le(r[khoa], r[t[3]])
            if v is None or nen[ma] is None:
                continue
            so_sanh = "cao hơn" if v > nen[ma] else "thấp hơn" if v < nen[ma] else "bằng"
            facts.append(tao_fact(_id(p, ma), f"Tỷ lệ {nhan} trong ngày {ngay}", v, "ratio", mau_so=r[t[3]],
                                  dinh_nghia=f"{so_sanh} mức nền cả năm ({hien_thi(facts[[f['id'] for f in facts].index('nen_' + ma)])})",
                                  caveat=cv, tu_khoa_caveat=["đi kèm"], thuc_the=td))
    facts += insights.t8(dong, bat_thuong[:gioi_han], nen, ten_yt)
    kiem_tra_facts(facts)
    return KetQuaMau("T8", {"gioi_han": gioi_han}, facts, nk, ng.nguon, ngon_ngu)

MO_TA_MAU = {  # hiển thị cho người dùng (sidebar và thông báo từ chối): mô tả ngắn kèm câu hỏi mẫu
    "T1": "**Tổng quan cả năm** (đúng giờ, trễ, hủy), ví dụ: “Tỷ lệ hủy chuyến cả năm?”",
    "T2": "**Theo tháng**, ví dụ: “Tháng nào đúng giờ nhất?” hoặc “Tháng 1 có bao nhiêu chuyến hủy?”",
    "T3": "**So sánh các hãng ở một sân bay** (EWR, JFK, LGA), ví dụ: “Hãng nào đúng giờ nhất ở JFK?”",
    "T4": "**Theo giờ trong ngày**, ví dụ: “Giờ nào đúng giờ nhất?”",
    "T5": "**Điểm đến hay bị trễ**, ví dụ: “Top 5 điểm đến có tỷ lệ trễ cao nhất”",
    "T6": "**Thời tiết**, ví dụ: “Trời mưa có đi kèm tỷ lệ trễ cao hơn không?”",
    "T7": "**Tuổi máy bay**, ví dụ: “Máy bay cũ có đi kèm tỷ lệ trễ cao hơn máy bay mới không?”",
    "T8": "**Ngày bất thường** (hủy nhiều hoặc đúng giờ thấp) và thời tiết đi kèm: bấm nút “Giải thích ngày bất thường”",
    "T10": "**Data mining (Q9)**: nhóm các ngày và mô hình phân loại chuyến trễ, ví dụ: “Các ngày được chia thành những nhóm nào?” hoặc “Mô hình phân loại chuyến trễ tốt đến đâu?”",
}
