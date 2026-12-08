import pytest

from ai import verify
from ai.answer import LoiDinhDang, doc_json, dung_prompt, tao_cau_tra_loi
from ai.verify import kiem_tra
from ai.config import Config
from ai.facts import facts_cho_prompt, hien_thi, kiem_tra_facts, so_kieu_viet, tao_fact
from ai.llm import LLM


@pytest.mark.parametrize("x,d,mong", [
    (1234567.891, 2, "1.234.567,89"), (327346, 0, "327.346"), (6.9, 2, "6,90"),
    (-5, 0, "-5"), (0.5, 2, "0,50"), (999, 0, "999"), (1048.36, 2, "1.048,36"),
])
def test_so_kieu_viet(x, d, mong):
    assert so_kieu_viet(x, d) == mong


def test_hien_thi_theo_don_vi():
    assert hien_thi(tao_fact("a", "a", 0.75534, "ratio", mau_so=1)) == "75,53%"
    assert hien_thi(tao_fact("b", "b", 327346, "count")) == "327.346"
    assert hien_thi(tao_fact("c", "c", 6.9, "minutes", so_chu_so=2)) == "6,90 phút"
    assert hien_thi(tao_fact("d", "d", -5, "minutes")) == "-5 phút"
    assert hien_thi(tao_fact("e", "e", None, "count")) is None


def test_chuoi_hien_thi_luon_duoc_verify_nhan_khop():
    """Tính chất quan trọng: số mà code dựng sẵn, LLM chép lại nguyên văn thì verify phải nhận là khớp."""
    facts = [
        tao_fact("a", "Tỷ lệ đúng giờ", 0.755339, "ratio", mau_so=1), tao_fact("b", "Đếm", 327346, "count"),
        tao_fact("c", "Trễ TB", 6.9, "minutes", so_chu_so=2), tao_fact("d", "Trung vị", -5, "minutes"),
        tao_fact("e", "Nhỏ", 0.0245, "ratio", mau_so=1), tao_fact("f", "Lớn", 1048.36, "number", so_chu_so=2),
    ]
    for f in facts:
        ct = {"type": "summary", "sentences": [{"text": f"Giá trị là {hien_thi(f)}.", "fact_ids": [f["id"]]}]}
        nhan = [s.nhan for c in verify.kiem_tra(ct, facts).cac_cau for s in c.cac_so]
        assert nhan == [verify.KHOP], (f["id"], hien_thi(f), nhan)


def test_facts_trung_id_hoac_thieu_mau_so():
    with pytest.raises(ValueError):
        kiem_tra_facts([tao_fact("a", "x", 1, "count"), tao_fact("a", "y", 2, "count")])
    with pytest.raises(ValueError):
        kiem_tra_facts([tao_fact("r", "x", 0.5, "ratio")])


def test_facts_cho_prompt_co_hien_thi_va_caveat():
    f = tao_fact("a", "Tên", 0.5, "ratio", mau_so=10, caveat="chỉ nhóm từ 500 chuyến", tu_khoa_caveat=["500"])
    m = facts_cho_prompt([f])[0]
    assert m["hien_thi"] == "50,00%" and m["mau_so"] == "10" and m["bat_buoc_nhac_lai"].startswith("chỉ nhóm")


def test_doc_json_chap_nhan_khoi_code():
    d = doc_json('```json\n{"type":"summary","sentences":[{"text":"x","fact_ids":["a"]}]}\n```')
    assert d["sentences"][0]["fact_ids"] == ["a"] and d["refusal_reason"] is None


@pytest.mark.parametrize("bad", ["không phải json", "[]", '{"type":"khac","sentences":[]}', '{"type":"summary"}',
                                 '{"type":"summary","sentences":[{"fact_ids":[]}]}'])
def test_doc_json_loi(bad):
    with pytest.raises(LoiDinhDang):
        doc_json(bad)


def test_dung_prompt_chua_facts_va_khong_con_cho_trong():
    p = dung_prompt("tom_tat", [tao_fact("n", "Tổng", 336776, "count")])
    assert "336.776" in p and "{facts_json}" not in p


def test_luong_tom_tat_voi_llm_gia(tmp_path):
    facts = [tao_fact("otp", "Tỷ lệ đúng giờ", 0.75534, "ratio", mau_so=327346)]
    tot = '{"type":"summary","sentences":[{"text":"Tỷ lệ đúng giờ là 75,53%.","fact_ids":["otp"]}]}'
    xau = '{"type":"summary","sentences":[{"text":"Tỷ lệ đúng giờ là 90%.","fact_ids":["otp"]}]}'
    for van_ban, dat in ((tot, True), (xau, False)):
        llm = LLM(Config(gemini_api_key="k", llm_model="m"), backend=lambda m, s, p, sc, v=van_ban: (v, {}),
                  thu_muc_cache=tmp_path / str(dat))
        ct, _ = tao_cau_tra_loi(llm, "tom_tat", facts)
        assert kiem_tra(ct, facts).dat is dat
