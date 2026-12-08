"""Ghép facts + prompt, gọi LLM, đọc JSON (việc kiểm tra bằng verify.py do pipeline.py gọi)."""
import json
import re
from pathlib import Path

from ai.facts import facts_cho_prompt, kiem_tra_facts
from ai.llm import LLM

THU_MUC_PROMPT = Path(__file__).resolve().parent / "prompts"
LOAI_HOP_LE = {"summary", "explanation", "qa", "refusal"}


class LoiDinhDang(Exception):
    """LLM trả về nội dung không phải JSON đúng cấu trúc."""


def doc_prompt(ten: str) -> str:
    return (THU_MUC_PROMPT / f"{ten}.txt").read_text(encoding="utf-8")


def doc_json(van_ban: str) -> dict:
    """Đọc JSON từ phản hồi của LLM (chấp nhận bị bọc trong ```json ... ```)."""
    sach = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", van_ban.strip())
    try:
        d = json.loads(sach)
    except json.JSONDecodeError as e:
        raise LoiDinhDang(f"Không phải JSON hợp lệ: {e}") from e
    if not isinstance(d, dict) or d.get("type") not in LOAI_HOP_LE or not isinstance(d.get("sentences"), list):
        raise LoiDinhDang("Thiếu 'type' hợp lệ hoặc 'sentences'")
    for c in d["sentences"]:
        if not isinstance(c, dict) or not isinstance(c.get("text"), str):
            raise LoiDinhDang("Mỗi câu cần trường 'text' kiểu chuỗi")
        c["fact_ids"] = [str(i) for i in (c.get("fact_ids") or [])]
    d.setdefault("refusal_reason", None)
    return d


def dung_prompt(ten_mau: str, facts: list, cau_hoi: str | None = None) -> str:
    kiem_tra_facts(facts)
    facts_json = json.dumps(facts_cho_prompt(facts), ensure_ascii=False, indent=1)
    noi_dung = doc_prompt(ten_mau).replace("{facts_json}", facts_json)
    if cau_hoi is not None:
        noi_dung = noi_dung.replace("{cau_hoi}", cau_hoi)
    return noi_dung


def tao_cau_tra_loi(llm: LLM, ten_mau: str, facts: list, *, cau_hoi: str | None = None,
                    replay_only: bool = False):
    """Trả về (cau_tra_loi, kq_llm). Ném LoiDinhDang nếu LLM trả JSON sai."""
    kq = llm.generate(system=doc_prompt("system_vi"), prompt=dung_prompt(ten_mau, facts, cau_hoi),
                      replay_only=replay_only)
    return doc_json(kq.van_ban), kq
