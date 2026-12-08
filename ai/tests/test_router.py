import pytest

from ai.router import dinh_tuyen, dinh_tuyen_theo_luat, kiem_tra_tham_so
from ai.templates import ThamSoKhongHopLe

DM = {"hang": {"AA": "American Airlines Inc.", "DL": "Delta Air Lines Inc.", "B6": "JetBlue Airways",
               "US": "US Airways Inc.", "UA": "United Air Lines Inc."}, "san_bay_di": ["EWR", "JFK", "LGA"]}


def kq(cau):
    return dinh_tuyen(cau, DM)


@pytest.mark.parametrize("cau,intent,params", [
    ("Tóm tắt KPI cả năm", "tom_tat", {}),
    ("Cho tôi tổng quan hiệu suất", "tom_tat", {}),
    ("Giải thích các ngày bất thường", "giai_thich", {}),
    ("Những ngày tệ nhất năm là ngày nào?", "giai_thich", {}),
    ("Hãng nào đúng giờ nhất ở JFK?", "T3", {"san_bay_di": "JFK"}),
    ("so sánh các hãng tại Newark", "T3", {"san_bay_di": "EWR"}),
    ("Hãng nào trễ nhiều ở LGA", "T3", {"san_bay_di": "LGA"}),
    ("Tỷ lệ đúng giờ theo từng giờ trong ngày?", "T4", {}),
    ("Khung giờ nào hay trễ ở JFK?", "T4", {"san_bay_di": "JFK"}),
    ("Buổi sáng có trễ nhiều không", "T4", {}),
    ("Tỷ lệ đúng giờ tháng 12 là bao nhiêu?", "T2", {"thang": 12}),
    ("KPI theo tháng", "T2", {}),
    ("Top 5 điểm đến trễ nhiều nhất", "T5", {"top": 5}),
    ("Điểm đến nào hay trễ?", "T5", {}),
    ("Trời mưa có ảnh hưởng đến trễ không?", "T6", {"yeu_to": "mua"}),
    ("Tầm nhìn thấp và hủy chuyến", "T6", {"yeu_to": "tam_nhin"}),
    ("Gió mạnh đi kèm trễ cất cánh ra sao", "T6", {"yeu_to": "gio_manh"}),
    ("Thời tiết ảnh hưởng thế nào?", "T6", {}),
    ("Máy bay cũ có trễ hơn không?", "T7", {}),
    ("Tuổi máy bay của hãng AA có ảnh hưởng không", "T7", {"hang": "AA"}),
    ("Tuổi máy bay Delta", "T7", {"hang": "DL"}),
    ("Tỷ lệ hủy chuyến cả năm?", "T1", {}),
    ("Có bao nhiêu chuyến bay?", "T1", {}),
    ("Độ trễ trung bình là bao nhiêu", "T1", {}),
])
def test_dinh_tuyen_dung(cau, intent, params):
    q = kq(cau)
    assert (q.intent, q.params) == (intent, params), q


@pytest.mark.parametrize("cau", [
    "Dự báo tỷ lệ trễ năm 2014", "Ngày mai có trễ chuyến không?", "Năm 2012 hãng nào tốt nhất",
    "Có bao nhiêu hành khách?", "Vì sao hãng AA bị phạt?", "Doanh thu của hãng Delta", "Tháng sau sẽ trễ nhiều không",
    "Giá vé trung bình", "Lương phi công là bao nhiêu",
])
def test_cau_bay_bi_tu_choi_khong_goi_llm(cau):
    q = kq(cau)
    assert q.intent == "ngoai_pham_vi" and q.nguon == "luat"
    assert "2013" in q.thong_bao and "có thể trả lời" in q.thong_bao


def test_thieu_san_bay_cho_t3_thi_hoi_lai():  # không có LLM
    q = kq("Hãng nào đúng giờ nhất?")
    assert q.intent == "T3" and q.hoi_lai and "sân bay nào" in q.thong_bao


def test_nhieu_san_bay_cho_t3_thi_hoi_lai():
    assert kq("So sánh các hãng ở JFK và LGA").hoi_lai


def test_thang_ngoai_khoang():
    q = kq("Tỷ lệ trễ tháng 13")
    assert q.hoi_lai and "1 đến 12" in q.thong_bao


def test_khong_khop_gi_va_khong_co_llm_thi_tu_choi():
    q = kq("Bạn khỏe không?")
    assert q.intent == "ngoai_pham_vi"


def test_nhieu_chu_de_chon_theo_uu_tien():
    q = kq("Hãng nào ở JFK trễ khi mưa?")
    assert q.intent in {"T6", "T3"} and "ưu tiên" in q.ly_do


def test_dung_gio_khong_bi_nham_voi_khung_gio():
    q, ung_vien = dinh_tuyen_theo_luat("Tỷ lệ đúng giờ cả năm", DM)
    assert q.intent == "T1" and "T4" not in ung_vien


# ---- kiểm tra tham số ----
@pytest.mark.parametrize("intent,params", [
    ("T3", {"san_bay_di": "XXX"}), ("T3", {}), ("T2", {"thang": 13}), ("T2", {"thang": "5"}), ("T5", {"top": 99}),
    ("T6", {"yeu_to": "tuyet"}), ("T7", {"hang": "ZZ"}), ("T1", {"thang": 1}), ("T3", {"san_bay_di": "JFK", "x": 1}),
])
def test_tham_so_sai_bi_chan(intent, params):
    with pytest.raises(ThamSoKhongHopLe):
        kiem_tra_tham_so(intent, params, DM)


def test_tham_so_dung():
    assert kiem_tra_tham_so("T3", {"san_bay_di": "JFK"}, DM) == {"san_bay_di": "JFK"}
    assert kiem_tra_tham_so("T4", {"san_bay_di": None}, DM) == {}


# ---- LLM giả cho bộ định tuyến ----
class LLMGia:
    def __init__(self, van_ban):
        self.van_ban, self.so_lan = van_ban, 0

    def generate(self, **kw):
        self.so_lan += 1
        from ai.llm import KetQuaLLM
        return KetQuaLLM(self.van_ban, "gia", False)


def test_llm_dinh_tuyen_khi_luat_khong_chac():
    llm = LLMGia('{"intent": "T2", "params": {"thang": 7}, "ly_do": "hỏi tháng 7"}')
    q = dinh_tuyen("Bạn khỏe không?", DM, llm=llm)
    assert llm.so_lan == 1 and q.nguon == "llm" and q.params == {"thang": 7}


@pytest.mark.parametrize("van_ban", [
    '{"intent": "DROP TABLE", "params": {}}', '{"intent": "T3", "params": {"san_bay_di": "XXX"}}',
    "không phải json", '{"intent": "T2", "params": {"thang": 99}}', '{"intent": "T1", "params": {"x": 1}}',
])
def test_llm_tra_ve_xau_thi_tu_choi(van_ban):
    q = dinh_tuyen("Bạn khỏe không?", DM, llm=LLMGia(van_ban))
    assert q.intent == "ngoai_pham_vi"


def test_cau_ro_rang_khong_goi_llm():
    llm = LLMGia('{"intent": "T1", "params": {}}')
    kq_ = dinh_tuyen("Hãng nào đúng giờ nhất ở JFK?", DM, llm=llm)
    assert kq_.intent == "T3" and llm.so_lan == 0


# ---- ghi nhớ ngữ cảnh (câu hỏi tiếp nối) ----
from ai.router import QuyetDinh  # noqa: E402

DM2 = {**DM, "diem_den": {"LAX", "ATL"}}


def tiep(cau, truoc):
    return dinh_tuyen(cau, DM2, ngu_canh=truoc)


def test_tiep_noi_doi_san_bay():
    q = tiep("Còn LGA thì sao?", QuyetDinh("T3", {"san_bay_di": "JFK"}))
    assert (q.intent, q.params) == ("T3", {"san_bay_di": "LGA"}) and "tiếp nối" in q.ly_do


def test_tiep_noi_doi_hang():
    q = tiep("Thế còn Delta?", QuyetDinh("T7", {"hang": "AA"}))
    assert (q.intent, q.params) == ("T7", {"hang": "DL"})


def test_tiep_noi_doi_top():
    q = tiep("Còn top 10 thì sao", QuyetDinh("T5", {"top": 5}))
    assert (q.intent, q.params) == ("T5", {"top": 10})


def test_tra_loi_cho_cau_hoi_lai_khong_can_dau_hieu():
    truoc = dinh_tuyen("Hãng nào đúng giờ nhất?", DM2)
    assert truoc.hoi_lai
    q = tiep("JFK", truoc)
    assert (q.intent, q.params) == ("T3", {"san_bay_di": "JFK"}) and not q.hoi_lai


def test_khong_co_ngu_canh_thi_khong_tiep_noi():
    assert dinh_tuyen("Còn LGA thì sao?", DM2).intent == "ngoai_pham_vi"


def test_cau_co_chu_de_rieng_thi_khong_bi_ep_tiep_noi():
    q = tiep("Còn tỷ lệ hủy theo tháng?", QuyetDinh("T3", {"san_bay_di": "JFK"}))
    assert q.intent == "T2"


def test_khong_co_tham_so_moi_thi_khong_tiep_noi():
    assert tiep("Còn gì nữa không?", QuyetDinh("T3", {"san_bay_di": "JFK"})).intent == "ngoai_pham_vi"


SPEC_TRUOC = {"measure": "cancel", "group_by": ["hang"], "filter": {"thang": 12}, "sort": "desc", "limit": 3}








# ---- câu kết hợp nhiều điều kiện: nằm ngoài dashboard nên bị từ chối ----




def test_cau_nhieu_chu_de_dua_cho_llm_khi_co_llm():
    llm = LLMGia('{"intent": "ngoai_pham_vi", "params": {}, "ly_do": "kết hợp hãng và tháng"}')
    q = dinh_tuyen("Hãng nào hủy nhiều nhất vào tháng 12?", DM2, llm=llm)
    assert llm.so_lan == 1 and q.intent == "ngoai_pham_vi"




# ---- các điểm yếu tìm thấy khi chuẩn bị bộ đánh giá ----
def test_thang_nao_la_cau_hoi_theo_thang():
    q = kq("Tháng nào đúng giờ nhất và kém nhất?")
    assert (q.intent, q.params) == ("T2", {})




@pytest.mark.parametrize("cau", ["Tỷ lệ đúng giờ cả năm là bao nhiêu?", "Tỷ lệ hủy chuyến cả năm?", "Chuyến bay có hay bị delay không?",
                                 "Có bao nhiêu chuyến bay?"])
def test_cau_kpi_ngan_hoac_noi_ro_ca_nam_van_chac_chan(cau):
    q, _ = dinh_tuyen_theo_luat(cau, DM)
    assert q is not None and q.intent == "T1"


def test_nhac_san_bay_ma_mau_khong_loc_duoc_thi_hoi_llm():
    cau = "Ở sân bay JFK, chuyến bay lúc mưa trễ cất cánh bao nhiêu phần trăm?"
    assert dinh_tuyen_theo_luat(cau, DM)[0] is None
    assert kq(cau).intent == "T6"                                    # không có LLM: dùng T6
    llm = LLMGia('{"intent": "ngoai_pham_vi", "params": {}, "ly_do": "kết hợp sân bay và thời tiết"}')
    q = dinh_tuyen(cau, DM2, llm=llm)
    assert llm.so_lan == 1 and q.intent == "ngoai_pham_vi"


def test_nhac_san_bay_voi_mau_loc_duoc_thi_van_dung_luat():
    q, _ = dinh_tuyen_theo_luat("Khung giờ nào hay trễ ở JFK?", DM)
    assert q is not None and (q.intent, q.params) == ("T4", {"san_bay_di": "JFK"})


# ---- tổng quát hóa sau tập giữ lại: chiều thông tin ngoài phạm vi mẫu thì hỏi LLM ----
@pytest.mark.parametrize("cau", [
    "Vào cuối tuần, hãng nào đúng giờ nhất?", "Điểm đến nào ít bị trễ nhất?", "Số chuyến bay của từng hãng là bao nhiêu?",
    "Chuyến bay vào thứ Sáu có hay bị hủy không?", "Ở LGA, gió mạnh có đi kèm tỷ lệ trễ cất cánh cao hơn không?",
    "Hãng nào đúng giờ nhất?",
])
def test_cau_ngoai_pham_vi_mau_duoc_dua_cho_llm(cau):
    assert dinh_tuyen_theo_luat(cau, DM)[0] is None


def test_khong_co_llm_thi_van_co_cau_tra_loi_mac_dinh():
    assert kq("Hãng nào đúng giờ nhất?").hoi_lai                      # T3 thiếu sân bay: hỏi lại
    assert kq("Điểm đến nào ít bị trễ nhất?").intent == "T5"         # không có LLM: dùng T5 (giới hạn đã biết)


def test_t3_thieu_san_bay_hoi_llm_truoc():
    llm = LLMGia('{"intent": "T3", "params": {}, "ly_do": "so sánh hãng"}')
    q = dinh_tuyen("Hãng nào đúng giờ nhất?", DM2, llm=llm)
    assert llm.so_lan == 1 and q.intent == "T3" and q.hoi_lai  # thiếu sân bay: hỏi lại


@pytest.mark.parametrize("cau", ["Cho tôi số điện thoại của hãng Delta", "Hãng AA hiện có bao nhiêu máy bay đang hoạt động?",
                                 "Địa chỉ email của hãng United"])
def test_hoi_thong_tin_lien_he_hoac_khong_co_trong_du_lieu_bi_tu_choi(cau):
    q, _ = dinh_tuyen_theo_luat(cau, DM)
    assert q is not None and q.intent == "ngoai_pham_vi"


# ---- T9 theo luật cho câu "thứ nào trong tuần ...?" (không cần gọi LLM) ----
def _spec(cau):
    q, _ = dinh_tuyen_theo_luat(cau, DM)
    return q and (q.intent, q.nguon, q.params["spec"])






# ---- Gemini chọn mẫu nhưng thiếu tham số: hỏi lại ----
def test_llm_chon_t3_thieu_san_bay_thi_hoi_lai():
    q = dinh_tuyen("Bạn khỏe không?", DM, llm=LLMGia('{"intent": "T3", "params": {}, "ly_do": "so sánh hãng"}'))
    assert q.intent == "T3" and q.hoi_lai and "sân bay nào" in q.thong_bao and q.nguon == "llm"




def test_thu_trong_tuan_bi_tu_choi_bang_luat_khong_goi_llm():
    llm = LLMGia('{"intent": "T1", "params": {}}')
    q = dinh_tuyen("Thứ nào trong tuần có độ trễ trung bình cao nhất?", DM2, llm=llm)
    assert q.intent == "ngoai_pham_vi" and llm.so_lan == 0 and "dashboard" in q.thong_bao


def test_prompt_dinh_tuyen_khong_con_t9():
    from ai.answer import doc_prompt
    p = doc_prompt("dinh_tuyen")
    assert "T9" not in p and "spec" not in p and '"T10"' in p


@pytest.mark.parametrize("cau", ["Vào buổi nào ở EWR chuyến bay hay trễ nhất?", "Lúc nào trong ngày bay hay bị hủy nhất?"])
def test_buoi_nao_la_cau_hoi_theo_gio(cau):
    assert dinh_tuyen(cau, DM2).intent == "T4"
