from ai.config import nap_cau_hinh


def test_env_file_thang_bien_moi_truong_cu(tmp_path, monkeypatch):
    """Lỗi thật: terminal đã `source .env` giữ LLM_MODEL cũ và làm app bỏ qua .env đã sửa."""
    (tmp_path / ".env").write_text("LLM_MODEL=moi\nLLM_FALLBACK_MODEL=phu1,phu2\nGEMINI_API_KEY=k\n", encoding="utf-8")
    monkeypatch.setenv("LLM_MODEL", "cu")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "cu-lite")
    cfg = nap_cau_hinh(tmp_path / ".env")
    assert cfg.llm_model == "moi" and cfg.cac_model == ["moi", "phu1", "phu2"]


def test_bien_moi_truong_chi_dien_cho_trong(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("LLM_MODEL=moi\n", encoding="utf-8")
    monkeypatch.setenv("POWERBI_DATASET_ID", "b85123da-a390-447f-a5f6-afe16153a0b7")
    monkeypatch.setenv("GEMINI_API_KEY", "tu-moi-truong")
    cfg = nap_cau_hinh(tmp_path / ".env")
    assert cfg.powerbi_dataset_id == "b85123da-a390-447f-a5f6-afe16153a0b7" and cfg.gemini_api_key == "tu-moi-truong" and cfg.llm_model == "moi"


def test_gia_tri_rong_trong_env_khong_ghi_de_bien_moi_truong(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("GEMINI_API_KEY=\n", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "tu-moi-truong")
    assert nap_cau_hinh(tmp_path / ".env").gemini_api_key == "tu-moi-truong"


def test_khong_in_khoa_ra_man_hinh(tmp_path):
    (tmp_path / ".env").write_text("GEMINI_API_KEY=bi-mat-123\nSQL_READONLY_PASSWORD=mk-456\n", encoding="utf-8")
    cfg = nap_cau_hinh(tmp_path / ".env")
    assert "bi-mat-123" not in repr(cfg) and "mk-456" not in repr(cfg)


def test_timeout_gemini_mac_dinh_va_doc_tu_env():
    assert nap_cau_hinh(moi_truong={}).llm_timeout_giay == 30.0
    assert nap_cau_hinh(moi_truong={"LLM_TIMEOUT_GIAY": "12"}).llm_timeout_giay == 12.0
