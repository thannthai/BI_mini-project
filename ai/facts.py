"""Dựng facts: danh sách số đã tính bằng code (SQL), kèm mẫu số, định nghĩa và caveat.

LLM chỉ được dùng các số này. Số dẫn xuất (tỷ lệ, chênh lệch) cũng do code tính ở đây, không để LLM tính.
"""


def tao_fact(id, nhan, gia_tri, don_vi, *, mau_so=None, dinh_nghia="", so_chu_so=None, loai="metric",
             caveat=None, tu_khoa_caveat=None, thuc_the=None) -> dict:
    """Tạo một fact. don_vi: ratio (0..1, hiển thị %), percent, count, minutes, number.

    so_chu_so: số chữ số thập phân khi hiển thị (ratio tính trên thang %, mặc định 2; count mặc định 0).
    don_vi mở rộng: "pp" (điểm phần trăm, chênh lệch hai tỷ lệ), "times" (gấp bao nhiêu lần).
    loai: "metric", "context" (số ngữ cảnh như tháng, ngưỡng, top-N) hoặc "insight" (nhận xét so sánh do code tính sẵn).
    """
    if so_chu_so is None:
        so_chu_so = {"ratio": 2, "pp": 2, "times": 1}.get(don_vi, 0)
    return {
        "id": id, "label": nhan, "value": None if gia_tri is None else float(gia_tri), "unit": don_vi,
        "decimals": so_chu_so, "denominator": mau_so, "definition": dinh_nghia, "kind": loai,
        "caveat": caveat, "caveat_keywords": list(tu_khoa_caveat or []), "entities": list(thuc_the or []),
    }


def ti_le(tu, mau):
    """Tỷ lệ an toàn: trả None khi mẫu số bằng 0 hoặc thiếu."""
    if not mau or tu is None:
        return None
    return float(tu) / float(mau)


def kiem_tra_facts(facts: list) -> None:
    """Mỗi fact có id duy nhất; fact metric kiểu tỷ lệ phải có mẫu số."""
    ids = [f["id"] for f in facts]
    trung = {i for i in ids if ids.count(i) > 1}
    if trung:
        raise ValueError(f"id fact trùng: {sorted(trung)}")
    for f in facts:
        if f["kind"] == "metric" and f["unit"] == "ratio" and not f["denominator"]:
            raise ValueError(f"fact tỷ lệ '{f['id']}' thiếu mẫu số")


# ---------- định dạng hiển thị kiểu Việt (code dựng sẵn, LLM chỉ chép lại) ----------

def so_kieu_viet(x: float, so_chu_so: int) -> str:
    """1234567.891 -> '1.234.567,89' (dấu chấm ngăn nghìn, dấu phẩy thập phân)."""
    dau = "-" if x < 0 else ""
    cham = f"{abs(x):,.{so_chu_so}f}"  # 1,234,567.89
    return dau + cham.replace(",", "_").replace(".", ",").replace("_", ".")


def hien_thi(f: dict) -> str | None:
    """Chuỗi hiển thị của một fact; None nếu fact không có giá trị."""
    v = f.get("value")
    if v is None:
        return None
    d = f.get("decimals", 0)
    don_vi = f.get("unit")
    if don_vi == "ratio":
        return so_kieu_viet(v * 100, d) + "%"
    if don_vi == "percent":
        return so_kieu_viet(v, d) + "%"
    if don_vi == "minutes":
        return so_kieu_viet(v, d) + " phút"
    if don_vi == "pp":
        return so_kieu_viet(v, d) + " điểm phần trăm"
    if don_vi == "times":
        return so_kieu_viet(v, d) + " lần"
    return so_kieu_viet(v, d)


def facts_cho_prompt(facts: list) -> list:
    """Bản rút gọn của facts để đưa vào prompt (chỉ các trường LLM cần)."""
    ra = []
    for f in facts:
        muc = {"id": f["id"], "ten": f["label"], "hien_thi": hien_thi(f)}
        if f.get("denominator"):
            muc["mau_so"] = so_kieu_viet(f["denominator"], 0)
        if f.get("definition"):
            muc["dinh_nghia"] = f["definition"]
        if f.get("caveat"):
            muc["bat_buoc_nhac_lai"] = f["caveat"]
        if f.get("kind") == "context":
            muc["loai"] = "ngu_canh"
        elif f.get("kind") == "insight":
            muc["loai"] = "nhan_xet"
        ra.append(muc)
    return ra
