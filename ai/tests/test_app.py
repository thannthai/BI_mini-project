"""Chạy thử giao diện bằng AppTest của Streamlit trên nguồn Power BI thật (cần `az login`; tự bỏ qua nếu không có).
Không gọi Gemini: chỉ kiểm khởi động và các câu bị từ chối bằng luật."""
import os
import shutil
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from ai.config import nap_cau_hinh  # noqa: E402
from ai.powerbi import LoiPowerBI, LoiToken, PowerBI  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")
DS = "b85123da-a390-447f-a5f6-afe16153a0b7"


@pytest.fixture(scope="module", autouse=True)
def can_power_bi():
    if shutil.which("az") is None:
        pytest.skip("chưa cài Azure CLI")
    os.environ.setdefault("POWERBI_DATASET_ID", DS)
    try:
        PowerBI(nap_cau_hinh()).query('EVALUATE ROW("a", 1)')
    except (LoiToken, LoiPowerBI) as e:
        pytest.skip(f"không gọi được Power BI: {e}")


def moi():
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    return at


def text_cua(at):
    return " ".join(str(m.value) for m in at.markdown) + " " + " ".join(str(m.value) for m in at.info) + " " + " ".join(str(m.value) for m in at.error)


def test_khoi_dong_khong_loi_va_sidebar_dung_mau():
    at = moi()
    assert not at.exception
    ben = " ".join(m.value for m in at.sidebar.markdown)
    assert "Data mining" in ben and "Kết hợp nhiều điều kiện" not in ben


def test_cau_bay_bi_tu_choi_khong_goi_gemini():
    at = moi()
    at.chat_input[0].set_value("Năm 2030 thế nào?").run()
    assert not at.exception and "ngoài phạm vi" in text_cua(at)


def test_thu_trong_tuan_bi_tu_choi_voi_loi_giai_thich():
    at = moi()
    at.chat_input[0].set_value("Thứ nào trong tuần có độ trễ trung bình cao nhất?").run()
    assert not at.exception and "dashboard Power BI" in text_cua(at)
