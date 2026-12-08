"""Gọi LLM qua một hàm duy nhất generate(): cache, thử lại, model dự phòng, bộ đếm quota/ngày.

Quota gói miễn phí rất thấp (20 yêu cầu/ngày/model), nên:
- cùng đầu vào (model + system + prompt + schema) thì dùng lại kết quả đã lưu, không gọi mạng;
- đếm số lần gọi thật mỗi ngày cho từng model và chuyển sang model dự phòng khi gần hết;
- chế độ phát lại (replay_only) chỉ đọc cache, dùng cho demo và kiểm thử.
Nhà cung cấp đổi được qua LLM_PROVIDER; backend là một hàm (dễ thay bằng client giả khi kiểm thử).
"""
import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ai.config import GOC_DU_AN, Config

THU_MUC_CACHE = GOC_DU_AN / "ai" / "cache"
# Chỉ model đã biết chắc giới hạn mới bị chặn cục bộ; model khác để Google quyết định (429 thì thử lại/chuyển model dự phòng)
GIOI_HAN_NGAY_THEO_MODEL = {"gemini-2.5-flash": 20}
MA_LOI_THU_LAI = {429, 500, 502, 503, 504}


class LoiLLM(Exception):
    """Lỗi chung khi gọi LLM."""


class HetQuota(LoiLLM):
    """Cả model chính và dự phòng đã hết lượt trong ngày."""


class ModelKhongDung(LoiLLM):
    """Model không còn tồn tại hoặc không được phép dùng (404/403): bỏ qua, thử model dự phòng tiếp theo."""


class QuaThoiGian(LoiLLM):
    """Gemini không trả lời kịp thời gian cho phép: không thử lại cùng model, chuyển ngay sang model dự phòng."""


class KhongCoTrongCache(LoiLLM):
    """Chế độ phát lại nhưng chưa có kết quả đã lưu."""


class LoiTamThoi(LoiLLM):
    """Lỗi có thể thử lại (429/5xx). Backend nên ném lỗi này kèm mã."""

    def __init__(self, ma: int, thong_diep: str = ""):
        super().__init__(f"{ma} {thong_diep}".strip())
        self.ma = ma


@dataclass
class KetQuaLLM:
    van_ban: str
    model: str
    tu_cache: bool
    su_dung: dict = field(default_factory=dict)


def tao_backend_gemini(cfg: Config):
    """Backend gọi Gemini (SDK google-genai, API v1beta vì bản v1 chưa hỗ trợ system_instruction)."""
    from google import genai
    from google.genai import errors, types

    client = genai.Client(api_key=cfg.gemini_api_key, http_options=types.HttpOptions(api_version="v1beta", timeout=int(cfg.llm_timeout_giay * 1000)))

    def goi(model: str, system: str, prompt: str, schema: dict | None):
        cau_hinh = {"system_instruction": system, "temperature": 0, "response_mime_type": "application/json"}
        if schema:
            cau_hinh["response_schema"] = schema
        try:
            r = client.models.generate_content(model=model, contents=prompt,
                                               config=types.GenerateContentConfig(**cau_hinh))
        except errors.APIError as e:
            if getattr(e, "code", None) in MA_LOI_THU_LAI:
                raise LoiTamThoi(e.code, str(e)[:200]) from e
            if getattr(e, "code", None) in (403, 404):
                raise ModelKhongDung(f"{model}: {e.code} {str(e)[:160]}") from e
            raise LoiLLM(f"{getattr(e, 'code', '?')}: {str(e)[:300]}") from e
        except Exception as e:  # noqa: BLE001 (lỗi mạng của httpx/SDK; chỉ nhận dạng lỗi quá thời gian)
            if isinstance(e, TimeoutError) or "timeout" in type(e).__name__.lower():
                raise QuaThoiGian(f"{model}: không trả lời sau {cfg.llm_timeout_giay:g} giây") from e
            raise
        u = r.usage_metadata
        return r.text or "", {"vao": u.prompt_token_count, "ra": u.candidates_token_count}

    return goi


class LLM:
    def __init__(self, cfg: Config, *, backend=None, thu_muc_cache: Path | None = None, gioi_han_ngay: int | None = None,
                 so_lan_thu_lai: int = 3, cho=time.sleep, hom_nay=date.today):
        self.cfg = cfg
        self._backend = backend
        self.thu_muc = Path(thu_muc_cache or THU_MUC_CACHE)
        self._gioi_han_chung = gioi_han_ngay  # nếu có thì áp cho mọi model (dùng khi kiểm thử/đánh giá)
        self.so_lan_thu_lai = so_lan_thu_lai
        self._cho = cho
        self._hom_nay = hom_nay
        # khi_thu_lai(model, lan, tong_lan, giay_cho, ma_loi): giao diện đặt hàm này để báo 'Gemini đang bận, thử lại'
        self.khi_thu_lai = None

    # --- cache ---
    @staticmethod
    def khoa_cache(model: str, system: str, prompt: str, schema: dict | None) -> str:
        goc = json.dumps({"m": model, "s": system, "p": prompt, "sc": schema}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(goc.encode("utf-8")).hexdigest()

    def _duong_cache(self, khoa: str) -> Path:
        return self.thu_muc / f"{khoa}.json"

    def _doc_cache(self, khoa: str):
        p = self._duong_cache(khoa)
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
        return None

    def _ghi_cache(self, khoa: str, model: str, van_ban: str, su_dung: dict) -> None:
        self.thu_muc.mkdir(parents=True, exist_ok=True)
        self._duong_cache(khoa).write_text(
            json.dumps({"model": model, "text": van_ban, "usage": su_dung}, ensure_ascii=False), encoding="utf-8")

    # --- bộ đếm quota ---
    def _duong_dem(self) -> Path:
        return self.thu_muc / "usage.json"

    def so_lan_hom_nay(self, model: str) -> int:
        p = self._duong_dem()
        if not p.exists():
            return 0
        return json.loads(p.read_text(encoding="utf-8")).get(self._hom_nay().isoformat(), {}).get(model, 0)

    def _tang_dem(self, model: str) -> None:
        p = self._duong_dem()
        du_lieu = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        ngay = self._hom_nay().isoformat()
        du_lieu = {ngay: du_lieu.get(ngay, {})}  # chỉ giữ ngày hôm nay
        du_lieu[ngay][model] = du_lieu[ngay].get(model, 0) + 1
        self.thu_muc.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(du_lieu), encoding="utf-8")

    def gioi_han_cua(self, model: str) -> int | None:
        """Giới hạn lượt/ngày đếm cục bộ của model; None nghĩa là không chặn cục bộ."""
        return self._gioi_han_chung or GIOI_HAN_NGAY_THEO_MODEL.get(model)

    def _con_luot(self, model: str) -> bool:
        g = self.gioi_han_cua(model)
        return g is None or self.so_lan_hom_nay(model) < g

    # --- gọi ---
    def _backend_that(self):
        if self._backend is None:
            if self.cfg.llm_provider != "gemini":
                raise LoiLLM(f"Chưa hỗ trợ nhà cung cấp: {self.cfg.llm_provider}")
            self.cfg.can_llm()
            self._backend = tao_backend_gemini(self.cfg)
        return self._backend

    def _goi_mot_model(self, model, system, prompt, schema):
        """Gọi một model, thử lại khi 429/5xx với thời gian chờ tăng dần; mỗi lần gọi thật đều được đếm."""
        loi_cuoi = None
        for lan in range(self.so_lan_thu_lai + 1):
            if not self._con_luot(model):
                raise HetQuota(f"{model} đã hết lượt hôm nay ({self.gioi_han_cua(model)})")
            self._tang_dem(model)
            try:
                return self._backend_that()(model, system, prompt, schema)
            except LoiTamThoi as e:
                loi_cuoi = e
                if lan < self.so_lan_thu_lai:
                    giay_cho = min(2 ** (lan + 1) * 2, 30)
                    if self.khi_thu_lai:
                        self.khi_thu_lai(model, lan + 1, self.so_lan_thu_lai, giay_cho, e.ma)
                    self._cho(giay_cho)
        raise loi_cuoi

    def generate(self, *, system: str, prompt: str, schema: dict | None = None, dung_cache: bool = True,
                 replay_only: bool = False) -> KetQuaLLM:
        thu_tu = self.cfg.cac_model
        if dung_cache or replay_only:
            for m in thu_tu:
                hit = self._doc_cache(self.khoa_cache(m, system, prompt, schema))
                if hit:
                    return KetQuaLLM(hit["text"], hit["model"], True, hit.get("usage", {}))
        if replay_only:
            raise KhongCoTrongCache("Chưa có kết quả đã lưu cho đầu vào này (chế độ phát lại)")
        loi_cuoi = None
        loi_tung_model = []  # [(model, mô tả lỗi)] để thông báo cuối nêu đủ lý do của từng model, không chỉ lỗi của model cuối
        for model in thu_tu:
            try:
                van_ban, su_dung = self._goi_mot_model(model, system, prompt, schema)
            except (LoiTamThoi, HetQuota, ModelKhongDung, QuaThoiGian) as e:
                loi_cuoi = e
                loi_tung_model.append(f"{model}: {str(e)[:160]}")
                continue
            self._ghi_cache(self.khoa_cache(model, system, prompt, schema), model, van_ban, su_dung)
            return KetQuaLLM(van_ban, model, False, su_dung)
        if isinstance(loi_cuoi, HetQuota) or loi_cuoi is None:
            raise HetQuota(str(loi_cuoi or "không có model nào được cấu hình"))
        raise LoiLLM("Tất cả model đều lỗi. " + " | ".join(loi_tung_model))
