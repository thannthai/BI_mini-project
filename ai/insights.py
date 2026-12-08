"""Nhận xét so sánh do CODE tính sẵn (kind="insight"): xếp hạng, chênh lệch, gấp bao nhiêu lần, yếu tố nổi bật, tương quan.

LLM chỉ được dùng từ so sánh mạnh ("nhất", "gấp", "nổi bật", "chênh lệch") khi câu có dẫn một fact loại này (xem verify V7).
Mỗi hàm nhận các hàng kết quả SQL và trả về danh sách fact.
"""
import re
import statistics

from ai.facts import tao_fact, ti_le

PHAN_VN = {"Night": "đêm (0 đến 4 giờ)", "Morning": "sáng (5 đến 11 giờ)", "Afternoon": "chiều (12 đến 17 giờ)",
           "Evening": "tối (18 đến 23 giờ)"}


def _id(*p) -> str:
    return re.sub(r"\W+", "_", "_".join(str(x) for x in p)).strip("_").lower()


def _ni(id, nhan, v, don_vi, dn, *, so_chu_so=None, thuc_the=None, mau_so=None, cv=None, kw=None):
    return tao_fact(id, nhan, v, don_vi, so_chu_so=so_chu_so, mau_so=mau_so, dinh_nghia=dn, loai="insight",
                    thuc_the=thuc_the, caveat=cv, tu_khoa_caveat=kw)


def _pp(a, b):
    return None if a is None or b is None else (a - b) * 100


def _gap(a, b):
    return None if not a or not b else a / b


def t2(dong, thang):
    ra = []
    tong = {k: sum(r[k] for r in dong) for k in ("n", "n_cancel", "n_arr", "n_ontime")}
    nen_otp, nen_huy = ti_le(tong["n_ontime"], tong["n_arr"]), ti_le(tong["n_cancel"], tong["n"])
    ra.append(_ni("nen_otp_nam", "Tỷ lệ đúng giờ cả năm (mức nền để so sánh các tháng)", nen_otp, "ratio",
                  "tổng chuyến đúng giờ / tổng chuyến có dữ liệu đến của 12 tháng", mau_so=tong["n_arr"]))
    ra.append(_ni("nen_huy_nam", "Tỷ lệ hủy cả năm (mức nền để so sánh các tháng)", nen_huy, "ratio",
                  "tổng chuyến hủy / tổng số chuyến của 12 tháng", mau_so=tong["n"]))
    otp = [(r, ti_le(r["n_ontime"], r["n_arr"])) for r in dong if r["n_arr"]]
    huy = [(r, ti_le(r["n_cancel"], r["n"])) for r in dong if r["n"]]
    if thang:
        r = next((x for x in dong if x["thang"] == thang), None)
        if r:
            ra.append(_ni("chenh_otp_thang_so_voi_nam", f"Chênh lệch tỷ lệ đúng giờ tháng {thang} so với cả năm",
                          _pp(ti_le(r["n_ontime"], r["n_arr"]), nen_otp), "pp", "tỷ lệ tháng trừ tỷ lệ cả năm (điểm phần trăm)",
                          thuc_the=[f"tháng {thang}"]))
            ra.append(_ni("chenh_huy_thang_so_voi_nam", f"Chênh lệch tỷ lệ hủy tháng {thang} so với cả năm",
                          _pp(ti_le(r["n_cancel"], r["n"]), nen_huy), "pp", "tỷ lệ tháng trừ tỷ lệ cả năm (điểm phần trăm)",
                          thuc_the=[f"tháng {thang}"]))
        return ra
    if len(otp) > 1:
        cao, thap = max(otp, key=lambda x: x[1]), min(otp, key=lambda x: x[1])
        ra += [
            _ni("thang_otp_cao_nhat", f"Tháng có tỷ lệ đúng giờ cao nhất: tháng {cao[0]['thang']}", cao[1], "ratio",
                "tháng có tỷ lệ đúng giờ cao nhất do code xác định", thuc_the=[f"tháng {cao[0]['thang']}"], mau_so=cao[0]["n_arr"]),
            _ni("thang_otp_thap_nhat", f"Tháng có tỷ lệ đúng giờ thấp nhất: tháng {thap[0]['thang']}", thap[1], "ratio",
                "tháng có tỷ lệ đúng giờ thấp nhất do code xác định", thuc_the=[f"tháng {thap[0]['thang']}"], mau_so=thap[0]["n_arr"]),
            _ni("chenh_otp_cao_thap", "Chênh lệch tỷ lệ đúng giờ giữa tháng cao nhất và thấp nhất", _pp(cao[1], thap[1]), "pp",
                "tỷ lệ tháng cao nhất trừ tỷ lệ tháng thấp nhất (điểm phần trăm)"),
        ]
    if len(huy) > 1:
        c, t = max(huy, key=lambda x: x[1]), min(huy, key=lambda x: x[1])
        ra += [
            _ni("thang_huy_cao_nhat", f"Tháng có tỷ lệ hủy cao nhất: tháng {c[0]['thang']}", c[1], "ratio",
                "tháng có tỷ lệ hủy cao nhất do code xác định", thuc_the=[f"tháng {c[0]['thang']}"], mau_so=c[0]["n"]),
            _ni("thang_huy_thap_nhat", f"Tháng có tỷ lệ hủy thấp nhất: tháng {t[0]['thang']}", t[1], "ratio",
                "tháng có tỷ lệ hủy thấp nhất do code xác định", thuc_the=[f"tháng {t[0]['thang']}"], mau_so=t[0]["n"]),
        ]
    return ra


def t3(dong, san_bay_di, cv, kw):
    arr = [r for r in dong if r["n_arr"]]
    if len(arr) < 2:
        return []
    chung = ti_le(sum(r["n_ontime"] for r in arr), sum(r["n_arr"] for r in arr))
    otp = [(r, ti_le(r["n_ontime"], r["n_arr"])) for r in arr]
    cao, thap = max(otp, key=lambda x: x[1]), min(otp, key=lambda x: x[1])
    tren = sum(1 for _, v in otp if v > chung)
    k = dict(cv=cv, kw=kw)
    return [
        _ni(_id(san_bay_di, "otp_chung"), f"Tỷ lệ đúng giờ chung của các hãng đủ điều kiện tại {san_bay_di}", chung, "ratio",
            "tổng chuyến đúng giờ / tổng chuyến có dữ liệu đến của các hãng đủ điều kiện", mau_so=sum(r["n_arr"] for r in arr), **k),
        _ni(_id(san_bay_di, "chenh_cao_so_voi_chung"), f"Chênh lệch của hãng {cao[0]['ma']} (cao nhất) so với mức chung tại {san_bay_di}",
            _pp(cao[1], chung), "pp", "tỷ lệ đúng giờ của hãng trừ mức chung (điểm phần trăm)", thuc_the=[cao[0]["ma"], san_bay_di], **k),
        _ni(_id(san_bay_di, "chenh_thap_so_voi_chung"), f"Chênh lệch của hãng {thap[0]['ma']} (thấp nhất) so với mức chung tại {san_bay_di}",
            _pp(thap[1], chung), "pp", "tỷ lệ đúng giờ của hãng trừ mức chung (điểm phần trăm)", thuc_the=[thap[0]["ma"], san_bay_di], **k),
        _ni(_id(san_bay_di, "chenh_cao_thap"), f"Chênh lệch tỷ lệ đúng giờ giữa hãng cao nhất và thấp nhất tại {san_bay_di}",
            _pp(cao[1], thap[1]), "pp", "tỷ lệ hãng cao nhất trừ tỷ lệ hãng thấp nhất (điểm phần trăm)", **k),
        _ni(_id(san_bay_di, "so_hang_du_dieu_kien"), f"Số hãng đủ điều kiện so sánh tại {san_bay_di}", len(arr), "count",
            "số hãng có đủ số chuyến tối thiểu", so_chu_so=0, **k),
        _ni(_id(san_bay_di, "so_hang_tren_muc_chung"), f"Số hãng có tỷ lệ đúng giờ cao hơn mức chung tại {san_bay_di}", tren, "count",
            "số hãng có tỷ lệ đúng giờ lớn hơn mức chung", so_chu_so=0, **k),
    ]


def t4(dong, dong_phan, pham_vi, cv, kw, san_bay=None):
    """dong: các giờ đủ điều kiện; dong_phan: các buổi (gộp MỌI giờ của buổi, truy vấn riêng, không bỏ giờ nhỏ)."""
    ra = []
    k = dict(cv=cv, kw=kw)
    otp = []
    for a in dong_phan:
        p = a["phan"]
        v = ti_le(a["n_ontime"], a["n_arr"])
        ra.append(tao_fact(_id("phan", p, "otp"), f"Tỷ lệ đúng giờ buổi {PHAN_VN.get(p, p)} {pham_vi}", v, "ratio", mau_so=a["n_arr"],
                           dinh_nghia="gộp mọi giờ thuộc buổi này", thuc_the=[san_bay] if san_bay else None,
                           caveat=cv, tu_khoa_caveat=kw))
        if v is not None:
            otp.append((p, v, a))
    if len(otp) > 1:
        cao, thap = max(otp, key=lambda x: x[1]), min(otp, key=lambda x: x[1])
        ra += [
            _ni("phan_otp_cao_nhat", f"Buổi có tỷ lệ đúng giờ cao nhất {pham_vi}: {PHAN_VN.get(cao[0], cao[0])}", cao[1], "ratio",
                "buổi có tỷ lệ đúng giờ cao nhất do code xác định", mau_so=cao[2]["n_arr"], thuc_the=[san_bay] if san_bay else None, **k),
            _ni("phan_otp_thap_nhat", f"Buổi có tỷ lệ đúng giờ thấp nhất {pham_vi}: {PHAN_VN.get(thap[0], thap[0])}", thap[1], "ratio",
                "buổi có tỷ lệ đúng giờ thấp nhất do code xác định", mau_so=thap[2]["n_arr"], thuc_the=[san_bay] if san_bay else None, **k),
            _ni("phan_chenh_cao_thap", f"Chênh lệch tỷ lệ đúng giờ giữa buổi cao nhất và thấp nhất {pham_vi}", _pp(cao[1], thap[1]), "pp",
                "tỷ lệ buổi cao nhất trừ tỷ lệ buổi thấp nhất (điểm phần trăm)", thuc_the=[san_bay] if san_bay else None, **k),
        ]
    huy = [(r, ti_le(r["n_cancel"], r["n"])) for r in dong if r["n"]]
    tre = [(r, r["avg_arr"]) for r in dong if r["avg_arr"] is not None]
    if len(huy) > 1:
        c = max(huy, key=lambda x: x[1])
        ra.append(_ni("gio_huy_cao_nhat", f"Giờ cất cánh có tỷ lệ hủy cao nhất {pham_vi}: {c[0]['gio']} giờ", c[1], "ratio",
                      "giờ có tỷ lệ hủy cao nhất do code xác định", thuc_the=[f"{c[0]['gio']} giờ"], mau_so=c[0]["n"], **k))
    if len(tre) > 1:
        t = max(tre, key=lambda x: x[1])
        ra.append(_ni("gio_tre_tb_cao_nhat", f"Giờ cất cánh có độ trễ đến trung bình cao nhất {pham_vi}: {t[0]['gio']} giờ", t[1], "minutes",
                      "giờ có độ trễ đến trung bình cao nhất do code xác định", so_chu_so=2, thuc_the=[f"{t[0]['gio']} giờ"],
                      mau_so=t[0]["n_arr"], **k))
    return ra


def t5(dong_all, chon, cv, kw):
    arr = [r for r in dong_all if r["n_arr"]]
    if not arr or not chon:
        return []
    chung = ti_le(sum(r["n_late"] for r in arr), sum(r["n_arr"] for r in arr))
    dau = chon[0]
    v = ti_le(dau["n_late"], dau["n_arr"])
    k = dict(cv=cv, kw=kw)
    return [
        _ni("tre_chung_diem_den", "Tỷ lệ trễ chung của các điểm đến đủ điều kiện", chung, "ratio",
            "tổng chuyến trễ / tổng chuyến có dữ liệu đến của các điểm đến đủ điều kiện", mau_so=sum(r["n_arr"] for r in arr), **k),
        _ni("chenh_dau_bang_so_voi_chung", f"Chênh lệch của điểm đến đứng đầu ({dau['ma']}) so với mức chung", _pp(v, chung), "pp",
            "tỷ lệ trễ của điểm đến trừ mức chung (điểm phần trăm)", thuc_the=[dau["ma"]], **k),
        _ni("gap_dau_bang_so_voi_chung", f"Tỷ lệ trễ của điểm đến đứng đầu ({dau['ma']}) gấp bao nhiêu lần mức chung", _gap(v, chung),
            "times", "tỷ lệ trễ của điểm đến chia cho mức chung", thuc_the=[dau["ma"]], **k),
    ]


def t6(nhom_tt, ten_tt):
    """nhom_tt: {ma: {1: hàng_có, 0: hàng_không}}; ten_tt: {ma: tên yếu tố}."""
    ra, chenh_trung_binh = [], []
    for ma, g in nhom_tt.items():
        if 1 not in g or 0 not in g:
            continue
        co, kh = g[1], g[0]
        dl_co, dl_kh = ti_le(co["n_dep_late"], co["n_dep"]), ti_le(kh["n_dep_late"], kh["n_dep"])
        h_co, h_kh = ti_le(co["n_cancel"], co["n"]), ti_le(kh["n_cancel"], kh["n"])
        ten = ten_tt[ma]
        ra += [
            _ni(_id("chenh", ma, "dep_late"), f"Chênh lệch tỷ lệ trễ cất cánh giữa chuyến có và không có {ten}", _pp(dl_co, dl_kh), "pp",
                "tỷ lệ khi có yếu tố trừ tỷ lệ khi không có (điểm phần trăm); chỉ là sự đi kèm", thuc_the=[ten]),
            _ni(_id("gap", ma, "dep_late"), f"Tỷ lệ trễ cất cánh khi có {ten} gấp bao nhiêu lần khi không có", _gap(dl_co, dl_kh), "times",
                "tỷ lệ khi có yếu tố chia cho tỷ lệ khi không có", thuc_the=[ten]),
            _ni(_id("chenh", ma, "cancel"), f"Chênh lệch tỷ lệ hủy giữa chuyến có và không có {ten}", _pp(h_co, h_kh), "pp",
                "tỷ lệ khi có yếu tố trừ tỷ lệ khi không có (điểm phần trăm); chỉ là sự đi kèm", thuc_the=[ten]),
            _ni(_id("gap", ma, "cancel"), f"Tỷ lệ hủy khi có {ten} gấp bao nhiêu lần khi không có", _gap(h_co, h_kh), "times",
                "tỷ lệ khi có yếu tố chia cho tỷ lệ khi không có", thuc_the=[ten]),
        ]
        if dl_co is not None and dl_kh is not None:
            chenh_trung_binh.append((ma, _pp(dl_co, dl_kh)))
    if len(chenh_trung_binh) > 1:
        ma, v = max(chenh_trung_binh, key=lambda x: x[1])
        ra.append(_ni("yeu_to_noi_bat_dep_late", f"Yếu tố thời tiết đi kèm chênh lệch tỷ lệ trễ cất cánh lớn nhất: {ten_tt[ma]}", v, "pp",
                      "yếu tố có chênh lệch (có trừ không) lớn nhất trong các yếu tố, do code xác định; chỉ là sự đi kèm", thuc_the=[ten_tt[ma]]))
    return ra


def t7(dong, tre, cu, cv, kw):
    ra, theo_hang = [], {}
    for r in dong:
        theo_hang.setdefault(r["ma"], {})[r["nhom"]] = r
    chenh = []
    for ma, g in theo_hang.items():
        if "Old" in g and "New" in g and g["Old"]["n_arr"] and g["New"]["n_arr"]:
            v = _pp(ti_le(g["Old"]["n_late"], g["Old"]["n_arr"]), ti_le(g["New"]["n_late"], g["New"]["n_arr"]))
            chenh.append((ma, v))
            ra.append(_ni(_id(ma, "chenh_cu_moi"), f"Chênh lệch tỷ lệ trễ của hãng {ma} giữa máy bay cũ ({cu} tuổi trở lên) và mới (dưới {tre} tuổi)",
                          v, "pp", "tỷ lệ trễ máy bay cũ trừ máy bay mới (điểm phần trăm); chỉ là sự đi kèm", thuc_the=[ma], cv=cv, kw=kw))
    if chenh:
        ra.append(_ni("so_hang_so_sanh_duoc", "Số hãng có đủ dữ liệu cả máy bay cũ và mới để so sánh", len(chenh), "count",
                      "hãng có cả hai nhóm tuổi đủ số chuyến tối thiểu", so_chu_so=0, cv=cv, kw=kw))
        ra.append(_ni("so_hang_cu_tre_hon_moi", "Số hãng có máy bay cũ trễ nhiều hơn máy bay mới", sum(1 for _, v in chenh if v > 0), "count",
                      "hãng có chênh lệch cũ trừ mới lớn hơn 0", so_chu_so=0, cv=cv, kw=kw))
        if len(chenh) > 1:
            ma, v = max(chenh, key=lambda x: abs(x[1]))
            ra.append(_ni("hang_chenh_cu_moi_lon_nhat", f"Hãng có chênh lệch tuyệt đối giữa máy bay cũ và mới lớn nhất: {ma}", v, "pp",
                          "hãng có |chênh lệch cũ trừ mới| lớn nhất do code xác định", thuc_the=[ma], cv=cv, kw=kw))
    return ra


def tuong_quan(x, y):
    """Hệ số tương quan Pearson; None nếu không đủ dữ liệu hoặc phương sai bằng 0."""
    cap = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(cap) < 3:
        return None
    try:
        return statistics.correlation([a for a, _ in cap], [b for _, b in cap])
    except statistics.StatisticsError:
        return None


def t8(dong_all, hien_thi_ngay, nen, ten_yt):
    """dong_all: mọi ngày; hien_thi_ngay: [(hàng, huy, dg)] các ngày được liệt kê; nen: {ma: tỷ lệ nền}; ten_yt: [(ma, khoá, tên)]."""
    ra = []
    huy_ca_nam = [ti_le(r["n_cancel"], r["n"]) for r in dong_all]
    for t in ten_yt:
        ma, khoa, ten = t[0], t[1], t[2]
        mau = t[3]  # khóa mẫu số riêng của yếu tố
        share = [ti_le(r[khoa], r[mau]) for r in dong_all]
        r_ = tuong_quan(share, huy_ca_nam)
        if r_ is not None:
            ra.append(_ni(_id("tuong_quan", ma, "huy"), f"Hệ số tương quan giữa tỷ lệ {ten} và tỷ lệ hủy theo ngày trong cả năm", r_, "number",
                          "hệ số Pearson trên các ngày trong năm (-1 đến 1); chỉ mô tả mức đi cùng nhau, không chứng minh nguyên nhân", so_chu_so=2))
        n_cao = 0
        for r, _, _ in hien_thi_ngay:
            v = ti_le(r[khoa], r[mau])
            if v is not None and nen.get(ma) and v > nen[ma]:
                n_cao += 1
        ra.append(_ni(_id("so_ngay", ma, "cao_hon_nen"), f"Số ngày được liệt kê có {ten} cao hơn mức nền", n_cao, "count",
                      "đếm trong các ngày bất thường được liệt kê", so_chu_so=0))
    for r, _, _ in hien_thi_ngay:
        ngay = r["ngay"].isoformat()
        cu = []
        for t in ten_yt:
            ma, khoa, ten = t[0], t[1], t[2]
            v = ti_le(r[khoa], r[t[3]])
            if v is not None and nen.get(ma):
                cu.append((ma, ten, v / nen[ma]))
        if cu and max(x[2] for x in cu) > 1:  # chỉ gọi là "nổi bật" khi thật sự cao hơn mức nền
            ma, ten, g = max(cu, key=lambda x: x[2])
            ra.append(_ni(_id("noi_bat", ngay), f"Yếu tố thời tiết nổi bật nhất trong ngày {ngay}: {ten}. Tỷ lệ trong ngày gấp bao nhiêu lần tỷ lệ cả năm", g, "times",
                          "yếu tố có tỷ lệ trong ngày chia mức nền lớn nhất; chỉ là sự đi kèm, không chứng minh nguyên nhân", thuc_the=[ngay, ten]))
    return ra
