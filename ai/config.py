"""Đọc cấu hình từ file .env (không bao giờ in khóa/mật khẩu ra màn hình)."""
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

GOC_DU_AN = Path(__file__).resolve().parent.parent


class LoiCauHinh(Exception):
    """Thiếu hoặc sai cấu hình bắt buộc."""


def _an(gia_tri: str) -> str:
    return "<đã ẩn>" if gia_tri else "<trống>"


@dataclass(frozen=True)
class Config:
    gemini_api_key: str = field(default="", repr=False)
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    llm_fallback_model: str = ""
    llm_timeout_giay: float = 30.0  # quá thời gian này mà Gemini chưa trả lời thì bỏ lần gọi và chuyển model dự phòng
    powerbi_dataset_id: str = ""

    def __repr__(self) -> str:  # che khóa và mật khẩu
        return (
            f"Config(provider={self.llm_provider}, model={self.llm_model}, "
            f"fallback={self.llm_fallback_model or '-'}, key={_an(self.gemini_api_key)}, "
            f"powerbi_dataset={self.powerbi_dataset_id or '-'})"
        )

    @property
    def cac_model(self) -> list:
        """Model chính rồi các model dự phòng (LLM_FALLBACK_MODEL có thể là danh sách cách nhau bằng dấu phẩy)."""
        du_phong = [m.strip() for m in self.llm_fallback_model.split(",") if m.strip()]
        return [m for i, m in enumerate([self.llm_model, *du_phong]) if m and m not in ([self.llm_model, *du_phong])[:i]]

    def can_llm(self) -> None:
        if self.llm_provider == "gemini" and not self.gemini_api_key:
            raise LoiCauHinh("Thiếu GEMINI_API_KEY trong .env")
        if not self.llm_model:
            raise LoiCauHinh("Thiếu LLM_MODEL trong .env")

    def can_powerbi(self) -> None:
        if not self.powerbi_dataset_id:
            raise LoiCauHinh("Thiếu POWERBI_DATASET_ID trong .env")
        if not re.fullmatch(r"[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}", self.powerbi_dataset_id):
            raise LoiCauHinh("POWERBI_DATASET_ID phải là GUID")


def nap_cau_hinh(duong_dan_env: str | os.PathLike | None = None, moi_truong: dict | None = None) -> Config:
    """Đọc .env (hoặc dict `moi_truong` khi kiểm thử); biến môi trường thật được ưu tiên."""
    if moi_truong is not None:
        env = dict(moi_truong)
    else:
        # Biến môi trường chỉ điền chỗ trống; GIÁ TRỊ TRONG .env LUÔN THẮNG. Lý do: một terminal đã từng `source .env` còn giữ giá trị cũ,
        # và nếu biến môi trường thắng thì sửa .env sẽ không có tác dụng (app vẫn dùng model cũ).
        env = {k: v for k, v in os.environ.items() if k.startswith(("LLM_", "GEMINI_", "POWERBI_"))}
        env.update({k: v for k, v in dotenv_values(duong_dan_env or GOC_DU_AN / ".env").items() if v not in (None, "")})

    def lay(khoa, mac_dinh=""):
        v = env.get(khoa)
        return v if v not in (None, "") else mac_dinh

    return Config(
        gemini_api_key=lay("GEMINI_API_KEY"),
        llm_provider=lay("LLM_PROVIDER", "gemini"),
        llm_model=lay("LLM_MODEL", "gemini-2.5-flash"),
        llm_fallback_model=lay("LLM_FALLBACK_MODEL"),
        llm_timeout_giay=float(lay("LLM_TIMEOUT_GIAY", "30")),
        powerbi_dataset_id=lay("POWERBI_DATASET_ID"),
    )
