"""Ghi kết quả data mining vào schema `mining` của SQL Server và ghi nhật ký vào meta.event_log.

Cách hoạt động (mỗi lần chạy một script):
  1. Ghi sự kiện START vào meta.event_log (trạng thái RUNNING) bằng một kết nối riêng, commit ngay.
  2. Trong MỘT giao dịch: với từng bảng của script, xóa hết dòng cũ rồi nạp lại (truncate-and-load).
     Chạy lại nhiều lần không sinh dòng trùng; lỗi giữa chừng thì hoàn tác, không để bảng nửa cũ nửa mới.
  3. Ghi sự kiện END (SUCCEEDED, số dòng đã ghi) hoặc ERROR (FAILED, thông báo lỗi) vào meta.event_log.

Cấu hình kết nối (biến môi trường hoặc file .env ở gốc repo; KHÔNG commit mật khẩu, KHÔNG in ra):
  SQL_SERVER            mặc định localhost,1433
  SQL_META_DATABASE     database chứa schema mining và meta (mặc định lấy SQL_DATABASE)
  SQL_DATABASE          database chứa schema dw (khi đọc dữ liệu bằng --source dw; mặc định lấy SQL_META_DATABASE)
  SQL_MINING_USER       tài khoản có quyền ghi vào schema mining và meta.event_log, và SELECT trên schema dw (không dùng tài khoản chỉ đọc ai_reader)
  SQL_MINING_PASSWORD   mật khẩu của tài khoản trên
Cần chạy sql/23_mining_schema.sql trước (tạo schema, 5 bảng và đăng ký gói trong meta.package).
"""
import os
import re
import time
import uuid
from datetime import date, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Tên bảng và cột cố định (không nhận từ bên ngoài) nên ghép vào câu lệnh SQL an toàn.
TABLES = {
    "day_cluster": ["full_date", "flights", "cancel_rate", "late_rate", "rain_share", "visib_mean", "wind_mean", "q8_anomaly", "cluster_id"],
    "cluster_profile": ["cluster_id", "days", "flights", "cancel_rate", "late_rate", "ontime_rate", "rain_share_mean", "visib_mean",
                        "wind_mean", "q8_anomaly_days", "share_flights", "is_heavy_cluster"],
    "k_selection": ["k", "inertia", "silhouette", "is_chosen"],
    "model_metrics": ["model_name", "n_features", "auc_test", "avg_precision_test", "baseline_late_rate_test"],
    "feature_importance": ["feature", "feature_group", "auc_drop", "auc_drop_sd"],
}


class LoiGhiSql(Exception):
    """Lỗi cấu hình hoặc ghi dữ liệu vào SQL Server."""


def _config(prefer="meta"):
    """prefer = "meta": database chứa schema mining và meta (ghi kết quả); "dw": database chứa schema dw (đọc dữ liệu)."""
    env = dict(os.environ)
    try:
        from dotenv import dotenv_values
        for k, v in dotenv_values(os.path.join(ROOT, ".env")).items():
            env.setdefault(k, v)        # biến môi trường thật thắng giá trị trong .env
    except ImportError:
        pass
    server = env.get("SQL_SERVER") or "localhost,1433"
    if prefer == "dw":
        database = env.get("SQL_DATABASE") or env.get("SQL_META_DATABASE") or ""
    else:
        database = env.get("SQL_META_DATABASE") or env.get("SQL_DATABASE") or ""
    user, password = env.get("SQL_MINING_USER", ""), env.get("SQL_MINING_PASSWORD", "")
    thieu = [t for t, v in (("SQL_META_DATABASE (hoặc SQL_DATABASE)", database), ("SQL_MINING_USER", user), ("SQL_MINING_PASSWORD", password)) if not v]
    if thieu:
        raise LoiGhiSql("Thiếu cấu hình kết nối: " + ", ".join(thieu) + ". Xem mining/sql_writer.py.")
    host, _, port = server.partition(",")
    return {"server": host or "localhost", "port": int(port) if port else 1433, "database": database, "user": user, "password": password}


def _connect(cfg, autocommit):
    import pymssql  # nhập khi cần, để chạy script không cần SQL thì không cần cài pymssql
    return pymssql.connect(server=cfg["server"], port=cfg["port"], user=cfg["user"], password=cfg["password"],
                           database=cfg["database"], autocommit=autocommit)


def _py(v):
    """Đổi giá trị numpy/pandas sang kiểu Python thuần mà pymssql nhận được."""
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        v = v.item()
    if isinstance(v, float) and v != v:       # NaN -> NULL
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, datetime):
        return v.date() if v.hour == v.minute == v.second == 0 else v
    return v


def _log(cur, package_key, run_id, event_code, status_code, rows=None, message=None, duration_ms=None):
    """Ghi một dòng meta.event_log; tra khóa event_type và status theo mã, không gán cứng số."""
    cur.execute(
        "INSERT INTO meta.event_log (run_id, package_key, event_type_key, status_key, rows_inserted, message, event_category, duration_ms) "
        "SELECT %s, %s, t.event_type_key, s.status_key, %s, %s, 'manual', %s "
        "FROM meta.event_type t CROSS JOIN meta.status s WHERE t.event_code = %s AND s.status_code = %s",
        (run_id, package_key, rows, (message or "")[:1000] or None, duration_ms, event_code, status_code))
    if cur.rowcount != 1:
        raise LoiGhiSql("Không ghi được meta.event_log (thiếu event_type %s hoặc status %s trong meta)." % (event_code, status_code))


def write_results(package_name, tables):
    """Ghi kết quả của một script. tables: {tên_bảng: [dict mỗi dòng, khóa là tên cột]} (không gồm run_id, loaded_at).
    Trả về {tên_bảng: số dòng đã ghi}."""
    cfg = _config()
    for t in tables:
        if t not in TABLES:
            raise LoiGhiSql("Bảng không hợp lệ: " + t)
    run_id = str(uuid.uuid4())
    t0 = time.time()
    audit = _connect(cfg, autocommit=True)       # kết nối riêng: nhật ký còn lại cả khi giao dịch dữ liệu bị hoàn tác
    ac = audit.cursor()
    ac.execute("SELECT package_key FROM meta.package WHERE package_name = %s", (package_name,))
    row = ac.fetchone()
    if not row:
        audit.close()
        raise LoiGhiSql("Chưa đăng ký gói '%s' trong meta.package: chạy sql/23_mining_schema.sql trước." % package_name)
    package_key = row[0]
    _log(ac, package_key, run_id, "START", "RUNNING", message="Bắt đầu ghi: " + ", ".join(tables))
    data = _connect(cfg, autocommit=False)
    counts = {}
    try:
        dc = data.cursor()
        for table, rows in tables.items():
            cols = TABLES[table]
            dc.execute("DELETE FROM mining.%s" % table)          # truncate-and-load: xóa hết rồi nạp lại
            if rows:
                sql = "INSERT INTO mining.%s (%s, run_id) VALUES (%s, %%s)" % (table, ", ".join(cols), ", ".join(["%s"] * len(cols)))
                dc.executemany(sql, [tuple(_py(r[c]) for c in cols) + (run_id,) for r in rows])
            counts[table] = len(rows)
        data.commit()
        total = sum(counts.values())
        _log(ac, package_key, run_id, "END", "SUCCEEDED", rows=total, duration_ms=int((time.time() - t0) * 1000),
             message="Đã ghi " + ", ".join("%s=%d" % kv for kv in counts.items()))
        return counts
    except Exception as e:
        data.rollback()
        msg = re.sub(r"(?i)(password|pwd)\s*=\s*\S+", r"\1=<ẩn>", str(e))
        _log(ac, package_key, run_id, "ERROR", "FAILED", duration_ms=int((time.time() - t0) * 1000), message="Lỗi, đã hoàn tác: " + msg)
        raise
    finally:
        data.close()
        audit.close()


def read_dw(sql):
    """Chạy một câu SELECT trên database chứa dw và trả về DataFrame.
    Dùng cùng tài khoản SQL_MINING_USER/SQL_MINING_PASSWORD (cần thêm quyền SELECT trên schema dw);
    database lấy từ SQL_DATABASE (nếu trống thì SQL_META_DATABASE)."""
    import pandas as pd
    cfg = _config(prefer="dw")
    conn = _connect(cfg, autocommit=True)
    try:
        cur = conn.cursor()
        cur.execute(sql)
        cols = [c[0] for c in cur.description]
        return pd.DataFrame.from_records(cur.fetchall(), columns=cols)
    finally:
        conn.close()


def frame_to_rows(df, rename=None, extra=None):
    """DataFrame -> danh sách dict theo tên cột bảng; rename đổi tên cột của DataFrame sang tên cột bảng; extra: cột thêm."""
    d = df.rename(columns=rename or {})
    out = d.to_dict("records")
    if extra:
        for r in out:
            r.update(extra(r) if callable(extra) else extra)
    return out
