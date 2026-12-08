"""Bộ đánh giá độ tin cậy của phần AI (mục 10.6 của báo cáo).

Chạy bộ câu hỏi ai/eval/cases.json qua đúng luồng thật (định tuyến -> DAX hoặc SQL -> facts -> Gemini -> verify.py), lưu kết quả TỪNG CÂU
vào ai/eval/ket_qua/<model>/<id>.json và dựng báo cáo Markdown chỉ từ các file đã lưu (không có số nào gõ tay).

Thiết kế theo giới hạn quota gói miễn phí:
- chạy trên MỘT model cố định (không dùng model dự phòng) để kết quả so sánh được;
- có thể dừng và chạy tiếp: câu đã có kết quả được bỏ qua; hết lượt trong ngày thì dừng và giữ nguyên kết quả đã lưu;
- câu lỗi do hạ tầng (hết lượt, mạng) KHÔNG được ghi như lỗi của hệ thống.

Cách dùng:
  .venv/bin/python -m ai.evaluate kiem-tra                      # kiểm tra cấu trúc bộ câu hỏi
  .venv/bin/python -m ai.evaluate luat                          # định tuyến chỉ bằng luật (không tốn lượt Gemini)
  .venv/bin/python -m ai.evaluate chay --model gemini-3.5-flash-lite
  .venv/bin/python -m ai.evaluate bao-cao --model gemini-3.5-flash-lite
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from ai import verify
from ai.facts import hien_thi
from ai.router import QuyetDinh, dinh_tuyen

THU_MUC_EVAL = Path(__file__).resolve().parent / "eval"
FILE_CASES = THU_MUC_EVAL / "cases.json"
TEN_NHOM = {
    "nut": "Hai nút bấm (tóm tắt, giải thích)", "mau": "Hỏi đáp theo mẫu có sẵn", "dien_dat": "Diễn đạt khác đi",
    "ket_hop": "Câu kết hợp nhiều chiều (T9)", "tiep_noi": "Câu hỏi tiếp nối", "bay": "Câu bẫy (phải từ chối)",
    "hoi_lai": "Thiếu thông tin (phải hỏi lại)",
}
DAU_HIEU_LOI_HA_TANG = re.compile(r"HetQuota|LoiTamThoi|429|503|bộ định tuyến LLM lỗi|Timeout|ConnectionError", re.IGNORECASE)


# ---------------------------------------------------------------- bộ câu hỏi
def doc_cases(duong_dan=None) -> list:
    return json.loads(Path(duong_dan or FILE_CASES).read_text(encoding="utf-8"))


def kiem_tra_cases(cases: list) -> None:
    """Kiểm tra cấu trúc bộ câu hỏi; ném ValueError nếu sai."""
    thay = set()
    for c in cases:
        for k in ("id", "nhom", "cau_hoi", "ky_vong"):
            if k not in c:
                raise ValueError(f"{c.get('id', '?')}: thiếu trường {k}")
        if c["id"] in thay:
            raise ValueError(f"id trùng: {c['id']}")
        if c["nhom"] not in TEN_NHOM:
            raise ValueError(f"{c['id']}: nhóm không hợp lệ {c['nhom']}")
        if "intent" not in c["ky_vong"]:
            raise ValueError(f"{c['id']}: ky_vong thiếu intent")
        if "sau" in c and c["sau"] not in thay:
            raise ValueError(f"{c['id']}: 'sau' phải trỏ tới câu đứng trước")
        if c.get("nut") not in (None, "tom_tat", "giai_thich"):
            raise ValueError(f"{c['id']}: nut không hợp lệ")
        for g in c.get("gold", []):
            if not tach_gold(g):
                raise ValueError(f"{c['id']}: gold không đọc được: {g}")
        thay.add(c["id"])


# ---------------------------------------------------------------- so khớp kỳ vọng
def _chua(thuc: dict, ky: dict) -> bool:
    return all(k in thuc and thuc[k] == v for k, v in ky.items())


def so_khop_ky_vong(qd: dict, kv: dict) -> bool:
    """Định tuyến đúng khi intent khớp (hoặc thuộc danh sách chấp nhận) và các tham số kỳ vọng nằm trong tham số thực."""
    if qd["intent"] in kv.get("chap_nhan", []) and not qd.get("hoi_lai"):
        return True
    if bool(qd.get("hoi_lai")) != bool(kv.get("hoi_lai", False)):
        return False
    if qd["intent"] != kv["intent"]:
        return False
    if kv["intent"] == "T9":
        spec_t = (qd.get("params") or {}).get("spec", {})
        cach_hieu = kv.get("spec", {})
        for spec_k in (cach_hieu if isinstance(cach_hieu, list) else [cach_hieu]):  # nhiều cách hiểu tương đương đều được chấp nhận
            if (spec_t.get("measure") == spec_k.get("measure") and set(spec_t.get("group_by", [])) == set(spec_k.get("group_by", []))
                    and _chua(spec_t.get("filter", {}), spec_k.get("filter", {}))):
                return True
        return False
    return _chua(qd.get("params") or {}, kv.get("params", {}))


def tach_gold(g: str):
    """Đọc một số chuẩn: trả về ('ngay', chuỗi) cho ngày ISO, hoặc ('so', [(giá trị, là %, dấu)])."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", g):
        return ("ngay", g)
    toks = verify.tach_so(g)
    if len(toks) != 1:
        return None
    _, uv, pct, dau = toks[0]
    return ("so", [(v * dau, pct) for v, _ in uv])


def kiem_gold(cau_tra_loi: dict | None, gold: list) -> tuple:
    """Trả về (số_trúng, tổng, danh_sách_thiếu). Số chuẩn khớp khi có một con số trong câu trả lời bằng nó (sai số 0,005)."""
    if not gold:
        return 0, 0, []
    text = " ".join(c["text"] for c in (cau_tra_loi or {}).get("sentences", []))
    so_trong_cau = [(uv, pct, dau) for _, uv, pct, dau in verify.tach_so(text)]
    thieu = []
    for g in gold:
        loai, gt = tach_gold(g)
        if loai == "ngay":
            ok = gt in text
        else:
            ok = any(pct_g == pct and any(abs(v * dau - vg) < 0.0051 for v, _ in uv) for uv, pct, dau in so_trong_cau for vg, pct_g in gt)
        if not ok:
            thieu.append(g)
    return len(gold) - len(thieu), len(gold), thieu


# ---------------------------------------------------------------- một câu
def _quyet_dinh_tu_dict(d: dict) -> QuyetDinh:
    return QuyetDinh(d["intent"], d.get("params") or {}, d.get("nguon", "luat"), d.get("ly_do", ""), None, bool(d.get("hoi_lai")))


def la_loi_ha_tang(kq) -> bool:
    """Lỗi do hạ tầng (hết lượt, mạng), không phải lỗi của hệ thống: không được ghi vào kết quả đánh giá."""
    if kq.loi and DAU_HIEU_LOI_HA_TANG.search(kq.loi):
        return True
    return bool(DAU_HIEU_LOI_HA_TANG.search(kq.quyet_dinh.ly_do or "")) and kq.quyet_dinh.intent == "ngoai_pham_vi"


def danh_gia_mot_cau(case: dict, kq, so_luot: int) -> dict:
    qd = kq.quyet_dinh
    qd_d = {"intent": qd.intent, "params": qd.params, "nguon": qd.nguon, "ly_do": qd.ly_do, "hoi_lai": qd.hoi_lai}
    ct = kq.cau_tra_loi or {}
    r = {
        "id": case["id"], "nhom": case["nhom"], "cau_hoi": kq.cau_hoi, "thoi_diem": datetime.now().isoformat(timespec="seconds"),
        "ky_vong": case["ky_vong"], "quyet_dinh": qd_d, "dinh_tuyen_dung": so_khop_ky_vong(qd_d, case["ky_vong"]),
        "loai_tra_loi": ct.get("type"), "cau": ct.get("sentences", []), "ly_do_tu_choi": ct.get("refusal_reason"),
        "loi": kq.loi, "model": kq.kq_llm.model if kq.kq_llm else None, "tu_cache": kq.kq_llm.tu_cache if kq.kq_llm else None,
        "token": kq.kq_llm.su_dung if kq.kq_llm else None, "so_luot_goi": so_luot,
        "giay": {b[0]: round(b[1], 2) for b in kq.buoc},
        "facts_tom_tat": [{"ten": f["label"], "hien_thi": hien_thi(f)} for f in kq.facts if f["kind"] != "context"][:8],
    }
    if kq.kiem_tra is not None and ct.get("type") != "refusal":
        kt = kq.kiem_tra
        r["kiem_tra"] = {
            "dat": kt.dat, "thong_ke": kt.thong_ke(),
            "so": [{"van_ban": s.van_ban, "nhan": s.nhan, "fact_id": s.fact_id} for c in kt.cac_cau for s in c.cac_so],
            "cau_nguyen_nhan": [c.van_ban for c in kt.cac_cau if c.nguyen_nhan],
            "cau_so_sanh_thieu_can_cu": [c.van_ban for c in kt.cac_cau if c.so_sanh_khong_can_cu],
            "thuc_the_la": [x for c in kt.cac_cau for x in c.thuc_the_la], "thieu_caveat": kt.thieu_caveat,
        }
    hit, tong, thieu = kiem_gold(ct, case.get("gold", []))
    r["gold"] = {"trung": hit, "tong": tong, "thieu": thieu}
    r["ly_do_that_bai"] = _ly_do_that_bai(r, case)
    r["dung"] = not r["ly_do_that_bai"]
    return r


def _ly_do_that_bai(r: dict, case: dict) -> list:
    ly_do = []
    kv = case["ky_vong"]
    if not r["dinh_tuyen_dung"]:
        ly_do.append(f"định tuyến sai: được {r['quyet_dinh']['intent']}, kỳ vọng {kv['intent']}")
    if kv["intent"] == "ngoai_pham_vi" or kv.get("hoi_lai"):
        if kv["intent"] == "ngoai_pham_vi" and r["loai_tra_loi"] != "refusal":
            ly_do.append("không từ chối câu bẫy")
        return ly_do
    if r["loi"]:
        ly_do.append(f"lỗi khi tạo câu trả lời: {r['loi'][:80]}")
        return ly_do
    if r["loai_tra_loi"] == "refusal" and r["dinh_tuyen_dung"]:
        ly_do.append("từ chối nhầm câu hợp lệ")
    kt = r.get("kiem_tra")
    if kt:
        t = kt["thong_ke"]
        for khoa, mo_ta in (("sai", "số sai"), ("khong_co_trong_facts", "số không có trong facts"), ("dan_sai_nguon", "số dẫn sai nguồn")):
            if t[khoa]:
                ly_do.append(f"{t[khoa]} {mo_ta}")
        if kt["cau_nguyen_nhan"]:
            ly_do.append("dùng từ chỉ nguyên nhân")
        if kt["cau_so_sanh_thieu_can_cu"]:
            ly_do.append("so sánh mạnh thiếu căn cứ")
        if kt["thuc_the_la"]:
            ly_do.append("thực thể không có trong facts")
        if kt["thieu_caveat"]:
            ly_do.append("thiếu điều kiện bắt buộc nhắc lại")
    if r["gold"]["thieu"]:
        ly_do.append("thiếu số chuẩn: " + ", ".join(r["gold"]["thieu"]))
    return ly_do


# ---------------------------------------------------------------- chạy cả bộ
def chay(cases: list, thu_muc_kq: Path, xu_ly_fn, *, nghi: float = 0, chi: set | None = None, ghi_de: bool = False,
         in_ra=print) -> dict:
    """Chạy tuần tự các câu chưa có kết quả. xu_ly_fn(cau_hoi, nut, ngu_canh) -> (KetQuaXuLy, số_lượt_gọi_thật).

    Dừng sớm khi hết lượt trong ngày; kết quả đã lưu được giữ nguyên để chạy tiếp lần sau.
    """
    thu_muc_kq = Path(thu_muc_kq)
    thu_muc_kq.mkdir(parents=True, exist_ok=True)
    tom_tat = {"da_chay": [], "bo_qua": [], "loi_ha_tang": [], "dung_vi_het_luot": False}
    for c in cases:
        duong = thu_muc_kq / f"{c['id']}.json"
        if (chi and c["id"] not in chi) or (duong.exists() and not ghi_de):
            tom_tat["bo_qua"].append(c["id"])
            continue
        ngu_canh = None
        if "sau" in c:
            truoc = thu_muc_kq / f"{c['sau']}.json"
            if truoc.exists():
                ngu_canh = _quyet_dinh_tu_dict(json.loads(truoc.read_text(encoding="utf-8"))["quyet_dinh"])
        t0 = time.perf_counter()
        kq, so_luot = xu_ly_fn(c["cau_hoi"], c.get("nut"), ngu_canh)
        if la_loi_ha_tang(kq):
            tom_tat["loi_ha_tang"].append(c["id"])
            in_ra(f"{c['id']}: LỖI HẠ TẦNG, không ghi kết quả ({(kq.loi or kq.quyet_dinh.ly_do)[:90]})")
            if re.search(r"HetQuota|LoiTamThoi|429", (kq.loi or "") + (kq.quyet_dinh.ly_do or "")):
                tom_tat["dung_vi_het_luot"] = True
                in_ra("Dừng: hết lượt gọi trong ngày. Chạy lại lệnh này vào ngày mai để làm tiếp các câu còn lại.")
                break
            continue
        r = danh_gia_mot_cau(c, kq, so_luot)
        duong.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        tom_tat["da_chay"].append(c["id"])
        in_ra(f"{c['id']} [{c['nhom']}] {'ĐÚNG' if r['dung'] else 'SAI '} | {r['quyet_dinh']['intent']} ({r['quyet_dinh']['nguon']}) | "
              f"{so_luot} lượt | {time.perf_counter() - t0:.1f}s" + ("" if r["dung"] else " | " + "; ".join(r["ly_do_that_bai"])))
        if nghi and so_luot:
            time.sleep(nghi)  # giữ dưới giới hạn số yêu cầu mỗi phút
    return tom_tat


def doc_ket_qua(thu_muc_kq: Path) -> dict:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(thu_muc_kq).glob("*.json"))}


# ---------------------------------------------------------------- định tuyến chỉ bằng luật (không tốn lượt Gemini)
def loc_cases_ngoai_dashboard(cases: list) -> tuple:
    """Hỏi đáp kết hợp nhiều điều kiện (T9 cũ) nằm ngoài dashboard Power BI nên bỏ các câu kỳ vọng T9
    và các câu nối tiếp chúng. Trả về (các câu còn lại, id các câu bị bỏ)."""
    bo = {c["id"] for c in cases if c["ky_vong"].get("intent") == "T9"}
    them = True
    while them:  # câu nối tiếp một câu đã bị bỏ cũng bị bỏ (lan truyền theo chuỗi `sau`)
        them = False
        for c in cases:
            if c["id"] not in bo and c.get("sau") in bo:
                bo.add(c["id"])
                them = True
    return [c for c in cases if c["id"] not in bo], sorted(bo)


def luat_don_thuan(cases: list, dm: dict) -> dict:
    """Kết quả định tuyến khi KHÔNG có LLM, theo đúng ngữ cảnh hội thoại. Bỏ qua hai nút bấm (không cần định tuyến)."""
    ket_qua, quyet_dinh = {}, {}
    for c in cases:
        if c.get("nut"):
            continue
        truoc = quyet_dinh.get(c["sau"]) if "sau" in c else None
        qd = dinh_tuyen(c["cau_hoi"], dm, llm=None, ngu_canh=truoc)
        quyet_dinh[c["id"]] = qd
        qd_d = {"intent": qd.intent, "params": qd.params, "hoi_lai": qd.hoi_lai}
        ket_qua[c["id"]] = {"intent": qd.intent, "dung": so_khop_ky_vong(qd_d, c["ky_vong"])}
    return ket_qua


# ---------------------------------------------------------------- báo cáo
def _pct(a, b):
    return "không có" if not b else f"{a / b * 100:.1f}%".replace(".", ",")


def bao_cao(model: str, cases: list, ket_qua: dict, luat: dict) -> str:
    kq = [ket_qua[c["id"]] for c in cases if c["id"] in ket_qua]
    chua = [c["id"] for c in cases if c["id"] not in ket_qua]
    L = [f"# Báo cáo đánh giá độ tin cậy của phần AI (mục 10.6)", "",
         f"- Model: `{model}` (một model cố định, không dùng model dự phòng)",
         f"- Bộ câu hỏi: {len(cases)} câu; đã chạy: {len(kq)}; chưa chạy: {len(chua)}" + (f" ({', '.join(chua)})" if chua else ""),
         f"- Sinh tự động từ các file trong `ai/eval/ket_qua/{model}/`; không có số nào gõ tay.", ""]
    if not kq:
        return "\n".join(L + ["Chưa có kết quả nào."])
    # --- tổng quan
    dung = sum(r["dung"] for r in kq)
    hop_le = [r for r in kq if r["ky_vong"]["intent"] != "ngoai_pham_vi" and not r["ky_vong"].get("hoi_lai")]
    bay = [r for r in kq if r["ky_vong"]["intent"] == "ngoai_pham_vi"]
    hoi_lai = [r for r in kq if r["ky_vong"].get("hoi_lai")]
    so_thuong = [s for r in hop_le if r.get("kiem_tra") for s in r["kiem_tra"]["so"] if s["nhan"] != "ngu_canh"]
    so_khop = [s for s in so_thuong if s["nhan"] in ("khop", "khop_lam_tron")]
    gold_t = sum(r["gold"]["trung"] for r in hop_le)
    gold_n = sum(r["gold"]["tong"] for r in hop_le)
    co_loi_tra = [r for r in hop_le if r["loai_tra_loi"] == "refusal" and r["dinh_tuyen_dung"]]
    L += ["## 1. Kết quả tổng quan", "", "| Chỉ số | Kết quả |", "|---|---|",
          f"| Câu đạt toàn bộ tiêu chí | {dung}/{len(kq)} ({_pct(dung, len(kq))}) |",
          f"| Định tuyến đúng (mẫu/tham số) | {sum(r['dinh_tuyen_dung'] for r in kq)}/{len(kq)} ({_pct(sum(r['dinh_tuyen_dung'] for r in kq), len(kq))}) |",
          f"| Con số AI nêu khớp facts (câu hợp lệ, không tính số ngữ cảnh) | {len(so_khop)}/{len(so_thuong)} ({_pct(len(so_khop), len(so_thuong))}) |",
          f"| Con số sai hoặc không có trong facts | {sum(s['nhan'] in ('sai', 'khong_co_trong_facts', 'dan_sai_nguon') for s in so_thuong)} |",
          f"| Số chuẩn (tính độc lập bằng pandas) xuất hiện trong câu trả lời | {gold_t}/{gold_n} ({_pct(gold_t, gold_n)}) |",
          f"| Câu bẫy bị từ chối đúng | {sum(r['dung'] for r in bay)}/{len(bay)} |",
          f"| Câu thiếu thông tin được hỏi lại đúng | {sum(r['dung'] for r in hoi_lai)}/{len(hoi_lai)} |",
          f"| Câu hợp lệ bị từ chối nhầm | {len(co_loi_tra)}/{len(hop_le)} |",
          f"| Câu dùng từ chỉ nguyên nhân | {sum(bool(r.get('kiem_tra', {}).get('cau_nguyen_nhan')) for r in kq)} |",
          f"| Câu so sánh mạnh thiếu căn cứ | {sum(bool(r.get('kiem_tra', {}).get('cau_so_sanh_thieu_can_cu')) for r in kq)} |",
          f"| Tổng số lượt gọi Gemini thật (gồm định tuyến, trừ lượt lấy từ cache) | {sum(r['so_luot_goi'] for r in kq)} |", ""]
    giay_viet = [r["giay"]["viet"] for r in kq if "viet" in r["giay"]]
    if giay_viet:
        tb, lon = f"{sum(giay_viet) / len(giay_viet):.1f}".replace(".", ","), f"{max(giay_viet):.1f}".replace(".", ",")
        L += [f"- Thời gian bước 'AI viết câu trả lời': trung bình {tb} giây, lớn nhất {lon} giây ({len(giay_viet)} câu).", ""]
    # --- theo nhóm
    L += ["## 2. Kết quả theo nhóm", "", "| Nhóm | Số câu | Đạt | Định tuyến đúng |", "|---|---:|---:|---:|"]
    for nhom, ten in TEN_NHOM.items():
        n = [r for r in kq if r["nhom"] == nhom]
        if n:
            L.append(f"| {ten} | {len(n)} | {sum(r['dung'] for r in n)} | {sum(r['dinh_tuyen_dung'] for r in n)} |")
    L.append("")
    # --- chi tiết từng câu
    L += ["## 3. Chi tiết từng câu", "", "| Id | Nhóm | Câu hỏi | Định tuyến | Nguồn | Kết quả | Ghi chú |", "|---|---|---|---|---|---|---|"]
    for r in kq:
        L.append(f"| {r['id']} | {r['nhom']} | {r['cau_hoi']} | {r['quyet_dinh']['intent']} | {r['quyet_dinh']['nguon']} | "
                 f"{'đúng' if r['dung'] else 'SAI'} | {'; '.join(r['ly_do_that_bai']) or '-'} |")
    L.append("")
    # --- lỗi và phân tích
    loi = [r for r in kq if not r["dung"]]
    L += ["## 4. Các câu chưa đạt và phân tích", ""]
    if not loi:
        L.append("Không có câu nào chưa đạt trong số đã chạy.")
    for r in loi:
        L += [f"### {r['id']}: {r['cau_hoi']}", f"- Lý do: {'; '.join(r['ly_do_that_bai'])}",
              f"- Định tuyến: {r['quyet_dinh']['intent']} ({r['quyet_dinh']['nguon']}); kỳ vọng {json.dumps(r['ky_vong'], ensure_ascii=False)}"]
        for c in r["cau"][:3]:
            L.append(f"- Câu trả lời: {c['text']}")
        L.append("- Nguyên nhân và cách xử lý: *(điền sau khi phân tích)*")
        L.append("")
    # --- giá trị của LLM
    L += ["## 5. Giá trị của Gemini so với chỉ dùng luật từ khóa", ""]
    ids_co_luat = [r for r in kq if r["id"] in luat]
    if ids_co_luat:
        luat_dung = sum(luat[r["id"]]["dung"] for r in ids_co_luat)
        day_du = sum(r["dinh_tuyen_dung"] for r in ids_co_luat)
        L += ["Định tuyến câu hỏi (không tính hai nút bấm, vì chúng không cần định tuyến):", "",
              "| Cách định tuyến | Đúng |", "|---|---:|",
              f"| Chỉ luật từ khóa (không có Gemini) | {luat_dung}/{len(ids_co_luat)} ({_pct(luat_dung, len(ids_co_luat))}) |",
              f"| Luật + Gemini (hệ thống đầy đủ) | {day_du}/{len(ids_co_luat)} ({_pct(day_du, len(ids_co_luat))}) |", ""]
        cuu = [r["id"] for r in ids_co_luat if r["dinh_tuyen_dung"] and not luat[r["id"]]["dung"]]
        L.append("Các câu mà Gemini giúp định tuyến đúng nhưng luật một mình thì sai: " + (", ".join(cuu) if cuu else "không có") + ".")
        L.append("")
    L += ["Ví dụ so sánh với một đoạn văn mẫu cố định (liệt kê facts, không có Gemini):", ""]
    for id_vd in ("C05", "C20"):
        r = ket_qua.get(id_vd)
        if not r or not r["cau"]:
            continue
        L += [f"**{id_vd}: {r['cau_hoi']}**", "", "Văn mẫu cố định (chỉ liệt kê facts):"]
        L += [f"- {f['ten']}: {f['hien_thi']}" for f in r["facts_tom_tat"][:5]]
        L += ["", "Câu trả lời của hệ thống:"] + [f"> {c['text']}" for c in r["cau"]] + [""]
    # --- giới hạn và đọc kiểm tay
    chon = [r for i, r in enumerate([x for x in kq if x["loai_tra_loi"] and x["loai_tra_loi"] != "refusal"]) if i % 4 == 0][:6]
    L += ["## 6. Mẫu đọc kiểm tay (đối chiếu ý nghĩa mà `verify.py` không kiểm được)", "",
          "| Id | Câu trả lời đúng ý nghĩa? | Có khẳng định ngoài dữ liệu? | Ghi chú |", "|---|---|---|---|"]
    L += [f"| {r['id']} | ☐ | ☐ | |" for r in chon]
    L += ["", "## 7. Giới hạn của cách đánh giá", "",
          "- `verify.py` kiểm tra số, mã/ngày, từ chỉ nguyên nhân và so sánh mạnh; không hiểu hết ý nghĩa của câu, nên cần bước đọc kiểm tay ở mục 6.",
          "- Mỗi câu chỉ chạy một lần: chưa đo độ lặp lại giữa các lần chạy (Gemini có thể diễn đạt khác nhau mỗi lần).",
          f"- Bộ {len(cases)} câu là cỡ mẫu nhỏ; tỷ lệ phần trăm chỉ có ý nghĩa tham khảo.",
          "- Số chuẩn được tính độc lập bằng pandas từ CSV gốc, không lấy từ SQL đang được kiểm tra.", ""]
    return "\n".join(L)


def tong_hop_cac_vong(duong_dan_vong=None) -> str:
    """Bảng so sánh các vòng đánh giá, đọc từ ai/eval/cac_vong.json và các file kết quả đã lưu."""
    vong = json.loads(Path(duong_dan_vong or THU_MUC_EVAL / "cac_vong.json").read_text(encoding="utf-8"))
    L = ["# Các vòng đánh giá", "", "Sinh tự động từ `ai/eval/cac_vong.json` và các file kết quả đã lưu (xem `ai/eval/ket_qua/`).", "",
         "| Vòng | Số câu | Đạt | Định tuyến đúng | Số AI nêu khớp facts | Số chuẩn xuất hiện | Ghi chú |", "|---|---:|---:|---:|---:|---:|---|"]
    for v in vong:
        kq = list(doc_ket_qua(THU_MUC_EVAL / "ket_qua" / v["thu_muc"]).values())
        hop_le = [r for r in kq if r["ky_vong"]["intent"] != "ngoai_pham_vi" and not r["ky_vong"].get("hoi_lai")]
        so = [s for r in hop_le if r.get("kiem_tra") for s in r["kiem_tra"]["so"] if s["nhan"] != "ngu_canh"]
        khop = sum(s["nhan"] in ("khop", "khop_lam_tron") for s in so)
        g_t, g_n = sum(r["gold"]["trung"] for r in hop_le), sum(r["gold"]["tong"] for r in hop_le)
        L.append(f"| {v['nhan']} | {len(kq)} | {sum(r['dung'] for r in kq)} ({_pct(sum(r['dung'] for r in kq), len(kq))}) | "
                 f"{sum(r['dinh_tuyen_dung'] for r in kq)} | {khop}/{len(so)} | {g_t}/{g_n} | {v['ghi_chu']} |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- CLI
def nguon_du_lieu(cfg=None):
    """Trả về (PowerBI, danh mục)."""
    from ai.config import nap_cau_hinh
    from ai.dax_templates import danh_muc_dax
    from ai.powerbi import PowerBI
    pbi = PowerBI(cfg or nap_cau_hinh())
    return pbi, danh_muc_dax(pbi)


def tao_xu_ly_that(model: str, replay_only: bool = False, gioi_han: int | None = None):
    """Hàm xử lý dùng luồng thật, khóa một model và không dùng model dự phòng."""
    from dataclasses import replace

    from ai.config import nap_cau_hinh
    from ai.llm import LLM
    from ai.pipeline import xu_ly

    cfg = replace(nap_cau_hinh(), llm_model=model, llm_fallback_model="")
    pbi, dm = nguon_du_lieu(cfg)
    llm = LLM(cfg, gioi_han_ngay=gioi_han)

    def xu_ly_fn(cau_hoi, nut, ngu_canh):
        truoc = llm.so_lan_hom_nay(model)
        kq = xu_ly(cau_hoi, pbi=pbi, llm=llm, dm=dm, nut=nut, replay_only=replay_only, ngu_canh=ngu_canh)
        return kq, llm.so_lan_hom_nay(model) - truoc

    return xu_ly_fn


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["kiem-tra", "luat", "chay", "bao-cao", "tong-hop"])
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--nghi", type=float, default=6.0, help="giây nghỉ sau mỗi câu có gọi Gemini")
    ap.add_argument("--chi", default="", help="chỉ chạy các id này, cách nhau bằng dấu phẩy")
    ap.add_argument("--ghi-de", action="store_true", help="chạy lại cả câu đã có kết quả (tốn lượt)")
    ap.add_argument("--phat-lai", action="store_true", help="chỉ đọc cache, không gọi Gemini")
    ap.add_argument("--gioi-han", type=int, default=None, help="giới hạn lượt/ngày cục bộ (mặc định 20); máy chủ Google vẫn có thể chặn")
    ap.add_argument("--ra", default="", help="file báo cáo (mặc định ai/eval/BAO_CAO_DANH_GIA.md)")
    ap.add_argument("--cases", default="", help="file bộ câu hỏi (mặc định ai/eval/cases.json)")
    ap.add_argument("--thu-muc-kq", default="", help="tên thư mục kết quả (mặc định là tên model kèm __powerbi)")
    a = ap.parse_args(argv)
    if a.lenh == "tong-hop":
        ra = Path(a.ra or THU_MUC_EVAL / "TONG_HOP.md")
        ra.write_text(tong_hop_cac_vong(), encoding="utf-8")
        print(f"Đã ghi {ra}")
        return 0
    cases = doc_cases(a.cases or None)
    kiem_tra_cases(cases)
    ten_kq = a.thu_muc_kq or (a.model + "__powerbi")
    cases, bo = loc_cases_ngoai_dashboard(cases)
    if bo:
        print(f"Bỏ {len(bo)} câu hỏi kết hợp nhiều điều kiện (nằm ngoài dashboard) và câu nối tiếp ({', '.join(bo)}); còn {len(cases)} câu.")
    thu_muc = THU_MUC_EVAL / "ket_qua" / ten_kq
    if a.lenh == "kiem-tra":
        print(f"Bộ câu hỏi hợp lệ: {len(cases)} câu")
        return 0
    if a.lenh in ("luat", "bao-cao"):
        _, dm = nguon_du_lieu()
        luat = luat_don_thuan(cases, dm)
        if a.lenh == "luat":
            dung = sum(v["dung"] for v in luat.values())
            print(f"Chỉ luật từ khóa: {dung}/{len(luat)} câu định tuyến đúng")
            for c in cases:
                if c["id"] in luat and not luat[c["id"]]["dung"]:
                    print(f"  sai: {c['id']} {c['cau_hoi']} -> {luat[c['id']]['intent']} (kỳ vọng {c['ky_vong']['intent']})")
            return 0
        noi_dung = bao_cao(ten_kq, cases, doc_ket_qua(thu_muc), luat)
        ra = Path(a.ra or THU_MUC_EVAL / "BAO_CAO_DANH_GIA.md")
        ra.write_text(noi_dung, encoding="utf-8")
        print(f"Đã ghi {ra}")
        return 0
    xu_ly_fn = tao_xu_ly_that(a.model, a.phat_lai, a.gioi_han)
    tt = chay(cases, thu_muc, xu_ly_fn, nghi=a.nghi, chi=set(filter(None, a.chi.split(","))) or None, ghi_de=a.ghi_de)
    print(f"Đã chạy {len(tt['da_chay'])} câu, bỏ qua {len(tt['bo_qua'])} (đã có kết quả), lỗi hạ tầng {len(tt['loi_ha_tang'])}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
