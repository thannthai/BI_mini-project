"""Gọi semantic model trên Power BI Service bằng API executeQueries (chỉ đọc, chỉ DAX).

Token lấy từ Azure CLI (`az login` trước); chỉ giữ trong bộ nhớ, KHÔNG in ra, ghi log hay lưu cache.
Giới hạn API: 1 truy vấn mỗi lần gọi, 1 bảng mỗi truy vấn, tối đa 100.000 dòng, 15 MB, 120 lần mỗi phút.
Hàm INFO.* không dùng được qua API.
"""
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone

from ai.config import Config, nap_cau_hinh

TAI_NGUYEN = "https://analysis.windows.net/powerbi/api"
URL_API = "https://api.powerbi.com/v1.0/myorg/datasets/{dataset}/executeQueries"
MAX_DONG = 100_000
LAN_THU_LAI_429 = 3
_BO_CHU_THICH = re.compile(r"//[^\n]*|--[^\n]*|/\*.*?\*/", re.S)
_CHUOI = re.compile(r'"(?:[^"]|"")*"')


class LoiPowerBI(Exception):
    """Lỗi khi gọi Power BI. `ma_http` là mã HTTP nếu có (không bao giờ chứa token)."""

    def __init__(self, thong_bao: str, ma_http: int | None = None):
        super().__init__(thong_bao)
        self.ma_http = ma_http


class LoiToken(LoiPowerBI):
    """Không lấy được token (chưa `az login`, hoặc chưa cài Azure CLI)."""


class LoiDax(LoiPowerBI):
    """Câu DAX không hợp lệ hoặc không được phép."""


@dataclass
class KetQuaDax:
    rows: list
    dax: str
    dataset_id: str
    thoi_diem_utc: str  # lúc gọi API (ISO 8601); dùng để ghi "số liệu tại thời điểm ..." trong câu trả lời
    giay: float = 0.0


def kiem_tra_dax(dax: str) -> None:
    """Chỉ cho phép đúng một câu truy vấn DAX bắt đầu bằng EVALUATE (hoặc DEFINE ... EVALUATE)."""
    sach = _CHUOI.sub('""', _BO_CHU_THICH.sub(" ", dax)).strip()
    if not re.match(r"(?is)^(define|evaluate)\b", sach):
        raise LoiDax("Chỉ cho phép truy vấn DAX bắt đầu bằng EVALUATE")
    if len(re.findall(r"(?i)\bevaluate\b", sach)) != 1:
        raise LoiDax("Chỉ cho phép một câu EVALUATE mỗi lần gọi")


def lay_token(chay=subprocess.run) -> tuple[str, float]:
    """Lấy (token, thời điểm hết hạn epoch) từ Azure CLI. Thông báo lỗi không chứa token."""
    try:
        kq = chay(["az", "account", "get-access-token", "--resource", TAI_NGUYEN, "--output", "json"],
                  capture_output=True, text=True, timeout=60)
    except FileNotFoundError as e:
        raise LoiToken("Chưa cài Azure CLI (lệnh `az`)") from e
    except subprocess.TimeoutExpired as e:
        raise LoiToken("Azure CLI không phản hồi trong 60 giây") from e
    if kq.returncode != 0:
        raise LoiToken("Azure CLI không cấp được token; chạy `az login --allow-no-subscriptions` rồi thử lại")
    try:
        d = json.loads(kq.stdout)
        het_han = float(d.get("expires_on") or 0) or time.time() + 3000
        return d["accessToken"], het_han
    except (ValueError, KeyError, TypeError) as e:
        raise LoiToken("Không đọc được phản hồi của Azure CLI") from e


def _post_http(url: str, token: str, body: dict, timeout: float = 60.0) -> tuple[int, dict, str]:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8-sig")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as e:
        raise LoiPowerBI(f"Không kết nối được Power BI: {type(e).__name__}") from e


def _ten_cot(khoa: str) -> str:
    """'[Total Flights]' -> 'Total Flights'; 'dim_date[month_name]' -> 'month_name'."""
    m = re.search(r"\[([^\]]+)\]$", khoa)
    return m.group(1) if m else khoa


def _gon_dong(dong: dict) -> dict:
    ten = [_ten_cot(k) for k in dong]
    if len(set(ten)) != len(ten):  # hai cột trùng tên (khác bảng): giữ tên đầy đủ để không mất dữ liệu
        return dict(dong)
    return {t: v for t, v in zip(ten, dong.values())}


def _thong_bao_loi(ma: int, noi_dung: str) -> str:
    try:
        e = json.loads(noi_dung).get("error", {})
        chi_tiet = (e.get("pbi.error", {}).get("details") or [{}])[0].get("detail", {}).get("value") or e.get("message") or e.get("code") or ""
    except (ValueError, AttributeError, TypeError, IndexError):
        chi_tiet = ""
    chi_tiet = str(chi_tiet)[:300]
    goi_y = {401: "Token hết hạn hoặc không dành cho Power BI; chạy lại `az login`",
             403: "Không đủ quyền: cần Read + Build trên semantic model và tenant bật Execute Queries REST API",
             404: "Không tìm thấy dataset; kiểm tra POWERBI_DATASET_ID (dataset ID đổi khi publish lại)",
             400: "Truy vấn DAX lỗi hoặc sai tên measure/cột"}.get(ma, "Lỗi từ Power BI")
    return f"HTTP {ma}: {goi_y}" + (f" ({chi_tiet})" if chi_tiet else "")


class PowerBI:
    """Tương tự `Db`: `query(dax)` trả danh sách dict; `chay(dax)` trả thêm thời điểm, câu DAX và thời gian chạy."""

    def __init__(self, cfg: Config | None = None, *, lay_token_fn=lay_token, post=_post_http, ngu=time.sleep, dong_ho=time.time):
        self.cfg = cfg or nap_cau_hinh()
        self.cfg.can_powerbi()
        self._lay_token, self._post, self._ngu, self._dong_ho = lay_token_fn, post, ngu, dong_ho
        self._token: tuple[str, float] | None = None
        self._so_lan_goi = 0

    def _co_token(self, lam_moi: bool = False) -> str:
        if lam_moi or self._token is None or self._token[1] - 120 < self._dong_ho():
            self._token = self._lay_token()
        return self._token[0]

    def chay(self, dax: str) -> KetQuaDax:
        kiem_tra_dax(dax)
        url = URL_API.format(dataset=self.cfg.powerbi_dataset_id)
        body = {"queries": [{"query": dax}], "serializerSettings": {"includeNulls": True}}
        bat_dau = self._dong_ho()
        da_lam_moi_token = False
        for lan in range(LAN_THU_LAI_429 + 2):
            ma, tieu_de, noi_dung = self._post(url, self._co_token(), body)
            self._so_lan_goi += 1
            if ma == 401 and not da_lam_moi_token:  # token cũ hết hạn: lấy lại một lần
                da_lam_moi_token = True
                self._co_token(lam_moi=True)
                continue
            if ma == 429 and lan < LAN_THU_LAI_429:
                cho = next((v for k, v in tieu_de.items() if k.lower() == "retry-after"), "")
                self._ngu(min(float(cho) if str(cho).isdigit() else 2.0 * (lan + 1), 30.0))
                continue
            break
        if ma != 200:
            raise LoiPowerBI(_thong_bao_loi(ma, noi_dung), ma)
        try:
            kq = json.loads(noi_dung)["results"][0]
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise LoiPowerBI("Phản hồi Power BI không đúng định dạng", ma) from e
        if "error" in kq:
            raise LoiPowerBI(_thong_bao_loi(400, json.dumps({"error": kq["error"]})), 400)
        bang = kq.get("tables") or []
        dong = bang[0].get("rows", []) if bang else []
        if len(dong) >= MAX_DONG:
            raise LoiPowerBI(f"Kết quả đạt giới hạn {MAX_DONG:,} dòng của API, có thể bị cắt; hãy thu hẹp truy vấn")
        return KetQuaDax([_gon_dong(d) for d in dong], dax, self.cfg.powerbi_dataset_id,
                         datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(self._dong_ho() - bat_dau, 3))

    def query(self, dax: str) -> list:
        return self.chay(dax).rows
