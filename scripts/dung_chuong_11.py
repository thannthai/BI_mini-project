"""Dựng docs/report/chuong_11.md (giả định, hạn chế, hướng phát triển); số liệu đọc từ so_lieu_chuong_8.json và mining/output.

Chạy tại gốc repo:  .venv/bin/python scripts/dung_chuong_11.py
"""
import json
from pathlib import Path

import pandas as pd

GOC = Path(__file__).resolve().parent.parent
D = json.loads((GOC / "docs/report/so_lieu/so_lieu_chuong_8.json").read_text(encoding="utf-8"))
CL = json.loads((GOC / "mining/output/delay_classifier.json").read_text(encoding="utf-8"))
DC = json.loads((GOC / "mining/output/day_clusters.json").read_text(encoding="utf-8"))
KS = pd.read_csv(GOC / "mining/output/k_selection.csv")
TS = pd.read_csv(GOC / "mining/output/threshold_sensitivity.csv")


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def p(x, d=2):
    return n(100 * x, d) + "%"


def bang(tieu_de, hang, can_phai=None):
    can_phai = can_phai or []
    dong = ["| " + " | ".join(tieu_de) + " |", "|" + "|".join("---:" if i in can_phai else "---" for i in range(len(tieu_de))) + "|"]
    return "\n".join(dong + ["| " + " | ".join(str(c) for c in h) + " |" for h in hang])


TOT, T, K, DP, KD, Q8 = D["tong_chuyen"], D["trang_thai"], D["kpi_nam"], D["do_phu"], D["khong_den"], D["Q8"]
cap = TS[TS.cancel_threshold.notna() & TS.ontime_threshold.notna()]
n_arr, n_dep_ok = K["n_co_den"], K["n_co_den"] + T["khong_den"]
otp_hien_tai = T["dung_gio"] / n_arr
otp_tre = T["dung_gio"] / n_dep_ok                      # coi 1.175 chuyến là trễ (vào mẫu số, không vào tử số)
otp_dung = (T["dung_gio"] + T["khong_den"]) / n_dep_ok  # coi 1.175 chuyến là đúng giờ
assert abs(otp_hien_tai - K["dung_gio"]) < 1e-12
nho = [c for c, v in D["hang"].items() if v["n"] < 500]
cuoi_nam = 776   # chuyến ngày 31/12, đã đối chiếu ở mục 8.6 (336.776 − 336.000)
assert D["mart_vs_csv"]["tong_chuyen_mart"] - D["mart_vs_csv"]["tong_chuyen_csv"] == cuoi_nam

md = []
w = md.append
w("# Chương 11. Giả định, hạn chế và hướng phát triển\n")
w("Chương này tách ba điều mà người đọc cần phân biệt: **giả định** là lựa chọn của nhóm khi xử lý dữ liệu (đổi lựa chọn thì KPI đổi); **hạn chế của dữ liệu** là giới hạn của bản thân bộ dữ liệu (nhóm không sửa được); **hạn chế của hệ thống** là những việc hệ thống hiện chưa làm hoặc làm chưa đủ tốt. Số liệu lấy từ `docs/report/so_lieu/so_lieu_chuong_8.json` (tính từ CSV gốc) và `mining/output/`; các số đã xuất hiện ở chương trước được ghi kèm mục.\n")

# ---------------------------------------------------------------- 11.1
w("## 11.1 Giả định của phân tích\n")
w(bang(["#", "Giả định", "Số chuyến bị ảnh hưởng", "Tác động đến KPI"],
       [(1, "Chuyến **hủy** là chuyến không có `dep_time` (`dep_time` = NA). Dữ liệu không có cột xác nhận hủy",
         f"{n(T['huy'])} ({p(T['huy']/TOT)})", "Tỷ lệ hủy tính trên mọi chuyến; chuyến hủy không có độ trễ và không vào mẫu số của tỷ lệ đúng giờ hay trễ"),
        (2, f"Chuyến **đã cất cánh nhưng không có `arr_delay`** xếp nhóm riêng (`departed_no_arrival`) và **không gọi là chuyển hướng**: {n(KD['co_arr_time'])} chuyến có `arr_time`, {n(KD['co_air_time'])} chuyến có `air_time`, không có cột xác nhận nguyên nhân",
         f"{n(KD['n'])} ({p(KD['n']/TOT)})", f"Loại khỏi mẫu số của tỷ lệ đúng giờ: {p(otp_hien_tai)}. Nếu tính nhóm này là trễ thì {p(otp_tre)}; nếu tính là đúng giờ thì {p(otp_dung)}. Chênh lệch tối đa {n(100*max(abs(otp_tre-otp_hien_tai), abs(otp_dung-otp_hien_tai)),2)} điểm phần trăm"),
        (3, "Ngưỡng **15 phút** của `arr_delay` phân biệt đúng giờ và trễ (quy ước thường dùng, mục 1.5); tỷ lệ trễ cất cánh dùng `dep_delay` ≥ 15 phút",
         f"{n(T['tre'])} chuyến trễ đến", f"Đổi ngưỡng thì KPI đổi: tỷ lệ trễ đến là {p(D['arr']['tu_15'])} ở ngưỡng 15 phút, {p(D['arr']['tu_60'])} ở 60 phút, {p(D['arr']['tu_120'])} ở 120 phút. Ngưỡng nằm ở hai nơi: phép tính trạng thái chuyến ở dbt (`stg_flights`) và measure `Late Departures` trong DAX (`>= 15`); đổi ngưỡng nghĩa là sửa cả hai, nạp lại fact rồi refresh mô hình. Độ trễ gốc vẫn được giữ nên không mất dữ liệu"),
        (4, "Thời tiết ghép theo (`origin`, `time_hour` UTC), tức thời tiết của giờ cất cánh theo lịch tại sân bay đi",
         f"{n(DP['thieu_thoi_tiet'])} chuyến không ghép được ({p(DP['thieu_thoi_tiet']/TOT)})", "Các chuyến này vào thành viên Unknown và bị loại khỏi mọi so sánh theo thời tiết (mục 9.4)"),
        (5, "Ngày của chuyến là ngày theo giờ **New York** (`year`, `month`, `day`); giờ UTC chỉ dùng để nối thời tiết", "38.444 (11,42%) chuyến có ngày UTC khác ngày New York (mục 6.2)", "Số chuyến theo tháng và theo ngày dùng ngày New York; nếu dùng ngày UTC thì ranh giới tháng đổi"),
        (6, "**Tuổi máy bay** = 2013 trừ năm sản xuất; nhóm mới dưới 5 tuổi, trung bình 5 đến 14, cũ từ 15 tuổi; Q7 chỉ so mới với cũ trong từng hãng",
         f"{n(D['tuoi']['khong_tuoi'])} chuyến không có tuổi ({p(1-D['tuoi']['ti_le_phu'])})", "Q7 chỉ phân tích được trên phần có tuổi; nhóm trung bình không đưa vào so sánh"),
        (7, "**Ngày bất thường** là ngày có tỷ lệ hủy ≥ 10% hoặc tỷ lệ đúng giờ < 50% (ngưỡng đặt trước, mục 1.4)", f"{Q8['so_ngay']} ngày ({n(Q8['chuyen_bt'])} chuyến)",
         f"Số ngày phụ thuộc ngưỡng: từ {int(cap.anomaly_days.min())} đến {int(cap.anomaly_days.max())} khi đổi ngưỡng hủy (5% đến 20%) và đúng giờ (40% đến 60%) cùng lúc (mục 8.7)"),
        (8, "**Data mining:** \"trễ\" là `arr_delay` ≥ 15 phút và chỉ dùng chuyến có `arr_delay`; ngày không có thời tiết bị loại khỏi phân cụm; không dùng biến tháng khi kiểm tra theo thời gian; loại `wind_speed` > 200",
         f"{n(CL['n_flights'])} chuyến trong phân loại; {DC['days_missing_weather']} ngày ({n(cuoi_nam)} chuyến, ngày 31/12) bị loại khỏi phân cụm; 1 dòng gió bị loại (0 chuyến ảnh hưởng)", "Kết quả data mining chỉ nói về chuyến có dữ liệu đến và 364 ngày; không nói về chuyến hủy ở mức từng chuyến")], [2]))
w("")

# ---------------------------------------------------------------- 11.2
w("## 11.2 Hạn chế của dữ liệu\n")
w(bang(["Hạn chế", "Số liệu", "Ảnh hưởng đến phân tích"],
       [("Chỉ có chuyến **cất cánh** từ ba sân bay New York (EWR, JFK, LGA); không có chuyến đến New York; chỉ **một năm (2013)**", f"{n(TOT)} chuyến", "Kết luận chỉ cho dữ liệu này; không tách được mùa vụ khỏi sự kiện riêng của năm 2013; không nói được về xu hướng nhiều năm"),
        ("**Không có cột nguyên nhân trễ** (hãng, thời tiết, không lưu...)", "—", "Mọi phân tích yếu tố chỉ là so sánh nhóm (đi kèm), không đo được đóng góp thật; không kết luận nhân quả"),
        ("Dữ liệu thời tiết thiếu giờ", f"{n(DP['thieu_thoi_tiet'])} chuyến ({p(DP['thieu_thoi_tiet']/TOT)}) không có thời tiết, gồm 932 chuyến cuối năm (sau giờ thời tiết cuối cùng) và 624 chuyến rơi vào giờ thiếu giữa năm (mục 2.4)", "Loại khỏi các so sánh thời tiết; ngày 31/12 không vào phân cụm"),
        ("Cột thời tiết gần như rỗng hoặc ít dùng được", f"`wind_gust` thiếu {p(DP['wind_gust_thieu'])}; `pressure` thiếu {p(DP['pressure_thieu'])}; `planes.speed` thiếu {p(DP['planes_speed_thieu'])}", "Không dùng `wind_gust` và `planes.speed`; `pressure` chưa dùng"),
        ("Một giá trị đo lỗi", "1 dòng `wind_speed` = 1.048,36 dặm/giờ", "Loại ở staging (quy tắc R4), 0 chuyến bị ảnh hưởng"),
        ("Số đăng ký máy bay (`tailnum`) không ghép được bảng `planes`", f"{n(DP['tailnum_khong_khop'])} chuyến (14,87%); thêm {n(DP['thieu_tailnum'])} chuyến thiếu `tailnum` (0,75%)", "Vào thành viên suy ra hoặc Unknown (mục 6.2), thuộc tính để rỗng"),
        ("Thiếu tuổi máy bay, tập trung ở hai hãng", f"{n(D['tuoi']['khong_tuoi'])} chuyến ({p(1-D['tuoi']['ti_le_phu'])}); MQ thiếu {p(D['thieu_tuoi_theo_hang']['MQ'])}, AA thiếu {p(D['thieu_tuoi_theo_hang']['AA'])} số chuyến của hãng (gồm máy bay không có trong `planes` và máy bay thiếu năm sản xuất)", "Q7 chỉ so sánh trong từng hãng và chỉ đủ dữ liệu cho DL, UA, US, WN (mục 9.4); không so hãng này với hãng khác theo tuổi"),
        ("Điểm đến không có trong bảng sân bay", f"{n(DP['dest_khong_co_trong_airports'])} chuyến, 4 mã (BQN, PSE, SJU, STT)", "Thành viên suy ra: giữ nguyên số chuyến, thiếu tên và tọa độ"),
        ("Nhóm quá nhỏ", f"Hãng {', '.join(nho)} dưới 500 chuyến; {D['so_diem_den'] - D['so_diem_den_du']} trên {D['so_diem_den']} điểm đến dưới 500 chuyến có dữ liệu đến", "Không xếp hạng, không đưa vào so sánh (mục 1.4); AI cũng chỉ trả lời nhóm từ 500 chuyến"),
        ("Không có thông tin chuyến liên tiếp và nhu cầu hành khách", "—", "Không đo được trễ dây chuyền (chuyến trước trễ làm chuyến sau trễ) hay tải sân bay, dù chúng có thể giải thích một phần mức trễ buổi tối")], [1]))
w("\nTừ các hạn chế trên, kết luận của báo cáo chỉ nên đọc là **mô tả một năm dữ liệu của ba sân bay**, không phải quy luật chung của ngành hàng không.\n")

# ---------------------------------------------------------------- 11.3
w("## 11.3 Hạn chế của hệ thống\n")
w("**Pipeline và kho dữ liệu.**\n")
w("- Dữ liệu là tĩnh, nên nạp tăng dần được **mô phỏng** theo batch tháng bằng watermark (mục 5.3), không phải bắt thay đổi dữ liệu thật. SSIS Incremental có thể đặt lịch bằng Windows Task Scheduler (`scripts/register_incremental_schedule.ps1`); các bước sau thì chưa có lịch: `dbt build`, các script data mining và refresh Power BI đều chạy tay.\n"
  "- Dimension được dựng lại toàn bộ mỗi lần chạy; khóa thay thế sinh bằng `ROW_NUMBER` có thể dịch khi có thành viên mới, nên cần lượt `--full-refresh` đồng bộ cho dimension và fact (mục 6.3). Dimension dùng SCD Type 1, chưa lưu lịch sử thay đổi thuộc tính.\n"
  "- Phần metadata mở rộng (ERD và bảng mô tả cột cho mục 5.6, ánh xạ staging → dw) chưa hoàn tất; liên kết `rule_key` giữa SSIS, dbt và `meta` cần TV2 và TV4 rà soát.\n"
  "- Số dòng và tổng chính đã đối chiếu CSV → staging → `dw` (mục 7.3); riêng các bảng `dw` mới nhất của TV2 chưa được dùng làm đầu vào cho hai script mining (mục 8.6).\n")
w("**Semantic model và dashboard.**\n")
w("- Mô hình ở chế độ **Import**: dữ liệu là ảnh chụp, không tự cập nhật theo kho dữ liệu; refresh định kỳ trên Power BI Service cần cấu hình nguồn và gateway riêng.\n"
  "- Hai bảng data mining là **CSV nhúng**, không cập nhật cùng `dw`, không nối với `dim_date`; trang Data Mining chưa có lịch 365 ngày theo nhóm và chưa có mức quan trọng của yếu tố (mục 9.7).\n"
  "- Dashboard không hiển thị tỷ trọng số phút trễ theo nhóm; chẩn đoán dựa trên chênh lệch tỷ lệ (mục 9.4).\n"
  "- Đối chiếu độc lập (DAX so với CSV, 386 giá trị) bao quát các mẫu truy vấn của AI (số đếm, độ trễ, khoảng tin cậy tuổi máy bay và các phép tính tỷ lệ ở phía Python), không chạy các measure `Eligible …`, `Abnormal Day` và phần lớn measure tỷ lệ của dashboard (mục 9.2, 10.6).\n")
w("**Data mining.**\n")
w(f"- Cấu trúc nhóm yếu: silhouette {n(KS[KS.k==6].silhouette.iloc[0],2)} ở k = 6, và k = 2 hoặc k = 7 cho silhouette cao hơn; số nhóm là lựa chọn thiết kế (mục 8.7).\n"
  f"- Các nhóm gom dựa trên chính tỷ lệ trễ và tỷ lệ hủy, nên việc trùng với ngày bất thường Q8 ({DC['compare_q8']['overlap_days']}/{DC['compare_q8']['q8_days']} ngày) chỉ cho thấy hai cách gom nhất quán, không phải bằng chứng độc lập; quy tắc nhóm \"trễ nhiều\" đặt sau khi xem kết quả.\n"
  f"- Chỉ một năm, AUC {n(CL['auc_full'],2)} ở mức vừa phải, nhiệt độ và độ ẩm có thể phản ánh mùa vụ; mô hình chỉ so sánh mức liên quan, không dùng để dự báo.\n"
  "- Kết quả phân loại lấy từ lần chạy trên `dw` bản đầu (giống hệt CSV); chưa chạy lại trên `dw` bản cuối.\n")
w("**Thành phần AI.**\n")
w("- Phụ thuộc Power BI và đăng nhập: token Azure hết hạn sau khoảng 1 giờ (phải chạy lại `az login`); không có đường dự phòng, nên Power BI lỗi thì AI không trả lời.\n"
  "- Bộ kiểm chứng kiểm số, thực thể, từ chỉ nguyên nhân, so sánh mạnh và lưu ý bắt buộc, nhưng **không hiểu ý nghĩa cả câu**; số khớp chưa đảm bảo câu chữ đúng ý.\n"
  "- Câu kết hợp nhiều điều kiện và câu so sánh theo thứ trong tuần bị từ chối vì nằm ngoài dashboard; AI không diễn giải mức quan trọng của yếu tố vì không có trong mô hình Power BI.\n"
  "- Số đánh giá **lạc quan** (các bộ đã dùng để sửa lỗi) khác số **khách quan** (bộ câu hỏi mới); bộ mới chỉ có 8 câu (mục 10.6). Gói Gemini miễn phí có hạn mức lượt gọi thấp, nên không chạy lặp bộ đánh giá để đo độ dao động giữa các lần gọi.\n")

# ---------------------------------------------------------------- 11.4
w("## 11.4 Hướng phát triển\n")
w("Các cải tiến dưới đây đều khả thi với kiến trúc hiện tại và được sắp theo mức độ cần thiết.\n")
w(bang(["#", "Cải tiến", "Giải quyết hạn chế nào", "Việc cần làm"],
       [(1, "Đưa kết quả data mining vào Power BI đầy đủ", "Trang Data Mining thiếu lịch 365 ngày và mức quan trọng (11.3)", "Nối `day_cluster.csv` (từng ngày) với `dim_date`, thêm bảng `feature_importance` vào mô hình; hoặc đọc từ schema `mining` trong SQL Server"),
        (2, "Chuyển script mining sang đọc `mart_day_features` trong `dw` và chạy lại trên `dw` bản cuối", "Kết quả mining chưa đối chiếu với `dw` bản cuối (8.6)", "Sửa `day_clusters.py`, `threshold_sensitivity.py` đọc từ `dw`; chạy `--write-sql`; so với CSV"),
        (3, "Refresh Power BI theo lịch và cấp quyền gọi API bằng ứng dụng thay vì `az login`", "Dữ liệu Import không cập nhật; token hết hạn sau 1 giờ (11.3)", "Cấu hình gateway và lịch refresh trên Power BI Service; dùng service principal nếu quản trị viên cho phép"),
        (4, "Thêm dữ liệu nhiều năm và cột nguyên nhân trễ", "Chỉ một năm, không có nguyên nhân (11.2)", "Dùng nguồn khác cùng cấu trúc, ví dụ dữ liệu đúng giờ của Cục Thống kê Vận tải Hoa Kỳ (BTS) có các cột nguyên nhân trễ; mở rộng `dim_date` và `fact_flight` nhiều năm"),
        (5, "Bổ sung nguồn đăng ký máy bay đầy đủ hơn", "Thiếu tuổi máy bay ở MQ và AA (11.2)", "Ghép thêm bảng đăng ký máy bay bên ngoài vào `dim_plane`; chạy lại Q7 cho các hãng thiếu dữ liệu"),
        (6, "Đo trễ dây chuyền bằng `tailnum`", "Không đo được ảnh hưởng của chuyến trước (11.2)", "Với mỗi chuyến, thêm độ trễ của chuyến trước của cùng máy bay trong ngày làm đặc trưng ở mô hình phân loại và so với giả thuyết H1"),
        (7, "Nối lịch chạy cho cả chuỗi và lưu lịch sử thuộc tính (SCD Type 2)", "Chỉ SSIS có lịch; dbt, mining, Power BI chạy tay; dimension chỉ Type 1 (11.3)", "Lập lịch `dbt build`, script mining và refresh Power BI nối tiếp sau lượt SSIS đã có lịch (Task Scheduler hoặc SQL Server Agent); chuyển dimension cần lịch sử sang Type 2 theo mục 4.3.9"),
        (8, "Mở rộng bộ đánh giá AI và thêm mẫu hỏi đáp", "Bộ khách quan chỉ 8 câu; câu kết hợp bị từ chối (10.6, 11.3)", "Viết thêm câu hỏi mới trước khi chạy; thêm mẫu DAX cho câu kết hợp (ví dụ hãng và giờ); thử thêm model khác qua biến môi trường"),
        (9, "Kiểm chứng ý nghĩa câu trả lời", "Bộ kiểm chứng không hiểu cả câu (10.2)", "Thêm bước kiểm tra do người đọc rà soát mẫu ngẫu nhiên, hoặc dùng một LLM khác làm bộ chấm có đối chiếu với facts và có báo cáo độ lệch")], [0]))
w("")

(GOC / "docs/report/chuong_11.md").write_text("\n".join(md), encoding="utf-8")
print("đã ghi docs/report/chuong_11.md,", len("\n".join(md).splitlines()), "dòng")
