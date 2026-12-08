"""Giao diện Streamlit: khung chat + hai nút bấm sẵn. Chạy: .venv/bin/streamlit run ai/app.py

Nguyên tắc hiển thị: mọi số lấy từ semantic model Power BI bằng DAX; AI chỉ diễn đạt; dưới mỗi câu trả lời là bằng chứng
kiểm chứng (từng con số khớp fact nào, facts đã dùng, DAX đã chạy, bộ định tuyến chọn gì).
Khi xử lý, các BƯỚC THẬT hiện dần (hiểu câu hỏi, truy vấn, AI viết, kiểm chứng) kèm thời gian đo được.
Hiệu ứng gõ chữ chỉ là hiển thị trên câu trả lời đã hoàn chỉnh và đã kiểm chứng.
"""
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # để chạy được bằng `streamlit run ai/app.py`

from ai import verify  # noqa: E402
from ai.config import nap_cau_hinh  # noqa: E402
from ai.dax_templates import danh_muc_dax, nguong_powerbi  # noqa: E402
from ai.facts import hien_thi, so_kieu_viet  # noqa: E402
from ai.llm import LLM  # noqa: E402
from ai.powerbi import PowerBI  # noqa: E402
from ai.pipeline import CAU_HOI_NUT, xu_ly  # noqa: E402
from ai.router import INTENT_MAU  # noqa: E402
from ai.templates import MO_TA_MAU  # noqa: E402

NHAN_VN = {
    verify.KHOP: "khớp", verify.KHOP_LAM_TRON: "khớp (làm tròn)", verify.NGU_CANH: "ngữ cảnh",
    verify.DAN_SAI_NGUON: "DẪN SAI NGUỒN", verify.SAI: "SAI", verify.KHONG_CO: "KHÔNG CÓ TRONG FACTS",
}
NHAN_BUOC = {
    "dinh_tuyen": "Hiểu câu hỏi", "truy_van": "Truy vấn dữ liệu và tính chỉ số",
    "viet": "AI viết câu trả lời", "kiem_chung": "Kiểm chứng câu trả lời",
}
CAU_HOI_MAU = [
    "Hãng nào đúng giờ nhất và kém nhất ở JFK?", "Tỷ lệ đúng giờ theo từng giờ trong ngày?",
    "Trời mưa có đi kèm tỷ lệ trễ cất cánh cao hơn không?", "Top 5 điểm đến có tỷ lệ trễ cao nhất",
    "Các ngày trong năm được chia thành những nhóm nào?", "Mô hình phân loại chuyến trễ tốt đến đâu?",
]

st.set_page_config(page_title="Phân tích chuyến bay NYC 2013", page_icon=":material/flight:", layout="wide")


def khoi_tao():
    """Mỗi phiên có kết nối Power BI riêng: đọc semantic model qua executeQueries, cần `az login`."""
    if "ctx" not in st.session_state:
        cfg = nap_cau_hinh()
        pbi = PowerBI(cfg)
        st.session_state.ctx = {"cfg": cfg, "pbi": pbi, "ng": nguong_powerbi(), "dm": danh_muc_dax(pbi), "llm": LLM(cfg)}
        st.session_state.lich_su = []
        st.session_state.ngu_canh = None
    return st.session_state.ctx


def chu_chay(van_ban: str):
    """Hiệu ứng gõ chữ trên câu trả lời đã hoàn chỉnh (không phải Gemini đang sinh từng chữ)."""
    for tu in van_ban.split(" "):
        yield tu + " "
        time.sleep(0.015)


def bang_facts(facts):
    return [{"id": f["id"], "loại": {"insight": "nhận xét do code tính", "context": "ngữ cảnh"}.get(f.get("kind"), "số liệu"),
             "tên": f["label"], "giá trị hiển thị": hien_thi(f), "mẫu số": so_kieu_viet(f["denominator"], 0) if f.get("denominator") else "",
             "định nghĩa": f.get("definition", ""), "điều kiện bắt buộc nhắc lại": f.get("caveat") or ""} for f in facts]


def ve_cac_buoc(kq):
    if kq.buoc:
        with st.expander(f"Các bước đã chạy · {kq.giay_tong():.1f} giây", type="compact"):
            for ten, giay, mo_ta in kq.buoc:
                bieu_tuong = ":material/error:" if mo_ta.startswith("lỗi") else ":material/check_circle:"
                st.caption(f"{bieu_tuong} {NHAN_BUOC.get(ten, ten)} · {giay:.2f} giây" + (f" · {mo_ta}" if mo_ta else ""))


def ve_ket_qua(kq, *, hieu_ung: bool = False):
    cau = kq.cau_tra_loi
    if kq.loi:
        if "KhongCoTrongCache" in kq.loi:
            st.error("Chưa có câu trả lời đã lưu cho câu hỏi này. Tắt “Chỉ dùng câu trả lời đã lưu” ở thanh bên để hỏi mới.")
        elif "LoiDinhDang" in kq.loi:
            st.error("AI trả về nội dung sai định dạng nên chưa hiển thị được. Bạn thử hỏi lại hoặc diễn đạt câu hỏi khác đi.")
        elif "LoiPowerBI" in kq.loi:
            st.error("Không lấy được số liệu từ Power BI nên chưa trả lời được. Thường do token hết hạn: chạy `az login` trong terminal "
                     "rồi hỏi lại. Chi tiết lỗi ở bên dưới.")
        else:
            st.error("Gemini đang không phản hồi hoặc đã hết lượt nên chưa viết được câu trả lời. Bạn thử lại sau ít phút, "
                     "hoặc bật “Chỉ dùng câu trả lời đã lưu” ở thanh bên để xem các câu đã hỏi trước đó.")
        with st.expander("Chi tiết lỗi kỹ thuật"):
            st.code(kq.loi, language=None)
        if kq.facts:
            st.caption("Các số liệu do code tính vẫn có ở phần 'Facts đã dùng' bên dưới.")
    elif cau and cau["type"] == "refusal":
        st.info(cau["refusal_reason"])
    elif cau:
        kt = kq.kiem_tra
        for c, k in zip(cau["sentences"], kt.cac_cau):
            dong = f"{':material/warning:' if k.co_van_de else ':material/check_circle:'} {c['text']}"
            if hieu_ung:
                st.write_stream(chu_chay(dong))
            else:
                st.markdown(dong)
            if c["fact_ids"]:
                st.caption("Dựa trên: " + ", ".join(c["fact_ids"]))
        t = kt.thong_ke()
        tong_so = t[verify.KHOP] + t[verify.KHOP_LAM_TRON] + t[verify.DAN_SAI_NGUON] + t[verify.SAI] + t[verify.KHONG_CO]
        if kt.dat:
            st.success(f"{t[verify.KHOP] + t[verify.KHOP_LAM_TRON]}/{tong_so} con số khớp facts; không có từ chỉ nguyên nhân, "
                       "không có so sánh thiếu căn cứ, không có thực thể lạ, đủ điều kiện bắt buộc.", title="Đã kiểm tra số liệu và ngôn từ")
            st.caption("Hệ thống kiểm số, thực thể, từ chỉ nguyên nhân và so sánh; không kiểm ý nghĩa của cả câu.")
        else:
            van_de = []
            if t[verify.SAI] + t[verify.KHONG_CO] + t[verify.DAN_SAI_NGUON]:
                van_de.append(f"{t[verify.SAI] + t[verify.KHONG_CO] + t[verify.DAN_SAI_NGUON]} con số không khớp facts")
            if t["cau_nguyen_nhan"]:
                van_de.append(f"{t['cau_nguyen_nhan']} câu dùng từ chỉ nguyên nhân")
            if t["so_sanh_khong_can_cu"]:
                van_de.append(f"{t['so_sanh_khong_can_cu']} câu dùng so sánh mạnh mà không dẫn nhận xét do code tính")
            if t["thuc_the_la"]:
                van_de.append(f"{t['thuc_the_la']} thực thể không có trong facts")
            if t["thieu_caveat"]:
                van_de.append("thiếu điều kiện bắt buộc nhắc lại: " + ", ".join(kt.thieu_caveat))
            st.warning("; ".join(van_de or ["cấu trúc câu trả lời chưa đạt"]), title="Cần kiểm tra lại câu trả lời")
        with st.expander("Kiểm chứng từng con số"):
            dong_so = [{"câu": i + 1, "số trong câu": s.van_ban, "kết quả": NHAN_VN[s.nhan], "khớp fact": s.fact_id or ""}
                       for i, k in enumerate(kt.cac_cau) for s in k.cac_so]
            if dong_so:
                st.dataframe(dong_so, hide_index=True, alt="Bảng kiểm chứng từng con số trong câu trả lời")
            else:
                st.caption("Câu trả lời không có con số.")
            st.caption("Giới hạn: hệ thống kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu.")
    if kq.mau and kq.mau.nguon_so_lieu:
        n = kq.mau.nguon_so_lieu
        st.caption(f"Nguồn số liệu: semantic model Power BI (dataset {n['dataset_id']}), truy vấn lúc {n['thoi_diem_utc']} (UTC). "
                   "Đây là bản Import (snapshot) do TV3 publish, không tự cập nhật theo kho dữ liệu." + (" " + n["ghi_chu"] if n.get("ghi_chu") else ""))
    if kq.facts:
        with st.expander(f"Facts đã dùng ({len(kq.facts)}): số do code tính, AI chỉ được dùng các số này"):
            st.dataframe(bang_facts(kq.facts), hide_index=True, alt="Bảng các facts đã đưa cho AI")
    if kq.sql:
        with st.expander("DAX đã chạy (chỉ đọc)"):
            for s in kq.sql:
                st.code(s, language=None)
    qd = kq.quyet_dinh
    with st.expander("Bộ định tuyến và LLM"):
        st.write({"intent": qd.intent, "tham số": qd.params, "nguồn": qd.nguon, "lý do": qd.ly_do,
                  "nguồn ngưỡng": kq.mau.nguon_nguong if kq.mau else None})
        if kq.kq_llm:
            st.write({"model": kq.kq_llm.model, "lấy từ bộ nhớ đệm": kq.kq_llm.tu_cache, "token": kq.kq_llm.su_dung})


def ve_tin_nhan(kq):
    with st.chat_message("user"):
        st.write(kq.cau_hoi)
    with st.chat_message("assistant"):
        ve_cac_buoc(kq)
        ve_ket_qua(kq)


def xu_ly_va_hien(ctx, cau_hoi, nut, replay, hieu_ung):
    """Chạy một yêu cầu và hiển thị TIẾN TRÌNH THẬT: mỗi bước hiện khi nó bắt đầu và cập nhật khi xong."""
    with st.chat_message("user"):
        st.write(cau_hoi)
    with st.chat_message("assistant"):
        buoc = {}
        with st.status(":shimmer[Đang phân tích]", type="compact") as tong:
            def ghi_buoc(ten, trang_thai, mo_ta, giay):
                if trang_thai == "bat_dau":
                    buoc[ten] = st.status(NHAN_BUOC[ten], type="step", state="running")
                elif trang_thai == "thu_lai":
                    buoc[ten].update(label=f"{NHAN_BUOC[ten]} · {mo_ta}", state="running")
                else:
                    nhan = f"{NHAN_BUOC[ten]} · {giay:.1f} giây" + (f" · {mo_ta}" if mo_ta else "")
                    buoc[ten].update(label=nhan, state="complete" if trang_thai == "xong" else "error")

            kq = xu_ly(cau_hoi, pbi=ctx["pbi"], llm=ctx["llm"], nguong=ctx["ng"], dm=ctx["dm"], nut=nut, replay_only=replay,
                       ngu_canh=st.session_state.ngu_canh, ghi_buoc=ghi_buoc)
            tong.update(label=f"Đã xử lý trong {kq.giay_tong():.1f} giây", state="error" if kq.loi else "complete")
        ve_ket_qua(kq, hieu_ung=hieu_ung)
    st.session_state.lich_su = (st.session_state.lich_su + [kq])[-20:]
    qd = kq.quyet_dinh
    if qd.intent in INTENT_MAU:  # nhớ chủ đề để hiểu câu hỏi tiếp nối ("còn LGA thì sao?")
        st.session_state.ngu_canh = qd


def main():
    try:
        ctx = khoi_tao()
    except Exception as e:  # noqa: BLE001
        st.error(f"Không khởi tạo được: {e}")
        st.stop()
    hieu_ung = True  # chữ luôn hiện dần (chỉ là hiệu ứng hiển thị trên câu đã kiểm chứng)

    with st.sidebar:
        st.header("Bạn có thể hỏi gì?")
        for m in MO_TA_MAU.values():
            st.markdown(f"- {m}")
        st.caption("Bạn có thể hỏi nối tiếp, ví dụ: “Còn LGA thì sao?”. Hệ thống chỉ có dữ liệu năm 2013 và không dự đoán tương lai.")
        st.divider()
        replay = st.checkbox("Chỉ dùng câu trả lời đã lưu (không gọi Gemini)", value=False,
                             help="Dùng khi demo hoặc khi hết lượt gọi trong ngày: chỉ những câu đã hỏi trước đó mới có kết quả.")
        if st.button("Xóa cuộc trò chuyện", help="Xóa các câu hỏi và câu trả lời đang hiện, đồng thời để hệ thống quên câu trước "
                     "(câu nối tiếp như “Còn LGA thì sao?” sẽ không còn hiểu theo câu trước)."):
            st.session_state.lich_su = []
            st.session_state.ngu_canh = None

    st.title("Phân tích chuyến bay New York 2013")
    st.caption("Mọi con số lấy từ mô hình Power BI; AI chỉ diễn đạt; mỗi câu trả lời được kiểm tra tự động.")

    nut = None
    c1, c2 = st.columns(2)
    if c1.button(":material/summarize: Tóm tắt KPI", width="stretch"):
        nut = "tom_tat"
    if c2.button(":material/search_insights: Giải thích ngày bất thường", width="stretch"):
        nut = "giai_thich"

    # Thứ tự quan trọng: vẽ lịch sử TRƯỚC, st.chat_input SAU CÙNG thì ô nhập mới được ghim ở đáy trang
    # (gọi chat_input trước khi vẽ lịch sử làm ô nhập nổi giữa trang và bị nội dung mới che).
    goi_y_cho = st.empty()
    goi_y = None
    if not st.session_state.lich_su:
        goi_y = goi_y_cho.pills("Thử hỏi:", CAU_HOI_MAU, label_visibility="collapsed", key="goi_y")
    for kq in st.session_state.lich_su:
        ve_tin_nhan(kq)
    # Câu trả lời MỚI cũng phải vẽ trước ô nhập: dành sẵn một khung nằm trước chat_input rồi vẽ vào đó,
    # nếu vẽ sau thì ô nhập không còn là phần tử cuối trang và nổi giữa trang.
    khung_moi = st.container()
    cau_hoi = st.chat_input("Hỏi về chuyến bay (ví dụ: Hãng nào đúng giờ nhất ở JFK?)", submit_mode="disable") or goi_y

    if nut or cau_hoi:
        goi_y_cho.empty()
        with khung_moi:
            xu_ly_va_hien(ctx, CAU_HOI_NUT[nut] if nut else cau_hoi, nut, replay, hieu_ung)

main()
