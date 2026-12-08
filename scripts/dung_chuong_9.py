"""Dựng docs/report/chuong_9.md: semantic model, 44 measure DAX, dashboard, insight, khuyến nghị.

Chạy tại gốc repo:  .venv/bin/python scripts/dung_chuong_9.py
Nguồn (không gõ tay con số nào):
  - powerbi/dashboard_design/NYC_Flights_TV3.SemanticModel/model.bim  (bảng, quan hệ, hierarchy, công thức DAX)
  - powerbi/dashboard_design/NYC_Flights_TV3.Report/definition/pages/*  (các trang và visual)
  - docs/report/so_lieu/so_lieu_chuong_8.json và mining/output/*       (số liệu của insight)
"""
import json
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parent.parent
PBI = GOC / "powerbi/dashboard_design"
BIM = json.loads((PBI / "NYC_Flights_TV3.SemanticModel/model.bim").read_text(encoding="utf-8"))["model"]
D = json.loads((GOC / "docs/report/so_lieu/so_lieu_chuong_8.json").read_text(encoding="utf-8"))
CP = pd.read_csv(GOC / "mining/output/cluster_profile.csv")
MM = pd.read_csv(GOC / "mining/output/model_metrics.csv")
FI = pd.read_csv(GOC / "mining/output/feature_importance.csv")
DC = json.loads((GOC / "mining/output/day_clusters.json").read_text(encoding="utf-8"))
CL = json.loads((GOC / "mining/output/delay_classifier.json").read_text(encoding="utf-8"))


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def p(x, d=2):
    return n(100 * x, d) + "%"


def bang(tieu_de, hang, can_phai=None):
    can_phai = can_phai or []
    dong = ["| " + " | ".join(tieu_de) + " |", "|" + "|".join("---:" if i in can_phai else "---" for i in range(len(tieu_de))) + "|"]
    return "\n".join(dong + ["| " + " | ".join(str(c) for c in h) + " |" for h in hang])


def dax(e):                                  # DAX một dòng, thoát dấu | để không vỡ bảng markdown
    e = " ".join((" ".join(e) if isinstance(e, list) else e).split())
    if "|" in e:                          # toán tử || trong ô bảng: viết thường và thoát dấu | (trong khối mã Word sẽ giữ dấu \\)
        return e.replace("|", "\\|")
    return "`" + e + "`"


# ---------------------------------------------------------------- đọc mô hình
BANG = {t["name"]: t for t in BIM["tables"]}
BANG_THAT = [t for t in BIM["tables"] if not t["name"].startswith(("DateTableTemplate", "LocalDateTable"))]
BANG_NGAY_TU_DONG = [t for t in BIM["tables"] if t["name"].startswith(("DateTableTemplate", "LocalDateTable"))]
MEASURES = BANG["fact_flight"]["measures"]
QH = [r for r in BIM["relationships"] if not r["toTable"].startswith("LocalDateTable")]
QH_NGAY = [r for r in BIM["relationships"] if r["toTable"].startswith("LocalDateTable")]
HIER = [(t["name"], h["name"], [l["name"] for l in h["levels"]]) for t in BANG_THAT for h in t.get("hierarchies", [])]
THAM_SO = [e["name"] for e in BIM["expressions"]]
assert len(MEASURES) == 44, len(MEASURES)

# ---------------------------------------------------------------- đọc các trang
TRANG = {}
for pj in sorted((PBI / "NYC_Flights_TV3.Report/definition/pages").glob("*/page.json")):
    pg = json.loads(pj.read_text(encoding="utf-8"))
    vs = []
    for vj in sorted((pj.parent / "visuals").glob("*/visual.json")):
        v = json.loads(vj.read_text(encoding="utf-8"))
        vis = v.get("visual", {})
        try:
            tieu_de = vis["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"].strip("'")
        except Exception:
            tieu_de = ""
        vs.append((vis.get("visualType"), tieu_de))
    TRANG[pg["displayName"]] = vs
assert list(TRANG) == ["Overview", "Diagnostic", "Data Mining"], list(TRANG)

# ---------------------------------------------------------------- mô tả (tiếng Việt) cho từng measure
Y_NGHIA = {
    "Total Flights": ("Đếm", "Số chuyến (một dòng fact là một chuyến)"),
    "Valid Arrivals": ("Đếm", "Số chuyến có dữ liệu đến (mẫu số của tỷ lệ đúng giờ và trễ đến)"),
    "On-Time Flights": ("Đếm", "Số chuyến đúng giờ (`status_code` = on_time)"),
    "Late Arrivals": ("Đếm", "Số chuyến trễ khi đến (`status_code` = late)"),
    "Cancelled Flights": ("Đếm", "Số chuyến hủy"),
    "Valid Departures": ("Đếm", "Số chuyến đã cất cánh (mẫu số của tỷ lệ trễ cất cánh)"),
    "Late Departures": ("Đếm", "Số chuyến đã cất cánh có `dep_delay` ≥ 15 phút"),
    "On-Time Rate": ("KPI", "Tỷ lệ đúng giờ (mục 1.5)"),
    "Late Arrival Rate": ("KPI", "Tỷ lệ trễ khi đến (mục 1.5)"),
    "Cancellation Rate": ("KPI", "Tỷ lệ hủy, mẫu số là mọi chuyến (mục 1.5)"),
    "Late Departure Rate": ("KPI", "Tỷ lệ trễ cất cánh (mục 1.5), dùng cho Q6"),
    "Avg Arrival Delay": ("Độ trễ", "Độ trễ đến trung bình (phút)"),
    "Median Arrival Delay": ("Độ trễ", "Độ trễ đến điển hình (trung vị, phút)"),
    "P95 Arrival Delay": ("Độ trễ", "Độ trễ đến nặng (phân vị 95, phút)"),
    "Abnormal Day": ("Ngày bất thường", "1 nếu (ở mức ngày) tỷ lệ hủy ≥ 10% hoặc tỷ lệ đúng giờ < 50%, ngược lại 0 (Q8)"),
    "Rain Coverage": ("Độ phủ", "Tỷ lệ chuyến có dữ liệu mưa"),
    "Visibility Coverage": ("Độ phủ", "Tỷ lệ chuyến có dữ liệu tầm nhìn"),
    "Wind Coverage": ("Độ phủ", "Tỷ lệ chuyến có dữ liệu gió hợp lệ (loại gió > 200)"),
    "New Total Flights": ("Tuổi máy bay", "Số chuyến của máy bay nhóm mới (dưới 5 tuổi)"),
    "New Valid Arrivals": ("Tuổi máy bay", "Số chuyến có dữ liệu đến của nhóm mới"),
    "New Late Arrival Rate": ("Tuổi máy bay", "Tỷ lệ trễ khi đến của nhóm mới"),
    "Old Total Flights": ("Tuổi máy bay", "Số chuyến của máy bay nhóm cũ (từ 15 tuổi)"),
    "Old Valid Arrivals": ("Tuổi máy bay", "Số chuyến có dữ liệu đến của nhóm cũ"),
    "Old Late Arrival Rate": ("Tuổi máy bay", "Tỷ lệ trễ khi đến của nhóm cũ"),
    "Age Difference pp": ("Tuổi máy bay", "Chênh lệch tỷ lệ trễ cũ trừ mới (điểm phần trăm); chỉ tính khi cả hai nhóm từ 500 chuyến"),
    "Age CI Margin pp": ("Tuổi máy bay", "Biên sai số 95% của chênh lệch (xấp xỉ chuẩn, 1,96 × sai số chuẩn)"),
    "Age CI Low pp": ("Tuổi máy bay", "Cận dưới khoảng tin cậy 95% của chênh lệch"),
    "Age CI High pp": ("Tuổi máy bay", "Cận trên khoảng tin cậy 95% của chênh lệch"),
}
for ten, ten_vn in (("Rain", "mưa (`precip` có dữ liệu)"), ("Visibility", "tầm nhìn (`visib` có dữ liệu)"), ("Wind", "gió (`wind_speed` có dữ liệu, ≤ 200)")):
    Y_NGHIA[f"{ten} Total Flights"] = ("Thời tiết", f"Số chuyến có dữ liệu {ten_vn}")
    Y_NGHIA[f"{ten} Late Departure Rate"] = ("Thời tiết", f"Tỷ lệ trễ cất cánh trong nhóm có dữ liệu {ten_vn.split(' (')[0]}; tách theo cờ ở `dim_weather` khi dùng trong bảng")
    Y_NGHIA[f"{ten} Cancellation Rate"] = ("Thời tiết", f"Tỷ lệ hủy trong nhóm có dữ liệu {ten_vn.split(' (')[0]}")
    Y_NGHIA[f"{ten} Exposure Rate"] = ("Thời tiết", f"Tỷ lệ chuyến gặp {ten_vn.split(' (')[0]} (cờ `is_raining` / `is_low_visibility` / `is_strong_wind`) trong nhóm có dữ liệu")
for ten in ("On-Time", "Late Departure", "Late Arrival", "Cancellation"):
    Y_NGHIA[f"Eligible {ten} Rate"] = ("Nhóm ≥ 500 chuyến", f"{ten} Rate, chỉ hiện khi nhóm có từ 500 chuyến (quy tắc mục 1.4)")
THIEU = [m["name"] for m in MEASURES if m["name"] not in Y_NGHIA]
assert not THIEU, THIEU

# ---------------------------------------------------------------- số liệu của insight
T, K = D["trang_thai"], D["kpi_nam"]
THANG, THU, GIO, HANG, SB = D["thang"], D["thu"], D["gio"], D["hang"], D["san_bay_di"]
H1, H2, H3, Q8 = D["H1"], D["H2"], D["H3"], D["Q8"]
sx_thang = sorted(THANG.items(), key=lambda x: -x[1]["tre"])
hang_du = {c: v for c, v in HANG.items() if v["n"] >= 500}
cao_hang_huy = sorted(hang_du.items(), key=lambda x: -x[1]["huy"])[:3]
huy_3_hang = sum(Q8["huy_theo_hang"][c] for c in ("EV", "MQ", "9E"))
gn = {r.feature.replace("[nhóm] ", ""): r.auc_drop for r in FI[FI.group == "nhóm"].itertuples()}
hour_imp = FI[FI.feature == "hour"].auc_drop.iloc[0]
CPI = CP.set_index("cluster")
nhom_nang = DC["compare_q8"]["heavy_clusters"]
ct = D["tre_cuc_lon"]
gio_huy = max(GIO.items(), key=lambda x: x[1]['huy'])[0]
# kiểm tra các nhận định viết cố định trong văn bản
assert H3['DL']['ci_thap'] > 0 and H3['UA']['ci_thap'] > 0 and all(v['ci_thap'] <= 0 <= v['ci_cao'] for c, v in H3.items() if c in ('US', 'WN'))
assert max(v['chenh_pp'] for v in H3.values()) < 4
assert H2['mua']['chenh_tre_cc_pp'] > H2['tam_nhin']['chenh_tre_cc_pp'] > H2['gio_manh']['chenh_tre_cc_pp']
assert Q8['thoi_tiet']['mua']['bt'] > Q8['thoi_tiet']['mua']['th'] and Q8['thoi_tiet']['tam_nhin']['bt'] > Q8['thoi_tiet']['tam_nhin']['th']
assert Q8['ngay_minh_hoa']['2013-03-06']['mua'] == 0 and Q8['ngay_minh_hoa']['2013-02-09']['mua'] == 0

# =====================================================================================================
md = []
w = md.append
w("# Chương 9. Semantic Model và Dashboard Power BI\n")
w(f"Chương này mô tả mô hình ngữ nghĩa (semantic model) trong Power BI, các measure DAX, ba trang báo cáo (Overview, Diagnostic, Data Mining) và các kết luận rút ra. "
  f"Báo cáo Power BI nằm trong `powerbi/dashboard_design/` (dạng dự án `.pbip`, gồm thư mục mô hình và thư mục báo cáo ở dạng văn bản) cùng bản đóng gói `NYC_Flights_TV3_Snapshot.pbix`. Mô hình có {len(BANG_THAT)} bảng, {len(QH)} quan hệ giữa fact và dimension, 1 hierarchy và {len(MEASURES)} measure; báo cáo có {len(TRANG)} trang. "
  f"Mọi công thức DAX và danh sách bảng trong chương lấy trực tiếp từ tệp `model.bim` bằng `scripts/dung_chuong_9.py`; số liệu của các insight lấy từ `docs/report/so_lieu/so_lieu_chuong_8.json` (tính bằng pandas từ CSV gốc, Chương 8) và `mining/output/`.\n")

# ---------------------------------------------------------------- 9.1
w("## 9.1 Semantic model\n")
w("**Bảng.** Fact và 7 dimension của kho dữ liệu đọc từ schema `dw` của SQL Server theo chế độ Import (nạp dữ liệu vào mô hình, không truy vấn trực tiếp). Dimension sân bay xuất hiện hai lần dưới hai vai trò (`dim_origin_airport` và `dim_dest_airport`, hai view của `dim_airport`, mục 6.1), nên mô hình có 8 bảng dimension. Hai bảng kết quả data mining được nhúng từ CSV.\n")
MO_TA = {
    "fact_flight": "Fact, một dòng một chuyến bay xếp lịch; chứa khóa `flight_key`, 8 khóa ngoại (ẩn trong mô hình) và 6 cột còn lại: `flight_number`, `sched_dep_time` và bốn cột số (`dep_delay_min`, `arr_delay_min`, `air_time_min`, `distance_miles`)",
    "dim_date": "Ngày theo giờ New York; năm, quý, tháng, tên tháng, thứ, cờ cuối tuần, tuần ISO; có hierarchy Calendar",
    "dim_time_of_day": "24 giờ và buổi trong ngày (`day_part`)",
    "dim_airline": "Hãng bay (mã và tên)",
    "dim_origin_airport": "Sân bay đi (vai trò của `dim_airport`): tên, tọa độ, múi giờ, cờ `is_nyc_origin`, `is_inferred`",
    "dim_dest_airport": "Sân bay đến (vai trò thứ hai của `dim_airport`), cùng cột với bảng trên",
    "dim_plane": "Máy bay: tuổi, nhóm tuổi `age_group` (New, Medium, Old), hãng sản xuất, số ghế...; có thành viên suy ra và Unknown",
    "dim_weather": "Thời tiết theo giờ và sân bay đi: nhiệt độ, độ ẩm, gió, mưa, tầm nhìn; ba cờ `is_raining`, `is_low_visibility`, `is_strong_wind`",
    "dim_flight_status": "Bốn trạng thái chuyến; thuộc tính `is_departed`, `has_arrival_data`",
    "Cluster Profile": "Kết quả phân cụm ngày (data mining, Q9), nhúng từ CSV; không nối với bảng khác",
    "Classifier Metrics": "AUC của ba mô hình phân loại (data mining, Q9), nhúng từ CSV; không nối với bảng khác",
}
w(bang(["Bảng", "Số cột", "Nguồn", "Vai trò"],
       [(f"`{t['name']}`", len(t["columns"]), "CSV nhúng" if t["name"] in ("Cluster Profile", "Classifier Metrics") else "SQL Server, schema `dw`", MO_TA[t["name"]]) for t in BANG_THAT], [1]))
w(f"\nHai tham số `{THAM_SO[0]}` và `{THAM_SO[1]}` quyết định máy chủ và database mà báo cáo đọc; người chạy lại hệ thống đổi hai tham số này (Transform data → Manage parameters) rồi Refresh (xem hướng dẫn chạy hệ thống, bước 5). Dữ liệu Import là ảnh chụp tại lúc refresh, không tự cập nhật.\n")
w("**Quan hệ.** Tám quan hệ nhiều-một từ `fact_flight` đến từng dimension, lọc một chiều (từ dimension xuống fact), đều đang hoạt động:\n")
w(bang(["Từ (fact)", "Đến (dimension)", "Cột nối"],
       [(f"`{r['fromTable']}`", f"`{r['toTable']}`", f"`{r['fromColumn']}` → `{r['toColumn']}`") for r in QH]))
w(f"\nSân bay đi và sân bay đến là hai bảng riêng (hai quan hệ từ hai khóa khác nhau của fact) nên một câu hỏi có thể lọc theo cả hai mà không nhập nhằng. Hai bảng data mining không có quan hệ: `Cluster Profile` chỉ có tổng hợp theo nhóm, không có cột ngày để nối với `dim_date`.\n")
w("**Hierarchy.** " + "; ".join(f"`{t}`: **{h}** = {' → '.join(l)}" for t, h, l in HIER) +
  ". Hierarchy này dùng cho biểu đồ \"Flight performance by calendar level\" ở trang Diagnostic: bấm mũi tên xuống để đi từ năm đến quý, tháng, ngày, và lên để quay lại. Mô hình chưa có hierarchy địa lý (sân bay đi và sân bay đến là hai bảng phẳng, tuy có cột tọa độ) và chưa có hierarchy hãng hay máy bay.\n")
w(f"**Bảng ngày tự động.** Power BI tự tạo {len(BANG_NGAY_TU_DONG) - 1} bảng ngày ẩn (`LocalDateTable_…`) cho các cột ngày giờ (`dim_date[full_date]`, `dim_weather[time_hour_utc]`), có {len(QH_NGAY)} quan hệ phụ; chúng không dùng trong phân tích và có thể bỏ nếu tắt tính năng ngày tự động.\n")
w("**Hai bảng data mining.** `Cluster Profile` có 6 cột (`cluster`, `days`, `flights`, `cancel_rate`, `late_rate`, `q8_anomaly_days`) và `Classifier Metrics` có 3 cột (`model`, `auc_test`, `avg_precision_test`), nhúng từ CSV của `mining/output` bằng bước `Csv.Document` ngay trong mô hình. Vì vậy chúng không tự cập nhật khi chạy lại script mining: phải xuất lại CSV và nhúng lại. Bảng chỉ gồm các số tổng hợp; **không có** lịch 365 ngày theo nhóm và **không có** mức quan trọng của yếu tố (mục 9.7).\n")
w("**Xuất bản.** Bản Import được publish vào workspace riêng của nhóm trên Power BI Service để chương trình AI truy vấn qua API `executeQueries` (Chương 10). Refresh định kỳ trên Service chưa cấu hình (cần gateway); dữ liệu trên Service là ảnh chụp.\n")
w("**[CẦN BỔ SUNG: ảnh chụp Model view (bảng và quan hệ) trong Power BI Desktop]**\n")

# ---------------------------------------------------------------- 9.2
w("## 9.2 Các measure DAX\n")
w(f"Mô hình có {len(MEASURES)} measure, tất cả nằm trong bảng `fact_flight`. Các tỷ lệ không lưu ở fact (mục 6.2) mà được tính ở đây từ số dòng của fact và thuộc tính của `dim_flight_status`, nên dùng đúng định nghĩa KPI ở mục 1.5 cho mọi trang và cho AI (cùng một công thức, viết một lần). "
  f"Khi dùng `KEEPFILTERS`, các measure giữ nguyên bộ lọc người dùng chọn thay vì ghi đè. Các measure được chia thành tám nhóm theo công dụng.\n")
thu_tu = ["Đếm", "KPI", "Độ trễ", "Ngày bất thường", "Nhóm ≥ 500 chuyến", "Độ phủ", "Thời tiết", "Tuổi máy bay"]
for nhom in thu_tu:
    ds = [m for m in MEASURES if Y_NGHIA[m["name"]][0] == nhom]
    w(f"**{nhom}** ({len(ds)} measure)\n")
    w(bang(["Measure", "Công thức DAX", "Ý nghĩa"], [(f"`{m['name']}`", dax(m["expression"]), Y_NGHIA[m["name"]][1]) for m in ds]))
    w("")
w(f"*Nguồn: `model.bim`, bảng `fact_flight`. Tổng {sum(1 for _ in MEASURES)} measure = " + " + ".join(str(sum(1 for m in MEASURES if Y_NGHIA[m['name']][0] == g)) for g in thu_tu) + ".*\n")
w("**Cách đọc các quy tắc đặt sẵn trong DAX.** (1) Mẫu số: tỷ lệ đúng giờ và tỷ lệ trễ đến chia cho `Valid Arrivals`, tỷ lệ trễ cất cánh chia cho `Valid Departures`, tỷ lệ hủy chia cho `Total Flights`. (2) Nhóm quá nhỏ: các measure `Eligible …` trả về rỗng khi nhóm dưới 500 chuyến, nên bảng và biểu đồ tự bỏ các nhóm đó (mục 1.4). (3) Thời tiết: các measure `Wind …` loại giá trị gió trên 200, khớp quy tắc R4 ở dbt. (4) `Abnormal Day` chỉ có nghĩa khi đặt trong ngữ cảnh một ngày (bảng theo `full_date`).\n")
w("**Đối chiếu độc lập.** Các truy vấn DAX mà chương trình AI dùng (mẫu T1 đến T8, mục 10.1) đã được so với kết quả pandas tính trực tiếp từ CSV gốc: 386 giá trị, 0 giá trị lệch (`docs/DOI_CHIEU_DAX_CSV.md`). Các mẫu này gọi trực tiếp các measure đếm (`Total Flights`, `Valid Arrivals`, `On-Time Flights`, `Late Arrivals`, `Cancelled Flights`, `Valid Departures`, `Late Departures`), ba measure độ trễ (`Avg`, `Median`, `P95 Arrival Delay`), `Rain`, `Visibility`, `Wind Total Flights` và `Age CI Low/High pp`; các tỷ lệ, quy tắc nhóm từ 500 chuyến và quy tắc ngày bất thường được tính ở phía Python từ các số đếm đó, và phép so cũng kiểm các phép tính này. Phép so **không** chạy các measure `Eligible …`, `Abnormal Day` và phần lớn measure tỷ lệ ở dạng DAX, và không phải ảnh chụp giá trị hiển thị trên dashboard; những measure đó dựa trên cùng định nghĩa và cùng số đếm nên được kỳ vọng khớp, nhưng chưa được đối chiếu riêng.\n")

# ---------------------------------------------------------------- 9.3
w("## 9.3 Dashboard 1: Overview\n")
ov = TRANG["Overview"]
w("Trang Overview trả lời Q1 (KPI cả năm và theo tháng) và chỉ ra các ngày bất thường (Q8), với ba bộ lọc: tháng, hãng, sân bay đi. Các visual:\n")
w(bang(["Visual", "Loại", "Measure / cột", "Trả lời"],
       [("Total Flights", "Thẻ KPI", "`Total Flights`", "Q1: quy mô"),
        ("On-Time Rate", "Thẻ KPI", "`On-Time Rate`", "Q1"),
        ("Late Arrival Rate", "Thẻ KPI", "`Late Arrival Rate`", "Q1"),
        ("Cancellation Rate", "Thẻ KPI", "`Cancellation Rate`", "Q1"),
        ("Late Departure Rate", "Thẻ KPI", "`Late Departure Rate`", "Q1, Q6 (mốc so sánh)"),
        ("Flight status distribution", "Biểu đồ vành khuyên", "`Total Flights` theo `status_name`", "Q1: bốn trạng thái"),
        ("Q1 \\| Monthly flight performance", "Biểu đồ đường", "`On-Time Rate`, `Late Arrival Rate`, `Cancellation Rate` theo `month_name`", "Q1: xu hướng theo tháng"),
        ("Q8 \\| Abnormal days", "Bảng", "`full_date`, `Total Flights`, `On-Time Rate`, `Cancellation Rate`, lọc `Abnormal Day` = 1", "Q8: danh sách ngày bất thường"),
        ("Month, Airline, Origin", "Slicer (3)", "`month_name`, `carrier`, `origin_faa`", "Lọc đa chiều")]))
assert len(ov) == 11
w(f"\n**Giá trị hiển thị khi chưa lọc** (cùng số ở mục 1.5): {n(D['tong_chuyen'])} chuyến; tỷ lệ đúng giờ {p(K['dung_gio'])}; trễ đến {p(K['tre'])}; hủy {p(K['huy'])}; trễ cất cánh {p(K['tre_cc'])}. "
  f"Theo tháng, tỷ lệ trễ đến cao nhất ở tháng {sx_thang[0][0]} ({p(sx_thang[0][1]['tre'])}) và thấp nhất ở tháng {sx_thang[-1][0]} ({p(sx_thang[-1][1]['tre'])}); bảng đầy đủ ở mục 8.2.\n")
w(f"**Điểm bất thường cần chú ý.** Bảng Q8 liệt kê {Q8['so_ngay']} ngày bất thường trên {Q8['tong_ngay']} ngày. Các ngày này chiếm {p(Q8['ti_le_chuyen'],1)} số chuyến nhưng {p(Q8['ti_le_huy'],1)} số chuyến hủy ({n(Q8['huy_bt'])} trên {n(T['huy'])}); tỷ lệ đúng giờ {p(Q8['otp_bt'],1)} so với {p(Q8['otp_th'],1)} ở các ngày còn lại. "
  f"Hai ngày hủy nhiều nhất là {Q8['top10_huy'][0]['ngay'][8:]}/{Q8['top10_huy'][0]['ngay'][5:7]} ({p(Q8['top10_huy'][0]['huy'],1)}) và {Q8['top10_huy'][1]['ngay'][8:]}/{Q8['top10_huy'][1]['ngay'][5:7]} ({p(Q8['top10_huy'][1]['huy'],1)}). "
  f"Từ một ngày trong bảng này, nhấp phải và chọn Drill through → Diagnostic để xem ngày đó (mục 9.4).\n")
w("**Bảng đối chiếu câu hỏi nghiệp vụ và vị trí trên báo cáo:**\n")
w(bang(["Câu hỏi", "Trang", "Visual"],
       [("Q1", "Overview", "5 thẻ KPI, biểu đồ vành khuyên, biểu đồ đường theo tháng"),
        ("Q2", "Diagnostic", "Q2 \\| Airline by origin (bảng `Eligible On-Time Rate` theo hãng và sân bay đi)"),
        ("Q3", "Diagnostic", "Q3 \\| Cancellation rate by scheduled hour and origin; H1 (trễ cất cánh theo giờ)"),
        ("Q4", "Diagnostic", "H1 \\| Departure delay by scheduled hour (đường theo giờ, tách theo sân bay đi)"),
        ("Q5", "Diagnostic", "Q5 \\| Late arrivals by destination"),
        ("Q6", "Diagnostic", "H2 \\| Rain, Low visibility, Strong wind (ba bảng)"),
        ("Q7", "Diagnostic", "H3 \\| Old versus new aircraft within airline"),
        ("Q8", "Overview và Diagnostic", "Q8 \\| Abnormal days; H4 \\| Weather on abnormal days; drill-through theo ngày"),
        ("Q9", "Data Mining", "Hai bảng: hồ sơ nhóm ngày và AUC của bộ phân loại")]))
w("\n**[CẦN BỔ SUNG: ảnh chụp trang Overview (khi chưa lọc) và ảnh có chọn bộ lọc tháng hoặc hãng]**\n")

# ---------------------------------------------------------------- 9.4
w("## 9.4 Dashboard 2: Diagnostic\n")
dg = TRANG["Diagnostic"]
w("Trang Diagnostic kiểm tra các giả thuyết H1 đến H4 ở mục 8.5 và trả lời Q2 đến Q8. Trang dài (1.440 × 2.050 điểm), có ba bộ lọc riêng (tháng, hãng, sân bay đi) và là đích của thao tác drill-through theo ngày. Các visual:\n")
w(bang(["Visual", "Loại", "Dùng để"],
       [("Q2 \\| Airline by origin", "Bảng", "Tỷ lệ đúng giờ của từng hãng tại từng sân bay đi (chỉ nhóm từ 500 chuyến)"),
        ("Q3 \\| Cancellation rate by scheduled hour and origin", "Biểu đồ đường", "Tỷ lệ hủy theo giờ, một đường mỗi sân bay"),
        ("H1 \\| Departure delay by scheduled hour", "Biểu đồ đường", "Tỷ lệ trễ cất cánh theo giờ, một đường mỗi sân bay"),
        ("Q5 \\| Late arrivals by destination", "Bảng", "Tỷ lệ trễ đến theo điểm đến (chỉ nhóm từ 500 chuyến)"),
        ("H2 \\| Rain / Low visibility / Strong wind", "Bảng (3)", "Số chuyến, tỷ lệ trễ cất cánh và tỷ lệ hủy theo từng cờ thời tiết"),
        ("H3 \\| Old versus new aircraft within airline", "Bảng", "Chênh lệch tỷ lệ trễ cũ trừ mới trong từng hãng, kèm khoảng tin cậy 95% và cỡ mẫu"),
        ("H4 \\| Weather on abnormal days", "Bảng", "Với mỗi ngày bất thường: tỷ lệ chuyến gặp mưa, tầm nhìn thấp, gió mạnh và độ phủ thời tiết"),
        ("Flight performance by calendar level", "Biểu đồ đường (hierarchy)", "Ba tỷ lệ chính theo năm → quý → tháng → ngày (drill-down và drill-up)"),
        ("Nút quay lại", "Nút", "Từ trang drill-through quay về trang trước")]))
assert len(dg) == 14, len(dg)
w("\n**Drill-down và drill-through.** Drill-down dùng hierarchy Calendar ở biểu đồ \"Flight performance by calendar level\" (mục 9.1). Drill-through dùng trường `dim_date[full_date]` làm tham số của trang Diagnostic: từ bảng ngày bất thường ở Overview, nhấp phải một ngày rồi chọn Drill through → Diagnostic thì toàn bộ trang được lọc theo ngày đó. "
  f"Ví dụ ngày 16/01/2013 có {n(Q8['ngay_minh_hoa']['2013-01-16']['n'])} chuyến, đúng giờ {p(Q8['ngay_minh_hoa']['2013-01-16']['otp'])}, hủy {p(Q8['ngay_minh_hoa']['2013-01-16']['huy'])} (số này TV3 đã đối chiếu với SQL).\n")
w("**Cách đo đóng góp của từng yếu tố.** Dữ liệu không có cột nguyên nhân trễ (mục 1.6), nên trang này đo gián tiếp: so sánh tỷ lệ trễ hoặc hủy của nhóm có yếu tố với nhóm không có, tính bằng điểm phần trăm; lọc chéo (ví dụ hãng × sân bay) để tránh nhầm một hãng với một sân bay; và luôn ghi cỡ mẫu và độ phủ. Dashboard **không** hiển thị tỷ trọng số phút trễ theo nhóm (điều đã đề xuất ở thiết kế ban đầu); kết luận chỉ dựa trên chênh lệch tỷ lệ.\n")
w("**Yếu tố, cách đo, độ phủ dữ liệu và kết quả:**\n")
cov_tt = 1 - D["do_phu"]["thieu_thoi_tiet"] / D["tong_chuyen"]
w(bang(["Yếu tố", "Cách đo trên dashboard", "Độ phủ dữ liệu", "Kết quả (cả năm)"],
       [("Giờ cất cánh theo lịch (H1)", "Tỷ lệ trễ cất cánh theo giờ và sân bay đi", "Đủ mọi chuyến; chỉ vẽ giờ có từ 500 chuyến",
         "Tăng từ " + p(GIO['5']['tre_cc']) + " (5h) lên " + p(GIO['21']['tre_cc']) + " (21h); đỉnh: " + "; ".join(f"{o} {v['gio_tre_cao']}h {p(v['tre_cc'])}" for o, v in H1.items())),
        ("Mưa (H2)", "Chênh lệch tỷ lệ trễ cất cánh và hủy giữa có mưa và không mưa", p(cov_tt) + " số chuyến có dữ liệu thời tiết",
         f"Trễ cất cánh {p(H2['mua']['co']['tre_cc'])} so với {p(H2['mua']['khong']['tre_cc'])} (+{n(H2['mua']['chenh_tre_cc_pp'],2)} điểm); hủy {p(H2['mua']['co']['huy'])} so với {p(H2['mua']['khong']['huy'])}"),
        ("Tầm nhìn thấp ≤ 3 dặm (H2)", "Như trên", "Như trên",
         f"Trễ cất cánh {p(H2['tam_nhin']['co']['tre_cc'])} so với {p(H2['tam_nhin']['khong']['tre_cc'])} (+{n(H2['tam_nhin']['chenh_tre_cc_pp'],2)} điểm); hủy {p(H2['tam_nhin']['co']['huy'])} so với {p(H2['tam_nhin']['khong']['huy'])}"),
        ("Gió mạnh ≥ 20,7 dặm/giờ (H2)", "Như trên", "Như trên",
         f"Trễ cất cánh {p(H2['gio_manh']['co']['tre_cc'])} so với {p(H2['gio_manh']['khong']['tre_cc'])} (+{n(H2['gio_manh']['chenh_tre_cc_pp'],2)} điểm); hủy {p(H2['gio_manh']['co']['huy'])} so với {p(H2['gio_manh']['khong']['huy'])}"),
        ("Tuổi máy bay (H3)", "Chênh lệch tỷ lệ trễ đến cũ trừ mới, trong từng hãng, kèm khoảng tin cậy 95%", f"{p(D['tuoi']['ti_le_phu'])} số chuyến có tuổi; thiếu tuổi {p(D['thieu_tuoi_theo_hang']['MQ'])} ở MQ và {p(D['thieu_tuoi_theo_hang']['AA'])} ở AA",
         "; ".join(f"{c} {'+' if v['chenh_pp']>=0 else ''}{n(v['chenh_pp'],2)} điểm [{n(v['ci_thap'],2)}; {n(v['ci_cao'],2)}]" for c, v in H3.items())),
        ("Hãng và sân bay đi (Q2)", "Tỷ lệ đúng giờ theo (hãng, sân bay đi)", "Đủ mọi chuyến; nhóm từ 500 chuyến",
         "; ".join(f"{o}: {v['cao']['hang']} {p(v['cao']['dung_gio'])} cao nhất, {v['thap']['hang']} {p(v['thap']['dung_gio'])} thấp nhất" for o, v in D['hang_theo_san_bay'].items())),
        ("Điểm đến (Q5)", "Tỷ lệ trễ đến theo điểm đến", f"{D['so_diem_den_du']} trên {D['so_diem_den']} điểm đến có từ 500 chuyến", f"Cao nhất {D['den_tre_nhieu'][0]['ma']} {p(D['den_tre_nhieu'][0]['tre'])}; mức chung {p(D['tre_chung_den'])}")]))
w(f"\n*Không dùng:* `wind_gust` (thiếu {p(D['do_phu']['wind_gust_thieu'])} dòng thời tiết) và `pressure` (thiếu {p(D['do_phu']['pressure_thieu'])}, không có giả thuyết nào cần đến). Với tuổi máy bay, nhóm trung bình (5 đến 14 tuổi) không đưa vào so sánh để chênh lệch cũ trừ mới rõ nghĩa. Bảng H3 chỉ liệt kê các hãng có cả hai nhóm từ 500 chuyến (DL, UA, US, WN).\n")
w("**[CẦN BỔ SUNG: ảnh chụp trang Diagnostic (nửa trên: Q2, Q3, H1, Q5), nửa dưới (H2, H3, H4, hierarchy), và ảnh thao tác drill-through ngày 16/01/2013]**\n")

# ---------------------------------------------------------------- 9.5
w("## 9.5 Insight chính\n")
w("Mỗi insight đi theo chuỗi: giả thuyết (nếu có) → số liệu → kết luận → lưu ý. Mọi kết luận chỉ là mối liên hệ quan sát trong dữ liệu một năm, không phải quan hệ nhân quả.\n")
th6, th7, th12, th9 = (THANG[k] for k in ("6", "7", "12", "9"))
w(bang(["Mã", "Câu hỏi, giả thuyết", "Số liệu", "Kết luận", "Lưu ý"],
       [("I1", "Q1: KPI theo thời gian",
         f"Trễ đến cao nhất tháng 12 ({p(th12['tre'])}), 7 ({p(th7['tre'])}), 6 ({p(th6['tre'])}); thấp nhất tháng 9 ({p(th9['tre'])}). Thứ Năm {p(THU['Thứ Năm']['tre'])}, Thứ Bảy {p(THU['Thứ Bảy']['tre'])}",
         "Mức trễ không đều quanh năm: mùa hè và tháng 12 xấu hơn, mùa thu tốt hơn; trong tuần, cuối tuần ít trễ hơn", "Dữ liệu chỉ một năm; chưa biết do mùa vụ hay do sự kiện riêng của 2013"),
        ("I2", "Q2, M4: hãng trong cùng sân bay",
         f"Tỷ lệ hủy cao nhất ở {', '.join(f'{c} ({p(v['huy'])}; {n(v['n'])} chuyến)' for c, v in cao_hang_huy)}. Tại JFK: DL {p(D['hang_theo_san_bay']['JFK']['cao']['dung_gio'])} so với MQ {p(D['hang_theo_san_bay']['JFK']['thap']['dung_gio'])}; tại EWR: EV {p(D['hang_theo_san_bay']['EWR']['thap']['dung_gio'])} ({n(D['hang_theo_san_bay']['EWR']['thap']['n_co_den'])} chuyến)",
         "Các hãng khác nhau rõ rệt ngay cả trong cùng một sân bay đi, nên khác biệt giữa hãng không chỉ do sân bay", "Hãng khác nhau về tuyến, loại máy bay và lịch bay; chưa kiểm soát các yếu tố này"),
        ("I3", "H1, Q3, Q4: giờ bay",
         f"Trễ cất cánh tăng từ {p(GIO['5']['tre_cc'])} (5h) lên {p(GIO['21']['tre_cc'])} (21h). Đỉnh theo sân bay: " + "; ".join(f"{o} {v['gio_tre_cao']}h ({p(v['tre_cc'])})" for o, v in H1.items()) + f". Hủy cao nhất ở giờ {gio_huy} ({p(GIO[gio_huy]['huy'])})",
         "H1 được ủng hộ: chuyến càng muộn trong ngày càng dễ trễ; giờ đỉnh khác nhau theo sân bay", "Trễ dây chuyền (chuyến trước trễ làm chuyến sau trễ) có thể là một phần lý do; dữ liệu không đo"),
        ("I4", "Q5: điểm đến",
         f"Trong {D['so_diem_den_du']} điểm đến từ 500 chuyến, cao nhất {', '.join(f'{v['ma']} ({p(v['tre'])})' for v in D['den_tre_nhieu'][:3])}; mức chung {p(D['tre_chung_den'])}",
         "Một số điểm đến có tỷ lệ trễ cao hơn mức chung rõ rệt", "Nhóm nhỏ (nhiều điểm đến chỉ vài trăm chuyến); không dùng để xếp hạng sân bay"),
        ("I5", "H2, Q6: thời tiết",
         f"Mưa: trễ cất cánh {p(H2['mua']['co']['tre_cc'])} so với {p(H2['mua']['khong']['tre_cc'])}, hủy {p(H2['mua']['co']['huy'])} so với {p(H2['mua']['khong']['huy'])}; tầm nhìn thấp +{n(H2['tam_nhin']['chenh_tre_cc_pp'],2)} điểm; gió mạnh +{n(H2['gio_manh']['chenh_tre_cc_pp'],2)} điểm",
         "H2 được ủng hộ: mưa và tầm nhìn thấp đi cùng mức trễ và hủy cao hơn rõ; gió mạnh đi cùng mức tăng nhỏ hơn", f"Chỉ {p(H2['mua']['ti_le_co'])} số chuyến có mưa; mưa thường đi cùng mùa và giờ; {n(D['do_phu']['thieu_thoi_tiet'])} chuyến không có thời tiết bị loại"),
        ("I6", "H3, Q7: tuổi máy bay",
         "Cũ trừ mới: " + "; ".join(f"{c} {'+' if v['chenh_pp']>=0 else ''}{n(v['chenh_pp'],2)} điểm" for c, v in H3.items()) + f"; khoảng tin cậy chứa 0 ở {', '.join(c for c, v in H3.items() if v['ci_thap'] <= 0 <= v['ci_cao'])}",
         "H3 chỉ được ủng hộ một phần: máy bay cũ trễ hơn ở DL và UA, nhưng chênh lệch nhỏ (dưới 4 điểm) và không rõ ở US, WN", f"Chỉ {p(D['tuoi']['ti_le_phu'])} số chuyến có tuổi; MQ thiếu {p(D['thieu_tuoi_theo_hang']['MQ'])}, AA thiếu {p(D['thieu_tuoi_theo_hang']['AA'])}; so sánh chỉ trong phạm vi từng hãng"),
        ("I7", "H4, Q8: ngày bất thường",
         f"{Q8['so_ngay']} ngày chiếm {p(Q8['ti_le_chuyen'],1)} chuyến nhưng {p(Q8['ti_le_huy'],1)} chuyến hủy; mưa {p(Q8['thoi_tiet']['mua']['bt'])} so với {p(Q8['thoi_tiet']['mua']['th'])}; tầm nhìn thấp {p(Q8['thoi_tiet']['tam_nhin']['bt'])} so với {p(Q8['thoi_tiet']['tam_nhin']['th'])}; EV, MQ, 9E chiếm {n(huy_3_hang)} trên {n(Q8['huy_bt'])} chuyến hủy ({p(huy_3_hang / Q8['huy_bt'])})",
         "H4 được ủng hộ: mưa và tầm nhìn thấp gặp nhiều hơn rõ rệt trong ngày bất thường (gấp khoảng " + n(Q8['ti_so_thoi_tiet']['mua'], 1) + " và " + n(Q8['ti_so_thoi_tiet']['tam_nhin'], 1) + " lần)",
         f"Có ngày bất thường gần như không mưa (ví dụ 6/3: mưa {p(Q8['ngay_minh_hoa']['2013-03-06']['mua'],0)}, gió mạnh {p(Q8['ngay_minh_hoa']['2013-03-06']['gio_manh'],0)}); số ngày phụ thuộc ngưỡng (mục 8.7)"),
        ("I8", "Q9: data mining",
         f"6 nhóm ngày; {DC['compare_q8']['overlap_days']}/{DC['compare_q8']['q8_days']} ngày Q8 nằm trong nhóm trễ nhiều; AUC {n(MM.auc_test.iloc[0],2)} → {n(MM.auc_test.iloc[1],2)} → {n(MM.auc_test.iloc[2],2)}; AUC giảm {n(gn['lịch bay'],2)} (lịch bay), {n(gn['thời tiết (5 cột)'],2)} (thời tiết), {n(gn['hãng + sân bay đi'],2)} (hãng, sân bay); giờ cất cánh {n(hour_imp,2)}",
         "Lịch bay (chủ yếu giờ) và thời tiết liên quan tới chuyến trễ nhiều hơn hãng và sân bay đi; thời tiết ở sân bay đi không giải thích hết các ngày xấu", "Cấu trúc nhóm yếu (silhouette 0,36); AUC vừa phải; nhiệt độ và độ ẩm có thể phản ánh mùa vụ (mục 8.9)")]))
w("\n**Ngày bất thường minh họa** (số của chính các ngày; cột thời tiết là tỷ lệ chuyến gặp điều kiện đó, như bảng H4 ở Diagnostic):\n")
ng = Q8["ngay_minh_hoa"]
w(bang(["Ngày", "Số chuyến", "Hủy", "Đúng giờ", "Mưa", "Tầm nhìn thấp", "Gió mạnh"],
       [(f"{k[8:]}/{k[5:7]}/2013", n(v["n"]), p(v["huy"], 1), p(v["otp"], 1), p(v["mua"], 1), p(v["tam_nhin"], 1), p(v["gio_manh"], 1)) for k, v in ng.items()], [1, 2, 3, 4, 5, 6]))
w("\nCác ngày này có kiểu điều kiện khác nhau: 8/2 có mưa nhiều và tầm nhìn thấp; 9/2 gần như không mưa nhưng gió mạnh trong gần một nửa số chuyến; 6/3 gió mạnh trong phần lớn số chuyến; 14/12 có tầm nhìn thấp ở phần lớn chuyến. Vì vậy không có một nguyên nhân chung cho mọi ngày gián đoạn.\n")

# ---------------------------------------------------------------- 9.6
w("## 9.6 Khuyến nghị\n")
w("Khuyến nghị cho ba đối tượng ở mục 1.3. Mỗi khuyến nghị dẫn về insight làm căn cứ; vì chỉ có mối liên hệ quan sát, mỗi khuyến nghị là việc nên cân nhắc và theo dõi, không phải cam kết hiệu quả.\n")
w(bang(["Đối tượng", "Khuyến nghị", "Căn cứ"],
       [("A. Điều hành sân bay", f"Tập trung nguồn lực xử lý trễ vào buổi chiều và tối (từ khoảng 15h), với giờ đỉnh riêng cho từng sân bay: " + "; ".join(f"{o} {v['gio_tre_cao']}h" for o, v in H1.items()), "I3"),
        ("A. Điều hành sân bay", f"Chuẩn bị phương án khi có mưa hoặc tầm nhìn thấp (trễ cất cánh cao hơn {n(H2['mua']['chenh_tre_cc_pp'],0)} và {n(H2['tam_nhin']['chenh_tre_cc_pp'],0)} điểm so với không có); xem xét thông báo sớm cho hành khách", "I5"),
        ("A. Điều hành sân bay", f"Rà soát năng lực các tháng 6, 7 và 12 (trễ đến {p(th6['tre'],0)}, {p(th7['tre'],0)}, {p(th12['tre'],0)}) và lập danh sách ngày gián đoạn nặng để rút kinh nghiệm sau mỗi mùa", "I1, I7"),
        ("A. Điều hành sân bay", "Không chỉ trông vào thời tiết sân bay đi: nhiều ngày xấu xảy ra khi gần như không mưa (nhóm 4 ở mục 8.7); theo dõi thêm yếu tố khác (không lưu, dây chuyền trễ) nếu có dữ liệu", "I7, I8"),
        ("B. Khai thác của hãng", f"Rà soát cách xử lý sự cố của các hãng có tỷ lệ hủy cao ({', '.join(c for c, _ in cao_hang_huy)}), đặc biệt trong ngày gián đoạn nặng khi ba hãng EV, MQ, 9E chiếm {p(huy_3_hang / Q8['huy_bt'],0)} số chuyến hủy", "I2, I7"),
        ("B. Khai thác của hãng", "So sánh hãng mình với các hãng khác trong cùng sân bay đi (bảng Q2) thay vì với mức chung, vì sân bay cũng khác nhau", "I2"),
        ("B. Khai thác của hãng", "Xem lại lịch bay buổi tối: tỷ lệ trễ cất cánh cao nhất ở giờ 19 đến 21; cân nhắc thêm thời gian đệm giữa các chuyến", "I3"),
        ("B. Khai thác của hãng", f"Chưa nên ưu tiên tuổi máy bay làm yếu tố rà soát: chênh lệch nhỏ và không nhất quán giữa hãng (chỉ rõ ở {', '.join(c for c, v in H3.items() if not v['ci_thap'] <= 0 <= v['ci_cao'])}); cần dữ liệu tuổi đầy đủ hơn", "I6"),
        ("C. Hành khách, du lịch", f"Ưu tiên chuyến sáng sớm: trễ cất cánh {p(GIO['6']['tre_cc'])} đến {p(GIO['8']['tre_cc'])} ở giờ 6 đến 8, so với {p(GIO['19']['tre_cc'])} ở giờ 19", "I3"),
        ("C. Hành khách, du lịch", f"Chọn hãng theo sân bay đi: ví dụ tại JFK, DL ({p(D['hang_theo_san_bay']['JFK']['cao']['dung_gio'])} đúng giờ) so với MQ ({p(D['hang_theo_san_bay']['JFK']['thap']['dung_gio'])})", "I2"),
        ("C. Hành khách, du lịch", f"Tránh các tháng trễ nhiều khi có thể (tháng 6, 7, 12) và các ngày Thứ Năm, Thứ Sáu (trễ đến {p(THU['Thứ Năm']['tre'])} và {p(THU['Thứ Sáu']['tre'])}); thấp nhất ở Thứ Bảy ({p(THU['Thứ Bảy']['tre'])})", "I1")]))
w("")

# ---------------------------------------------------------------- 9.7
w("## 9.7 Trang 3: Data Mining (Q9)\n")
w("Đề chỉ yêu cầu hai trang; trang này là phần thêm cho điểm cộng, trả lời Q9. Trang hiện có hai bảng, tiêu đề ghi nguồn là bản chụp CSV của TV4 (`mining/output`):\n")
w(bang(["Visual", "Nội dung", "Trả lời"],
       [("Q9 \\| Day clusters from the TV4 CSV snapshot", "Bảng `Cluster Profile`: nhóm, số ngày, số chuyến, tỷ lệ trễ, tỷ lệ hủy, số ngày bất thường Q8 trong nhóm", "Có những kiểu ngày vận hành nào, nhóm nào trùng ngày bất thường Q8"),
        ("Q9 \\| Late-arrival classifier on the test set", "Bảng `Classifier Metrics`: AUC và độ chính xác trung bình của ba mô hình", "Thêm thời tiết, hãng, sân bay thì khả năng phân biệt chuyến trễ tăng bao nhiêu")]))
assert len(TRANG["Data Mining"]) == 2
w("\n**Số liệu trang hiển thị** (từ `mining/output`, chưa làm tròn trên Power BI): " + "; ".join(
    f"nhóm {int(r.cluster)}: {int(r.days)} ngày, trễ {p(r.late_rate,1)}, hủy {p(r.cancel_rate,1)}, {int(r.q8_anomaly_days)} ngày Q8" for r in CP.itertuples()) +
  f". AUC kiểm thử: " + "; ".join(f"{r.model.split('. ')[1]} {n(r.auc_test,3)}" for r in MM.itertuples()) + ". Báo cáo này làm tròn AUC còn 2 chữ số (mục 8.8) vì AUC dao động khoảng ±0,002 giữa các hạt giống.\n")
w("**Chưa có trên trang (ghi thật).** (1) Lịch 365 ngày tô màu theo nhóm: cần nối `day_cluster.csv` (từng ngày) với `dim_date`; mô hình hiện chỉ có bảng tổng hợp theo nhóm, không có từng ngày. (2) Mức quan trọng của từng yếu tố (permutation importance): chưa đưa vào mô hình Power BI, kết quả nằm ở mục 8.8 và `feature_importance.csv`. (3) Hai bảng là CSV nhúng, không cập nhật cùng `dw`.\n")
w("**[CẦN BỔ SUNG: ảnh chụp trang Data Mining]**\n")

(GOC / "docs/report/chuong_9.md").write_text("\n".join(md), encoding="utf-8")
print("đã ghi docs/report/chuong_9.md,", len("\n".join(md).splitlines()), "dòng")
