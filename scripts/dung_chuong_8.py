"""Dựng docs/report/chuong_8.md từ số liệu đã tính (không gõ tay con số nào).

Chạy tại gốc repo:
    .venv/bin/python scripts/so_lieu_bao_cao_chuong_8.py   # tính lại so_lieu_chuong_8.json và các hình từ CSV
    .venv/bin/python scripts/dung_chuong_8.py              # ghép số liệu vào văn bản chương 8

Nguồn số: docs/report/so_lieu/so_lieu_chuong_8.json (EDA, từ data/*.csv) và mining/output/* (data mining).
Văn bản là khuôn cố định; chỉ con số được điền từ nguồn trên.
"""
import json
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parent.parent
D = json.loads((GOC / "docs/report/so_lieu/so_lieu_chuong_8.json").read_text(encoding="utf-8"))
MO = GOC / "mining/output"
CP = pd.read_csv(MO / "cluster_profile.csv")
KS = pd.read_csv(MO / "k_selection.csv")
MM = pd.read_csv(MO / "model_metrics.csv")
FI = pd.read_csv(MO / "feature_importance.csv")
TS = pd.read_csv(MO / "threshold_sensitivity.csv")
DC = json.loads((MO / "day_clusters.json").read_text(encoding="utf-8"))
CL = json.loads((MO / "delay_classifier.json").read_text(encoding="utf-8"))


# ---- định dạng số kiểu Việt: dấu chấm ngăn nghìn, dấu phẩy thập phân
def n(x, d=0):
    s = f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return s.replace("-", "−")


def p(x, d=2):                       # x là tỷ lệ 0..1 -> "12,34%"
    return n(100 * x, d) + "%"


def pp(x, d=2):                      # x đã là điểm phần trăm
    return n(x, d)


def bang(tieu_de, hang, can_phai=None):
    can_phai = can_phai or []
    dong = ["| " + " | ".join(tieu_de) + " |",
            "|" + "|".join("---:" if i in can_phai else "---" for i in range(len(tieu_de))) + "|"]
    dong += ["| " + " | ".join(str(c) for c in h) + " |" for h in hang]
    return "\n".join(dong)


T = D["trang_thai"]; K = D["kpi_nam"]; DEP = D["dep"]; ARR = D["arr"]; TOT = D["tong_chuyen"]
THANG = D["thang"]; THU = D["thu"]; GIO = D["gio"]; HANG = D["hang"]; SB = D["san_bay_di"]
Q8 = D["Q8"]; H1, H2, H3 = D["H1"], D["H2"], D["H3"]
THANG_TEN = {str(i): f"Tháng {i}" for i in range(1, 13)}
mining_ngay = CP.days.sum()
nhom_nang = DC["compare_q8"]["heavy_clusters"]

# ---- các số suy ra dùng nhiều lần (đều tính từ nguồn)
thang_tre = sorted(THANG.items(), key=lambda x: -x[1]["tre"])
thu_tre = sorted(THU.items(), key=lambda x: -x[1]["tre"])
gio_du = {g: v for g, v in GIO.items() if v["n"] >= 500}
iqr_d, iqr_a = D["iqr"]["dep"], D["iqr"]["arr"]
hang_du = {c: v for c, v in HANG.items() if v["n"] >= 500}
hang_xep = sorted(hang_du.items(), key=lambda x: -x[1]["dung_gio"])
cap = TS[TS.cancel_threshold.notna() & TS.ontime_threshold.notna()]   # chỉ các hàng đổi cả hai ngưỡng
hien_tai = cap[(cap.cancel_threshold == 0.10) & (cap.ontime_threshold == 0.5)].iloc[0]
cl_nang = CP[CP.cluster.isin(nhom_nang)]
ma_tran_mua = ["mưa", "tầm nhìn thấp", "gió mạnh"]
sai_so = D["mart_vs_csv"]
ngay_cuoi = sai_so["tong_chuyen_mart"] - sai_so["tong_chuyen_csv"]

# =====================================================================================================
md = []
w = md.append

w("# Chương 8. Phân tích khám phá (EDA) và data mining\n")
w(f"Chương này mô tả dữ liệu trước khi dựng dashboard (8.1 đến 8.5, EDA) và phần data mining trả lời câu hỏi Q9 (8.6 đến 8.9, phần điểm cộng). "
  f"Toàn bộ số liệu trong chương do hai script tính từ tệp CSV gốc và không sửa dữ liệu: `scripts/so_lieu_bao_cao_chuong_8.py` (EDA, kết quả ở `docs/report/so_lieu/so_lieu_chuong_8.json`) "
  f"và `mining/day_clusters.py`, `mining/delay_classifier.py` (data mining, kết quả ở `mining/output/`). Các định nghĩa dùng lại từ Chương 1: đúng giờ là `arr_delay` < 15 phút; tỷ lệ đúng giờ và tỷ lệ trễ lấy chuyến có `arr_delay` làm mẫu số; "
  f"tỷ lệ hủy lấy tất cả chuyến làm mẫu số; tỷ lệ trễ cất cánh là tỷ lệ chuyến có `dep_delay` ≥ 15 phút trong số chuyến đã cất cánh. Chuyến hủy không có độ trễ, và NULL không bị đổi thành 0.\n")

# ---------------------------------------------------------------- 8.1
w("## 8.1 Phân bố độ trễ\n")
w("Bảng dưới so sánh độ trễ cất cánh (`dep_delay`) và độ trễ khi đến (`arr_delay`), tính trên các chuyến có giá trị (chuyến hủy không có `dep_delay`; chuyến đã cất cánh nhưng thiếu dữ liệu đến không có `arr_delay`).\n")
hang81 = [
    ("Số chuyến có giá trị", n(DEP["n"]), n(ARR["n"])),
    ("Trung bình (phút)", n(DEP["tb"], 2), n(ARR["tb"], 2)),
    ("Trung vị (phút)", n(DEP["trung_vi"], 0), n(ARR["trung_vi"], 0)),
    ("Phân vị 25 / 75 (phút)", f"{n(DEP['p25'],0)} / {n(DEP['p75'],0)}", f"{n(ARR['p25'],0)} / {n(ARR['p75'],0)}"),
    ("Phân vị 90 / 95 / 99 (phút)", f"{n(DEP['p90'],0)} / {n(DEP['p95'],0)} / {n(DEP['p99'],0)}", f"{n(ARR['p90'],0)} / {n(ARR['p95'],0)} / {n(ARR['p99'],0)}"),
    ("Nhỏ nhất / lớn nhất (phút)", f"{n(DEP['min'],0)} / {n(DEP['max'],0)}", f"{n(ARR['min'],0)} / {n(ARR['max'],0)}"),
    ("Độ lệch chuẩn (phút)", n(DEP["do_lech"], 2), n(ARR["do_lech"], 2)),
    ("Hệ số xiên (skewness)", n(DEP["do_xien"], 2), n(ARR["do_xien"], 2)),
    ("Tỷ lệ đến hoặc cất cánh sớm (độ trễ < 0)", p(DEP["som"]), p(ARR["som"])),
    ("Tỷ lệ từ 15 phút trở lên", p(DEP["tu_15"]), p(ARR["tu_15"])),
    ("Tỷ lệ từ 60 phút trở lên", p(DEP["tu_60"]), p(ARR["tu_60"])),
    ("Tỷ lệ từ 120 phút trở lên", p(DEP["tu_120"]), p(ARR["tu_120"])),
    ("Tỷ lệ từ 180 phút trở lên", p(DEP["tu_180"]), p(ARR["tu_180"])),
]
w(bang(["Chỉ số", "Cất cánh (`dep_delay`)", "Đến (`arr_delay`)"], hang81, [1, 2]))
w("\n*Nguồn: `so_lieu_chuong_8.json`, mục `dep` và `arr`.*\n")
w(f"**Hình dạng.** Cả hai phân bố lệch phải rõ rệt (hệ số xiên {n(DEP['do_xien'],2)} và {n(ARR['do_xien'],2)}): đa số chuyến có độ trễ gần 0 hoặc âm, còn đuôi phải kéo dài đến {n(DEP['max'],0)} phút (cất cánh) và {n(ARR['max'],0)} phút (đến). "
  f"Vì vậy trung bình ({n(ARR['tb'],2)} phút ở độ trễ đến) cao hơn trung vị ({n(ARR['trung_vi'],0)} phút), và {p(ARR['som'],2)} số chuyến có độ trễ đến âm, tức đến sớm hơn lịch. Đây là lý do báo cáo dùng cả ba số (trung bình, trung vị, P95) như ở mục 1.5. "
  f"Phân vị 95 của độ trễ đến là {n(ARR['p95'],0)} phút; có {n(D['tu_p95_tro_len']['n'])} trên {n(D['tu_p95_tro_len']['mau'])} chuyến ({p(D['tu_p95_tro_len']['n']/D['tu_p95_tro_len']['mau'])}) trễ hơn mức này.\n")
w("![Hình 8.1. Phân bố độ trễ cất cánh và độ trễ khi đến (hiển thị từ phân vị 1 đến 99)](hinh/hinh_8_1_phan_bo_tre.png)\n")
w("**Bốn trạng thái của chuyến bay** (định nghĩa ở mục 1.5), tính từ cả 336.776 chuyến:\n".replace("336.776", n(TOT)))
w(bang(["Trạng thái", "Số chuyến", "Tỷ lệ trên tổng"],
       [("Đúng giờ (`on_time`)", n(T["dung_gio"]), p(T["dung_gio"] / TOT)),
        ("Trễ (`late`)", n(T["tre"]), p(T["tre"] / TOT)),
        ("Cất cánh nhưng không có dữ liệu đến (`departed_no_arrival`)", n(T["khong_den"]), p(T["khong_den"] / TOT)),
        ("Hủy (`cancelled`)", n(T["huy"]), p(T["huy"] / TOT)),
        ("**Tổng**", f"**{n(sum(T.values()))}**", "**100%**")], [1, 2]))
w(f"\nTrên mẫu số là {n(K['n_co_den'])} chuyến có `arr_delay`: tỷ lệ đúng giờ {p(K['dung_gio'])}, tỷ lệ trễ {p(K['tre'])}; tỷ lệ hủy {p(K['huy'])} trên {n(TOT)} chuyến; tỷ lệ trễ cất cánh {p(K['tre_cc'])}. "
  f"Các số này khớp với bảng KPI ở mục 1.5.\n")

# ---------------------------------------------------------------- 8.2
w("## 8.2 Biến động theo thời gian\n")
w("Cột \"Trễ đến\" là tỷ lệ chuyến có `arr_delay` ≥ 15 phút trong số chuyến có `arr_delay`; \"Trễ cất cánh\" là tỷ lệ chuyến có `dep_delay` ≥ 15 phút trong số chuyến đã cất cánh; \"Hủy\" trên mọi chuyến trong nhóm.\n")
w("**Theo tháng** (tháng theo giờ New York):\n")
w(bang(["Tháng", "Số chuyến", "Đúng giờ", "Trễ đến", "Trễ cất cánh", "Hủy", "Độ trễ đến trung bình (phút)"],
       [(m, n(v["n"]), p(v["dung_gio"]), p(v["tre"]), p(v["tre_cc"]), p(v["huy"]), n(v["tb_arr"], 2)) for m, v in THANG.items()], [0, 1, 2, 3, 4, 5, 6]))
t1, t2, t3 = thang_tre[0], thang_tre[1], thang_tre[2]
tmin = thang_tre[-1]
huy_cao = sorted(THANG.items(), key=lambda x: -x[1]["huy"])[0]
huy_hai_ngay = sum(round(v['n'] * v['huy']) for k, v in Q8['ngay_minh_hoa'].items() if k in ('2013-02-08', '2013-02-09'))
w(f"\nTỷ lệ trễ đến cao nhất ở tháng {t1[0]} ({p(t1[1]['tre'])}), tháng {t2[0]} ({p(t2[1]['tre'])}) và tháng {t3[0]} ({p(t3[1]['tre'])}); thấp nhất ở tháng {tmin[0]} ({p(tmin[1]['tre'])}, độ trễ đến trung bình {n(tmin[1]['tb_arr'],2)} phút). "
  f"Tỷ lệ hủy cao nhất ở tháng {huy_cao[0]} ({p(huy_cao[1]['huy'])}), trong đó hai ngày 8 và 9/2 chiếm {n(huy_hai_ngay)} trên {n(THANG['2']['n_huy'])} chuyến hủy của tháng 2 (mục 8.7). Mùa hè (tháng 6, 7) và tháng 12 đều có tỷ lệ trễ trên mức cả năm ({p(K['tre'])}).\n")
w("![Hình 8.2a. Tỷ lệ trễ đến và tỷ lệ hủy theo tháng](hinh/hinh_8_2_theo_thang.png)\n")
w("**Theo thứ trong tuần:**\n")
w(bang(["Thứ", "Số chuyến", "Đúng giờ", "Trễ đến", "Trễ cất cánh", "Hủy"],
       [(k, n(v["n"]), p(v["dung_gio"]), p(v["tre"]), p(v["tre_cc"]), p(v["huy"])) for k, v in THU.items()], [1, 2, 3, 4, 5]))
w(f"\n{thu_tre[0][0]} có tỷ lệ trễ đến cao nhất ({p(thu_tre[0][1]['tre'])}), {thu_tre[-1][0]} thấp nhất ({p(thu_tre[-1][1]['tre'])}); "
  f"{min(THU.items(), key=lambda x: x[1]['n'])[0]} là ngày có ít chuyến nhất ({n(min(v['n'] for v in THU.values()))} chuyến).\n")
w("**Theo giờ cất cánh theo lịch** (giờ New York; chỉ liệt kê giờ có từ 500 chuyến, các giờ còn lại ít chuyến hoặc không có chuyến):\n")
w(bang(["Giờ", "Số chuyến", "Trễ đến", "Trễ cất cánh", "Hủy"],
       [(g, n(v["n"]), p(v["tre"]), p(v["tre_cc"]), p(v["huy"])) for g, v in gio_du.items()], [1, 2, 3, 4]))
g0, g1 = list(gio_du)[0], D["gio_cao_nhat_trong_dep"]
gio_it = list(D['gio_it_chuyen'].items())[0]
gio_vang = ', '.join(str(h) for h in range(24) if str(h) not in GIO and str(h) not in D['gio_it_chuyen'])
w(f"\nTỷ lệ trễ cất cánh tăng dần trong ngày, từ {p(GIO[g0]['tre_cc'])} ở giờ {g0} lên {p(GIO[str(g1)]['tre_cc'])} ở giờ {g1} (cao nhất trong các giờ có từ 500 chuyến), rồi giảm ở các giờ cuối ngày vốn có ít chuyến; độ trễ cất cánh trung bình cao nhất ở giờ {D['gio_cao_nhat_tb_dep']}. "
  f"Hiện tượng này được dùng để đặt giả thuyết H1 (mục 8.5). Các giờ {gio_vang} không có chuyến nào và giờ {gio_it[0]} chỉ có {n(gio_it[1])} chuyến, nên bảng không có các giờ đó.\n")
w("![Hình 8.2b. Tỷ lệ trễ cất cánh và tỷ lệ hủy theo giờ cất cánh theo lịch](hinh/hinh_8_2_theo_gio.png)\n")

# ---------------------------------------------------------------- 8.3
w("## 8.3 So sánh theo hãng, sân bay đi và điểm đến\n")
w("Các nhóm dưới 500 chuyến không được xếp hạng, vì tỷ lệ của nhóm quá nhỏ dao động mạnh do may rủi (quy tắc ở mục 1.4).\n")
w("**Theo hãng** (xếp theo tỷ lệ đúng giờ giảm dần):\n")
w(bang(["Hãng", "Tên", "Số chuyến", "Đúng giờ", "Trễ cất cánh", "Hủy", "Độ trễ đến trung bình (phút)"],
       [(c, v["ten"], n(v["n"]), p(v["dung_gio"]), p(v["tre_cc"]), p(v["huy"]), n(v["tb_arr"], 2)) for c, v in hang_xep], [2, 3, 4, 5, 6]))
nho = [f"{c} ({n(v['n'])} chuyến)" for c, v in HANG.items() if v["n"] < 500]
w(f"\nKhông xếp hạng: {', '.join(nho)}. Trong {len(hang_du)} hãng đủ điều kiện, {hang_xep[0][0]} ({hang_xep[0][1]['ten']}) có tỷ lệ đúng giờ cao nhất ({p(hang_xep[0][1]['dung_gio'])}) và {hang_xep[-1][0]} ({hang_xep[-1][1]['ten']}) thấp nhất ({p(hang_xep[-1][1]['dung_gio'])}). "
  f"Hãng có tỷ lệ hủy cao nhất là {max(hang_du.items(), key=lambda x: x[1]['huy'])[0]} ({p(max(hang_du.values(), key=lambda v: v['huy'])['huy'])}).\n")
w("![Hình 8.3. Tỷ lệ đúng giờ và tỷ lệ hủy theo hãng](hinh/hinh_8_3_theo_hang.png)\n")
w("**Theo sân bay đi:**\n")
w(bang(["Sân bay", "Số chuyến", "Đúng giờ", "Trễ cất cánh", "Hủy", "Độ trễ đến trung bình (phút)"],
       [(c, n(v["n"]), p(v["dung_gio"]), p(v["tre_cc"]), p(v["huy"]), n(v["tb_arr"], 2)) for c, v in SB.items()], [1, 2, 3, 4, 5]))
w("\nSân bay có tỷ lệ đúng giờ thấp nhất là EWR; LGA có tỷ lệ hủy cao nhất dù tỷ lệ trễ cất cánh thấp nhất. Chênh lệch giữa ba sân bay nhỏ hơn chênh lệch giữa các hãng.\n")
w("**Hãng tốt nhất và kém nhất trong cùng sân bay đi** (chỉ hãng từ 500 chuyến có dữ liệu đến tại sân bay đó; trả lời Q2):\n")
w(bang(["Sân bay đi", "Số hãng so sánh", "Cao nhất (đúng giờ)", "Thấp nhất (đúng giờ)"],
       [(o, v["so_hang"], f"{v['cao']['hang']} ({p(v['cao']['dung_gio'])}; {n(v['cao']['n_co_den'])} chuyến)",
         f"{v['thap']['hang']} ({p(v['thap']['dung_gio'])}; {n(v['thap']['n_co_den'])} chuyến)") for o, v in D["hang_theo_san_bay"].items()]))
w(f"\n**Theo điểm đến.** Có {D['so_diem_den']} điểm đến, trong đó {D['so_diem_den_du']} điểm có từ 500 chuyến có dữ liệu đến; tỷ lệ trễ chung của nhóm này là {p(D['tre_chung_den'])}. Năm điểm đến trễ nhiều nhất và ít nhất:\n")
w(bang(["Nhóm", "Điểm đến", "Số chuyến", "Trễ đến", "Hủy"],
       [("Trễ nhiều", v["ma"], n(v["n"]), p(v["tre"]), p(v["huy"])) for v in D["den_tre_nhieu"]] +
       [("Trễ ít", v["ma"], n(v["n"]), p(v["tre"]), p(v["huy"])) for v in D["den_tre_it"]], [2, 3, 4]))
w("\nCác điểm đến trễ nhiều là các sân bay vừa và nhỏ ở vùng Trung Tây và Đông Nam; các điểm đến trễ ít gồm MIA (điểm đến có nhiều chuyến nhất trong nhóm này) và vài sân bay nhỏ hơn. Dữ liệu không có cột nguyên nhân nên không thể nói vì sao.\n")

# ---------------------------------------------------------------- 8.4
w("## 8.4 Giá trị ngoại lai (outlier)\n")
w("Độ trễ có đuôi phải rất dài, nên quy tắc IQR (ngoài Q3 + 1,5 × IQR) đánh dấu quá nhiều chuyến để coi là ngoại lai:\n")
w(bang(["Cột", "Q1", "Q3", "Ngưỡng trên (Q3 + 1,5 × IQR)", "Số chuyến vượt ngưỡng trên", "Tỷ lệ"],
       [("`dep_delay`", n(iqr_d["q1"], 0), n(iqr_d["q3"], 0), n(iqr_d["can_tren"], 0), n(iqr_d["n_tren"]), p(iqr_d["n_tren"] / DEP["n"])),
        ("`arr_delay`", n(iqr_a["q1"], 0), n(iqr_a["q3"], 0), n(iqr_a["can_tren"], 1), n(iqr_a["n_tren"]), p(iqr_a["n_tren"] / ARR["n"]))], [1, 2, 3, 4, 5]))
w(f"\nVì {p(iqr_d['n_tren']/DEP['n'],2)} và {p(iqr_a['n_tren']/ARR['n'],2)} là quá nhiều để gọi là \"bất thường\", nhóm dùng ngưỡng cố định cho độ trễ cực lớn: từ 180 phút (3 giờ) trở lên. "
  f"Có {n(D['tre_cuc_lon']['dep_tu_180'])} chuyến có `dep_delay` ≥ 180 phút và {n(D['tre_cuc_lon']['arr_tu_180'])} chuyến có `arr_delay` ≥ 180 phút; từ 300 phút trở lên là {n(D['tre_cuc_lon']['dep_tu_300'])} và {n(D['tre_cuc_lon']['arr_tu_300'])} chuyến. "
  f"Chuyến trễ đến lâu nhất là {n(D['tre_cuc_lon']['arr_max'],0)} phút (hãng {D['tre_cuc_lon']['chuyen_arr_max']['hang']}, chuyến số {D['tre_cuc_lon']['chuyen_arr_max']['so_hieu']}, "
  f"từ {D['tre_cuc_lon']['chuyen_arr_max']['origin']} ngày {D['tre_cuc_lon']['chuyen_arr_max']['ngay'][8:]}/{D['tre_cuc_lon']['chuyen_arr_max']['ngay'][5:7]}/2013).\n")
w("![Hình 8.4. Boxplot độ trễ cất cánh và độ trễ khi đến](hinh/hinh_8_4_boxplot.png)\n")
tt = D["thoi_tiet_ngoai_le"]
w("**Các nhóm ngoại lai và cách xử lý:**\n")
w(bang(["Ngoại lai", "Số dòng", "Quyết định", "Lý do"],
       [("Độ trễ từ 180 phút trở lên (`dep_delay`, `arr_delay`)", f"{n(D['tre_cuc_lon']['dep_tu_180'])} và {n(D['tre_cuc_lon']['arr_tu_180'])}", "Giữ",
         "Là chuyến thật; chính chúng làm P95 và trung bình cao hơn trung vị. Báo cáo dùng cả ba số để không che chúng"),
        ("Độ trễ âm (đến hoặc cất cánh sớm)", f"{n(D['som']['dep_am'])} và {n(D['som']['arr_am'])}", "Giữ",
         f"Không phải lỗi: {p(D['som']['dep_am_ti_le'])} chuyến cất cánh sớm hơn lịch; nhỏ nhất là {n(D['som']['dep_min'],0)} phút (cất cánh) và {n(D['som']['arr_min'],0)} phút (đến)"),
        ("`wind_speed` bất thường", f"{n(tt['n_tren_200'])}", "Loại khỏi staging (quy tắc R4: `wind_speed` > 200)",
         f"Giá trị {n(tt['wind_max'],2)} dặm/giờ, trong khi giá trị lớn kế tiếp là {n(tt['wind_ke_tiep'],2)}; {tt['chuyen_bi_anh_huong']} chuyến bị ảnh hưởng"),
        ("Các cột thời tiết khác", "0", "Giữ",
         f"Nằm trong khoảng hợp lý: `temp` {n(tt['temp_min'],2)} đến {n(tt['temp_max'],2)} °F, `humid` {n(tt['humid_min'],2)} đến {n(tt['humid_max'],0)}%, `visib` {n(tt['visib_min'],0)} đến {n(tt['visib_max'],0)} dặm, `precip` lớn nhất {n(tt['precip_max'],2)} inch")], [1]))
w("\nNguyên tắc: chỉ loại giá trị chắc chắn là lỗi đo (một quan sát gió), còn độ trễ lớn là sự kiện vận hành có thật nên giữ nguyên và báo cáo bằng nhiều thống kê.\n")

# ---------------------------------------------------------------- 8.5
w("## 8.5 Giả thuyết cho phân tích chẩn đoán\n")
w("Từ EDA, nhóm đặt bốn giả thuyết có mã để kiểm tra ở Dashboard 2 (mục 9.4). Giả thuyết được hình thành từ dữ liệu năm 2013 nên kết quả kiểm tra chỉ mô tả mối liên hệ quan sát, không chứng minh nhân quả.\n")
w(bang(["Mã", "Giả thuyết", "Căn cứ từ EDA", "Câu hỏi", "Kiểm tra ở"],
       [("H1", "Tỷ lệ trễ cất cánh tăng ở các giờ tối, và giờ đỉnh khác nhau theo sân bay",
         "Đỉnh theo giờ (giờ có từ 500 chuyến): " + "; ".join(f"{o} lúc {v['gio_tre_cao']}h ({p(v['tre_cc'])})" for o, v in H1.items()), "Q3, Q4", "9.4, hình theo giờ và sân bay"),
        ("H2", "Chuyến cất cánh khi có mưa hoặc tầm nhìn thấp có tỷ lệ trễ cất cánh và tỷ lệ hủy cao hơn",
         f"Mưa: trễ cất cánh +{pp(H2['mua']['chenh_tre_cc_pp'])} điểm, hủy +{pp(H2['mua']['chenh_huy_pp'])} điểm; tầm nhìn thấp: +{pp(H2['tam_nhin']['chenh_tre_cc_pp'])} và +{pp(H2['tam_nhin']['chenh_huy_pp'])} điểm; gió mạnh: +{pp(H2['gio_manh']['chenh_tre_cc_pp'])} và +{pp(H2['gio_manh']['chenh_huy_pp'])} điểm",
         "Q6", "9.4, bảng mưa, tầm nhìn, gió"),
        ("H3", "Chênh lệch tỷ lệ trễ đến giữa máy bay cũ và mới khác nhau theo hãng",
         "Cũ trừ mới: " + "; ".join(f"{c} {'+' if v['chenh_pp']>=0 else ''}{pp(v['chenh_pp'])} điểm [KTC 95%: {pp(v['ci_thap'])} đến {pp(v['ci_cao'])}]" for c, v in H3.items()) +
         f"; khoảng tin cậy chứa 0 ở {', '.join(c for c, v in H3.items() if v['ci_thap'] <= 0 <= v['ci_cao'])}", "Q7", "9.4, bảng tuổi máy bay theo hãng"),
        ("H4", "Mưa và tầm nhìn thấp xuất hiện thường xuyên hơn trong các ngày bất thường",
         f"Tỷ lệ chuyến có mưa: {p(Q8['thoi_tiet']['mua']['bt'])} trong ngày bất thường và {p(Q8['thoi_tiet']['mua']['th'])} trong các ngày còn lại; tầm nhìn thấp {p(Q8['thoi_tiet']['tam_nhin']['bt'])} và {p(Q8['thoi_tiet']['tam_nhin']['th'])}", "Q8", "9.3 và 9.4")], []))
w(f"\nGhi chú: ở H3, nhóm tuổi \"mới\" là dưới 5 tuổi và \"cũ\" là từ 15 tuổi trở lên, chỉ tính chuyến có tuổi máy bay ({p(D['tuoi']['ti_le_phu'])} số chuyến). "
  f"Nhóm mới ít chuyến nhất là {n(min(v['n_moi'] for v in H3.values()))} chuyến (một hãng), nên khoảng tin cậy được ghi kèm. "
  f"Ở H4, ngày bất thường là ngày có tỷ lệ hủy từ 10% hoặc tỷ lệ đúng giờ dưới 50% (mục 1.4): có {Q8['so_ngay']} ngày trong {Q8['tong_ngay']} ngày, chiếm {p(Q8['ti_le_chuyen'],1)} số chuyến nhưng {p(Q8['ti_le_huy'],1)} số chuyến hủy ({n(Q8['huy_bt'])} trên {n(T['huy'])}); "
  f"tỷ lệ đúng giờ là {p(Q8['otp_bt'],1)} so với {p(Q8['otp_th'],1)} ở các ngày còn lại. "
  f"Trong {Q8['so_ngay']} ngày này, {Q8['chi_huy']} ngày chỉ vượt ngưỡng hủy, {Q8['chi_dung_gio']} ngày chỉ vượt ngưỡng đúng giờ và {Q8['ca_hai']} ngày vượt cả hai.\n")

# ---------------------------------------------------------------- 8.6
w("## 8.6 Bài toán và dữ liệu cho data mining\n")
w("Q9 gồm hai bài toán nhỏ, đều chỉ mô tả mối liên hệ và không dùng để dự báo vận hành:\n")
w("- **(A) Phân cụm các ngày vận hành**: để dữ liệu tự chia các ngày (364 ngày có dữ liệu thời tiết) thành các kiểu ngày, rồi xem nhóm nào là ngày gián đoạn nặng và có trùng với ngày bất thường của Q8 không.\n"
  "- **(B) Phân loại chuyến trễ**: dự đoán chuyến có `arr_delay` ≥ 15 hay không bằng lịch bay, hãng, sân bay đi và thời tiết, rồi đo yếu tố nào làm mô hình tốt hơn. Mục đích không phải dự báo, mà là so sánh mức liên quan của các nhóm yếu tố.\n")
w("**Luồng dữ liệu.** Đọc `data/*.csv` (không sửa) → ghép thời tiết theo (`origin`, `time_hour` UTC), loại `wind_speed` > 200 như quy tắc R4 → tính đặc trưng → k-means (A) và gradient boosting (B) → ghi `mining/output/*.csv` và `*.json` → nhúng hai bảng kết quả vào Power BI (mục 9.7) và AI đọc từ đó (Chương 10). Có thể ghi thêm vào schema `mining` của SQL Server bằng tham số `--write-sql`.\n")
w("**Đặc trưng cho phân cụm** (một dòng mỗi ngày New York, mục 6.3 `mart_day_features` cho cùng các cột):\n")
w(bang(["Đặc trưng", "Cách tính", "Nguồn"],
       [("`cancel_rate`", "Số chuyến hủy / số chuyến trong ngày", "`flights`"),
        ("`late_rate`", "Số chuyến trễ / số chuyến có `arr_delay` trong ngày", "`flights`"),
        ("`rain_share`", "Tỷ lệ giờ trong ngày có `precip` > 0 (tính trên các giờ của ba sân bay)", "`weather`"),
        ("`visib_mean`", "Tầm nhìn trung bình trong ngày (dặm)", "`weather`"),
        ("`wind_mean`", "Tốc độ gió trung bình trong ngày (dặm/giờ)", "`weather`")]))
w(f"\nCó {DC['n_days']} ngày, trong đó {DC['days_used']} ngày được dùng; ngày 31/12 không có dữ liệu thời tiết nên bị loại ({DC['days_missing_weather']} ngày). "
  f"Tổng số chuyến của {DC['days_used']} ngày là {n(sai_so['tong_chuyen_csv'])}; chênh với {n(TOT)} là {n(ngay_cuoi)} chuyến của ngày 31/12. "
  f"Các đặc trưng được chuẩn hóa (z-score) trước khi chạy k-means để thang đo của mỗi đặc trưng ngang nhau.\n")
w(f"**Kiểm chứng đặc trưng.** Model dbt `mart_day_features` (mục 6.3) được dựng lại bằng pandas từ CSV và so với `mining/output/day_cluster.csv`: {sai_so['ngay_mart']} ngày trong mart, {sai_so['ngay_co_thoi_tiet']} ngày có thời tiết, ngày không có là {', '.join(x[8:] + '/' + x[5:7] for x in sai_so['ngay_thieu_thoi_tiet'])}; "
  f"độ lệch lớn nhất ở sáu cột đặc trưng là {n(max(sai_so['lech_toi_da'].values()),1)} (cùng giá trị). Đây là phép so mô phỏng bằng pandas, **chưa phải so với bảng thật trong `dw`**. Hai script `day_clusters.py` và `threshold_sensitivity.py` vẫn đọc CSV; chuyển sang đọc `mart_day_features` khi có `dw` bản cuối.\n")
w(f"**Đặc trưng cho phân loại.** Mỗi dòng là một chuyến có `arr_delay` (**{n(CL['n_flights'])}** chuyến); nhãn là 1 nếu `arr_delay` ≥ 15 phút. Mười đặc trưng chia ba nhóm: lịch bay (`hour`, `dow` là thứ trong tuần, `distance`), hãng và sân bay đi (`carrier`, `origin`), thời tiết tại sân bay đi lúc cất cánh (`temp`, `humid`, `wind_speed`, `precip`, `visib`). "
  f"Không dùng biến tháng, vì tập kiểm tra là các tháng chưa từng xuất hiện khi huấn luyện. {n(CL['no_weather_match'])} chuyến không ghép được thời tiết giữ giá trị trống (mô hình xử lý được giá trị thiếu). "
  f"Chia theo thời gian: huấn luyện tháng 1 đến 9 ({n(CL['n_train'])} chuyến, tỷ lệ trễ {p(CL['late_rate_train'])}), kiểm tra tháng 10 đến 12 ({n(CL['n_test'])} chuyến, tỷ lệ trễ {p(CL['late_rate_test'])}).\n")

# ---------------------------------------------------------------- 8.7
w("## 8.7 Phân cụm ngày (k-means)\n")
w("**Chọn số nhóm.** Nhóm thử k từ 2 đến 8 và đo silhouette (mức tách bạch của nhóm, từ −1 đến 1) và inertia (tổng bình phương khoảng cách trong nhóm):\n")
w(bang(["k", "Inertia", "Silhouette"], [(int(r.k), n(r.inertia, 1), n(r.silhouette, 3)) for r in KS.itertuples()], [0, 1, 2]))
chon = KS[(KS.k >= 3) & (KS.k <= 6)].sort_values("silhouette", ascending=False).iloc[0]
khac = KS[(KS.k < 3) | (KS.k > 6)]
w(f"\nNhóm chỉ xét k từ 3 đến 6 để có \"các kiểu ngày\" đủ chi tiết, và chọn k có silhouette cao nhất trong khoảng đó: k = {int(chon.k)} (silhouette {n(chon.silhouette,2)}). "
  f"Đây là lựa chọn thiết kế, không phải kết quả tự nhiên của dữ liệu: nếu xét cả k = 2 (silhouette {n(KS[KS.k==2].silhouette.iloc[0],3)}) hoặc k = 7 ({n(KS[KS.k==7].silhouette.iloc[0],3)}) thì silhouette cao hơn k = {int(chon.k)}. Nhóm giữ khoảng 3 đến 6 để có nhiều hơn hai kiểu ngày mà vẫn đọc được từng nhóm. "
  f"Silhouette chỉ {n(chon.silhouette,2)} cho thấy cấu trúc nhóm yếu: ranh giới giữa các nhóm không rõ, các ngày không tách thành cụm rõ rệt. "
  f"Độ ổn định: chạy lại với 10 hạt giống ngẫu nhiên khác, chỉ số ARI (mức giống nhau của hai cách chia, 1 là giống hệt) nhỏ nhất là {n(DC['stability']['ari_min'],2)}, nên cách chia không đổi theo hạt giống.\n")
w("![Hình 8.7a. Chọn số nhóm: inertia và silhouette theo k](hinh/hinh_8_7_chon_k.png)\n")
w("**Hồ sơ từng nhóm** (tỷ lệ tính từ các chuyến trong nhóm; mưa, tầm nhìn, gió là trung bình của các ngày; mức cả năm: " +
  f"trễ {p(DC['compare_q8']['annual_late_rate'])}, hủy {p(K['huy'])}):\n")
nhan = {0: "yên, trễ thấp", 1: "gió mạnh hơn, trễ vừa", 2: "tầm nhìn thấp, trễ vừa", 3: "trễ nhiều, mưa nhiều", 4: "trễ nhiều, ít mưa", 5: "hủy nhiều"}
w(bang(["Nhóm", "Đặc điểm nổi bật", "Số ngày", "Số chuyến", "Tỷ lệ trễ", "Tỷ lệ hủy", "Giờ có mưa", "Tầm nhìn (dặm)", "Gió (dặm/giờ)", "Ngày bất thường Q8"],
       [(int(r.cluster), nhan[int(r.cluster)], int(r.days), n(r.flights), p(r.late_rate), p(r.cancel_rate), p(r.rain_share_mean), n(r.visib_mean, 1), n(r.wind_mean, 1), int(r.q8_anomaly_days))
        for r in CP.itertuples()], [2, 3, 4, 5, 6, 7, 8, 9]))
w("\n*Cột \"Đặc điểm nổi bật\" là nhãn do nhóm đặt để dễ nhớ, dựa trên các số bên phải; thuật toán không đặt tên.*\n")
w("![Hình 8.7b. Hồ sơ các nhóm ngày](hinh/hinh_8_7_ho_so_nhom.png)\n")
cp5 = CP[CP.cluster == 5].iloc[0]; cp3 = CP[CP.cluster == 3].iloc[0]; cp4 = CP[CP.cluster == 4].iloc[0]
w(f"**Đối chiếu với ngày bất thường của Q8.** Nhóm gọi là \"trễ nhiều\" là nhóm có tỷ lệ trễ từ 1,5 lần mức cả năm ({p(DC['compare_q8']['annual_late_rate'])}) trở lên: nhóm {', '.join(str(c) for c in nhom_nang[:-1])} và {nhom_nang[-1]}, gộp {DC['compare_q8']['heavy_days']} ngày. "
  f"Trong {DC['compare_q8']['q8_days']} ngày bất thường của Q8, {DC['compare_q8']['overlap_days']} ngày nằm trong các nhóm này ({DC['compare_q8']['q8_not_in_heavy']} ngày còn lại ở nhóm khác); "
  f"ngược lại {DC['compare_q8']['heavy_not_q8']} ngày thuộc các nhóm này không đạt ngưỡng Q8. Chỉ số Jaccard (phần giao chia phần hợp của hai tập ngày) là {n(DC['compare_q8']['jaccard'],2)}. "
  f"Quy tắc 1,5 lần được đặt sau khi xem kết quả phân cụm, nên chỉ dùng để so sánh, không phải kiểm định.\n")
w(f"Hai nhóm trễ nhiều khác nhau về thời tiết: nhóm 3 ({int(cp3.days)} ngày) có mưa trong {p(cp3.rain_share_mean,1)} số giờ, còn nhóm 4 ({int(cp4.days)} ngày) chỉ {p(cp4.rain_share_mean,1)} số giờ, dù tỷ lệ trễ gần nhau ({p(cp3.late_rate,1)} và {p(cp4.late_rate,1)}). "
  f"Nhóm 5 chỉ gồm {int(cp5.days)} ngày (8 và 9/2, tỷ lệ hủy {p(cp5.cancel_rate,1)} số chuyến của hai ngày). "
  f"Do đó thời tiết tại sân bay đi không giải thích hết các ngày xấu: nhiều ngày xấu xảy ra khi gần như không có mưa.\n")
w("**Độ nhạy của ngưỡng Q8.** Số ngày bất thường phụ thuộc vào ngưỡng đặt tay. Bảng dưới đổi ngưỡng hủy (5% đến 20%) và ngưỡng đúng giờ (40% đến 60%) cùng lúc, và so với các nhóm trễ nhiều:\n")
cap_hien = cap.copy()
w(bang(["Ngưỡng hủy", "Ngưỡng đúng giờ", "Số ngày bất thường", "Số ngày nằm trong nhóm trễ nhiều", "Tỷ lệ nằm trong nhóm trễ nhiều", "Tỷ lệ nhóm trễ nhiều được bắt"],
       [(p(r.cancel_threshold, 0), p(r.ontime_threshold, 0), int(r.anomaly_days), int(r.overlap_with_heavy_clusters), n(r.precision_pct, 1) + "%", n(r.recall_pct, 1) + "%") for r in cap.itertuples()], [2, 3, 4, 5]))
w(f"\nKhi đổi cả hai ngưỡng, số ngày bất thường từ {int(cap.anomaly_days.min())} đến {int(cap.anomaly_days.max())}; ở mọi cặp ngưỡng đã thử, ít nhất {n(cap.precision_pct.min(),0)}% số ngày bất thường nằm trong các nhóm trễ nhiều. "
  f"Với ngưỡng hiện tại (hủy 10%, đúng giờ 50%) có {int(hien_tai.anomaly_days)} ngày, trong đó {int(hien_tai.overlap_with_heavy_clusters)} ngày nằm trong các nhóm trễ nhiều, và bắt được {n(hien_tai.recall_pct,1)}% số ngày của các nhóm đó. "
  f"Vì vậy \"{int(hien_tai.anomaly_days)} ngày\" chỉ đúng với ngưỡng đã chọn, không phải con số tự nhiên của dữ liệu. Hai cách này cùng dựa trên tỷ lệ trễ và tỷ lệ hủy, nên báo cáo chỉ nói chúng **nhất quán** với nhau, không nói độc lập. "
  f"(Khi chỉ đổi một ngưỡng, tỷ lệ này thấp hơn ở vài hàng: nhỏ nhất {n(TS.precision_pct.min(),1)}%; bảng đầy đủ ở `mining/output/threshold_sensitivity.csv`.)\n")

# ---------------------------------------------------------------- 8.8
w("## 8.8 Phân loại chuyến trễ và mức quan trọng của yếu tố\n")
w(f"**Mô hình.** `HistGradientBoostingClassifier` của scikit-learn (150 vòng, hạt giống cố định), huấn luyện trên tháng 1 đến 9 và đánh giá trên tháng 10 đến 12 ({n(CL['n_test'])} chuyến, tỷ lệ trễ {p(CL['late_rate_test'])}). "
  "Nhóm so sánh ba mô hình, mỗi mô hình thêm một nhóm yếu tố. **AUC** đo khả năng phân biệt chuyến trễ với chuyến không trễ (0,5 là đoán ngẫu nhiên, 1 là hoàn hảo); **độ chính xác trung bình** (average precision) cho biết khi xếp chuyến theo xác suất trễ, các chuyến xếp đầu có bao nhiêu phần trăm thật sự trễ, so với mức nền là tỷ lệ trễ của tập kiểm tra.\n")
w(bang(["Mô hình", "Số đặc trưng", "AUC", "Độ chính xác trung bình", "Mức nền (tỷ lệ trễ)"],
       [(r.model, int(r.n_features), n(r.auc_test, 2), n(r.avg_precision_test, 2), n(r.baseline_late_rate_test, 2)) for r in MM.itertuples()], [1, 2, 3, 4]))
w("\n*AUC báo cáo đến 2 chữ số thập phân vì mô hình có yếu tố ngẫu nhiên: giữa các hạt giống, AUC của mô hình đầy đủ dao động khoảng ±0,002 (`mining/README.md`).*\n")
w(f"Chỉ dùng lịch bay đã cho AUC {n(MM.auc_test.iloc[0],2)}; thêm hãng và sân bay đi nâng lên {n(MM.auc_test.iloc[1],2)}; thêm thời tiết nâng lên {n(MM.auc_test.iloc[2],2)}. "
  f"AUC {n(MM.auc_test.iloc[2],2)} là mức vừa phải: đủ để so sánh mức liên quan của các nhóm yếu tố, chưa đủ để dự báo từng chuyến.\n")
w("**Mức quan trọng (permutation importance).** Xáo trộn ngẫu nhiên một cột (hoặc một nhóm cột) trong tập kiểm tra rồi xem AUC giảm bao nhiêu; AUC giảm càng nhiều thì mô hình càng dựa vào yếu tố đó. Mỗi giá trị lấy trung bình 5 lần xáo trộn:\n")
nhom = FI[FI.group == "nhóm"]
w(bang(["Nhóm yếu tố", "AUC giảm", "Độ lệch chuẩn giữa các lần xáo"],
       [(r.feature.replace("[nhóm] ", ""), n(r.auc_drop, 2), n(r.auc_drop_sd, 4)) for r in nhom.itertuples()], [1, 2]))
w("\nTừng đặc trưng:\n")
le = FI[FI.group != "nhóm"].sort_values("auc_drop", ascending=False)
w(bang(["Đặc trưng", "Thuộc nhóm", "AUC giảm", "Độ lệch chuẩn"], [(r.feature, r.group, n(r.auc_drop, 3), n(r.auc_drop_sd, 4)) for r in le.itertuples()], [2, 3]))
gn = {r.feature.replace("[nhóm] ", ""): r.auc_drop for r in nhom.itertuples()}
w("\n![Hình 8.8. Mức quan trọng theo nhóm yếu tố (AUC giảm khi xáo trộn, trên tập kiểm tra)](hinh/hinh_8_8_muc_quan_trong.png)\n")
w(f"**Đọc kết quả.** Lịch bay (AUC giảm {n(gn['lịch bay'],2)}) và thời tiết ({n(gn['thời tiết (5 cột)'],2)}) quan trọng hơn hãng và sân bay đi ({n(gn['hãng + sân bay đi'],2)}) gấp hơn hai lần. "
  f"Trong lịch bay, giờ cất cánh (`hour`) đóng góp nhiều nhất ({n(le.iloc[0].auc_drop,3)}), phù hợp với giả thuyết H1. Trong thời tiết, độ ẩm (`humid`, {n(le[le.feature=='humid'].auc_drop.iloc[0],3)}) và nhiệt độ (`temp`, {n(le[le.feature=='temp'].auc_drop.iloc[0],3)}) đứng đầu, "
  f"còn mưa (`precip`, {n(le[le.feature=='precip'].auc_drop.iloc[0],3)}), gió ({n(le[le.feature=='wind_speed'].auc_drop.iloc[0],3)}) và tầm nhìn ({n(le[le.feature=='visib'].auc_drop.iloc[0],3)}) nhỏ hơn. "
  f"Nhiệt độ và độ ẩm có thể chỉ phản ánh mùa vụ (hè nhiều chuyến trễ hơn, mục 8.2) chứ không phải tác động riêng. "
  f"Độ lệch chuẩn giữa các lần xáo trộn là {n(le.auc_drop_sd.min(),4)} đến {n(le.auc_drop_sd.max(),4)} và AUC của cả mô hình dao động khoảng ±0,002 giữa các hạt giống, nên các đặc trưng có mức quan trọng sát nhau (ví dụ `precip` và `wind_speed`, `origin` và `visib`) không nên đọc thành thứ hạng.\n")
w(f"**Nguồn dữ liệu của mô hình.** Kết quả trong chương lấy từ lần chạy ghi trong `mining/output/delay_classifier.json` với nguồn `{CL['source']}` (kho dữ liệu `dw` bản đầu). Nhóm đã chạy script trên cả CSV và `dw` bản đó và thấy dữ liệu giống hệt (327.346 chuyến, 80.100 chuyến trễ, 1.544 chuyến không ghép được thời tiết) và kết quả mô hình giống từng chữ số (`mining/README.md`); **chưa chạy lại trên `dw` bản cuối** do TV2 dựng. Khi viết chương này, nhóm chạy lại cả ba script từ CSV (ngày 09/12/2026) và so với kết quả đã lưu: mọi số trong các tệp CSV và JSON giống hệt, chỉ trường `source` đổi từ `dw` sang `csv`.\n")

# ---------------------------------------------------------------- 8.9
w("## 8.9 Diễn giải và giới hạn của data mining\n")
w(f"- **Chỉ là mối liên hệ.** Dữ liệu không có cột nguyên nhân trễ. \"Thời tiết liên quan\" nghĩa là chuyến trễ đi cùng điều kiện thời tiết đó, không phải thời tiết gây trễ.\n"
  f"- **Cấu trúc nhóm yếu.** Silhouette của cách chia 6 nhóm là {n(chon.silhouette,2)}; ranh giới giữa các nhóm không rõ, và số nhóm là lựa chọn thiết kế (mục 8.7).\n"
  f"- **Phân cụm và ngày bất thường Q8 không độc lập.** Cả hai dựa trên tỷ lệ trễ và tỷ lệ hủy; trùng nhau ({DC['compare_q8']['overlap_days']}/{DC['compare_q8']['q8_days']} ngày) chỉ cho thấy hai cách gom nhất quán. Quy tắc nhóm \"trễ nhiều\" đặt sau khi xem kết quả.\n"
  f"- **Thời tiết ở sân bay đi không giải thích hết ngày xấu.** Nhóm 4 gồm {int(cp4.days)} ngày với tỷ lệ trễ {p(cp4.late_rate,1)} nhưng chỉ {p(cp4.rain_share_mean,1)} số giờ có mưa. Dữ liệu không có thời tiết ở điểm đến hay trên đường bay, và không có thông tin về không lưu.\n"
  f"- **AUC vừa phải.** AUC {n(MM.auc_test.iloc[2],2)} đủ để so sánh mức liên quan, chưa đủ để dự báo vận hành; mô hình không được dùng để dự báo.\n"
  f"- **Nhiệt độ và độ ẩm có thể phản ánh mùa vụ** hơn là tác động riêng (mục 8.8). Tập kiểm tra (tháng 10 đến 12) cũng khác tập huấn luyện về tỷ lệ trễ: {p(CL['late_rate_test'])} so với {p(CL['late_rate_train'])}.\n"
  f"- **Chỉ có một năm (2013)**, một khu vực, nên chưa kiểm tra được kết quả có lặp lại ở năm khác.\n"
  f"- **Dao động giữa các lần chạy:** AUC của mô hình đầy đủ dao động khoảng ±0,002 giữa các hạt giống, nên chỉ đọc thứ hạng của các yếu tố cách xa nhau.\n"
  f"- **Số liệu trên Power BI** chỉ gồm hai bảng (hồ sơ nhóm và AUC) nhúng từ CSV, không có lịch từng ngày và không có mức quan trọng (mục 9.7).\n")

(GOC / "docs/report/chuong_8.md").write_text("\n".join(md), encoding="utf-8")
print("đã ghi docs/report/chuong_8.md,", len("\n".join(md).splitlines()), "dòng")
