import argparse
import hashlib
import json
import os
import sys
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import yaml

from dbt.adapters.contracts.connection import Connection
from dbt.adapters.sqlserver.sqlserver_connections import SQLServerConnectionManager
from dbt.cli.main import dbtRunner
from dbt.config.profile import Profile, read_profile
from dbt.config.project import load_raw_project
from dbt.config.renderer import ProfileRenderer
from dbt.config.utils import parse_cli_vars
from dbt.flags import set_from_args


ROOT = Path(__file__).resolve().parent.parent
DBT_DIR = ROOT / "nyc_flights_dbt"
PACKAGE = "dbt_nyc_flights"
FACT_FAILURE_VAR = "_fact_failure_audit_run"
FACT_FAILURE_KEYS = {
    "assert_fact_dimension_mapping": "source_flight_key",
    "assert_flight_consistency": "flight_key",
}


def get_keys(cur):
    cur.execute("""
        INSERT INTO meta.package (package_name, description)
        SELECT ?, N'dbt transforms staging into Data Warehouse'
        WHERE NOT EXISTS (
            SELECT 1 FROM meta.package WITH (UPDLOCK, HOLDLOCK) WHERE package_name = ?
        );
    """, PACKAGE, PACKAGE)
    package_key = cur.execute(
        "SELECT package_key FROM meta.package WHERE package_name = ?", PACKAGE
    ).fetchone()[0]

    cur.execute("SELECT status_key, status_code FROM meta.status")
    statuses = {code: key for key, code in cur.fetchall()}
    cur.execute("SELECT event_type_key, event_code FROM meta.event_type")
    events = {code: key for key, code in cur.fetchall()}

    for code in ("RUNNING", "SUCCEEDED", "FAILED"):
        if code not in statuses:
            raise RuntimeError(f"Thiếu meta.status: {code}")
    for code in ("START", "END", "ERROR", "VALIDATION"):
        if code not in events:
            raise RuntimeError(f"Thiếu meta.event_type: {code}")

    return package_key, statuses, events


def register_flow(cur, package_key, unique_id, relation_name, load_mode):
    digest = hashlib.sha256(unique_id.encode("utf-8")).hexdigest()[:16]
    flow_name = f"dbt_{unique_id.split('.')[-1][:105]}_{digest}"
    cur.execute("""
        SELECT data_flow_key
        FROM meta.data_flow WITH (UPDLOCK, HOLDLOCK)
        WHERE flow_name = ?
    """, flow_name)
    row = cur.fetchone()
    if row is not None:
        return row[0]

    cur.execute("""
        INSERT INTO meta.data_flow (package_key, flow_name, source_name, target_table, load_mode)
        OUTPUT INSERTED.data_flow_key
        VALUES (?, ?, ?, ?, ?)
    """, package_key, flow_name, unique_id[:260], (relation_name or "dbt_test")[:150], load_mode)
    return cur.fetchone()[0]


def write_event(cur, run_id, package_key, flow_key, event_key, status_key, message,
                category=None, return_key=False):
    columns = "run_id, package_key, data_flow_key, event_type_key, status_key, event_at_utc, message"
    placeholders = "?, ?, ?, ?, ?, SYSUTCDATETIME(), ?"
    values = (run_id, package_key, flow_key, event_key, status_key, message)
    if category is not None:
        columns += ", event_category"
        placeholders += ", ?"
        values += (category,)
    output = "OUTPUT INSERTED.event_log_key" if return_key else ""
    cur.execute(f"INSERT INTO meta.event_log ({columns}) {output} VALUES ({placeholders})", *values)
    if return_key:
        return cur.fetchone()[0]


def archive_fact_failures(cur, event_log_key, audit_schema, suffix, rule_name):
    # Tên test và cột nằm trong whitelist. Escape tên schema cấu hình từ profile.
    schema = audit_schema.replace("]", "]]")
    failure_table = f"[{schema}].[{rule_name}_{suffix}]"
    key = FACT_FAILURE_KEYS[rule_name]
    cur.execute(f"""
        INSERT INTO meta.dbt_fact_test_failure (event_log_key, rule_name, flight_key, flight_date)
        SELECT ?, ?, {key}, MIN(flight_date)
        FROM {failure_table}
        GROUP BY {key}
    """, event_log_key, rule_name)
    count = cur.execute("""
        SELECT COUNT_BIG(*) FROM meta.dbt_fact_test_failure WHERE event_log_key = ?
    """, event_log_key).fetchone()[0]
    cur.execute(f"DROP TABLE {failure_table}")
    return count


def log_results(cur, run_id, package_key, statuses, events, target_db, started_at, invocation_id,
                results, batch, fact_capture):
    has_category = cur.execute("SELECT COL_LENGTH('meta.event_log', 'event_category')").fetchone()[0]
    failed = False
    fact_rows = 0
    for result in results:
        unique_id = result["unique_id"]
        status = result["status"].lower()
        success = status in ("success", "pass", "warn")
        failed |= not success
        is_test = unique_id.startswith("test.")
        fallback = "ERROR" if not success else "VALIDATION" if is_test else "END"
        event_key = events.get("DBT_TEST" if is_test else "DBT_MODEL", events[fallback])
        status_key = statuses["SUCCEEDED" if success else "FAILED"]
        incremental = unique_id == "model.nyc_flights_dbt.fact_flight" and batch
        load_mode = "INCREMENTAL" if incremental else "FULL"
        flow_key = register_flow(cur, package_key, unique_id, result.get("relation_name"), load_mode)
        adapter_rows = (result.get("adapter_response") or {}).get("rows_affected")
        detail = (
            f"target_database={target_db}; node={unique_id}; dbt_invocation={invocation_id}; "
            f"status={status}; duration_s={result.get('execution_time')}; "
            f"adapter_rows_affected={adapter_rows}; details={result.get('message') or ''}"
        )
        category = "mart" if has_category is not None and not is_test else None
        test_name = unique_id.removeprefix("test.nyc_flights_dbt.")
        archive = fact_capture is not None and test_name in FACT_FAILURE_KEYS and status in (
            "pass", "fail", "warn"
        )
        event_log_key = write_event(
            cur, run_id, package_key, flow_key, event_key, status_key, detail, category, return_key=archive
        )
        if archive:
            audit_schema, suffix = fact_capture
            fact_rows += archive_fact_failures(cur, event_log_key, audit_schema, suffix, test_name)
        cur.execute("""
            UPDATE meta.data_flow
            SET load_mode = ?, last_status_key = ?, last_started_at_utc = ?,
                last_finished_at_utc = SYSUTCDATETIME(), last_rows_inserted = NULL
            WHERE data_flow_key = ?
        """, load_mode, status_key, started_at, flow_key)
    return failed, fact_rows


def log_weather_rejects(cur, run_id, package_key, status_key, event_key, message):
    configured = cur.execute("""
        SELECT CASE WHEN OBJECT_ID('meta.dq_reject', 'U') IS NOT NULL
                     AND OBJECT_ID('meta.dq_rule', 'U') IS NOT NULL
                     AND COL_LENGTH('meta.event_log', 'rule_key') IS NOT NULL
                     AND COL_LENGTH('meta.event_log', 'event_category') IS NOT NULL
                    THEN 1 ELSE 0 END
    """).fetchone()[0]
    if not configured or event_key is None:
        return "R4 chưa ghi. Target cần metadata TV4 từ sql/17 và sql/18."

    cur.execute("""
        SELECT rule_key, TRY_CONVERT(FLOAT, threshold)
        FROM meta.dq_rule WITH (UPDLOCK, HOLDLOCK)
        WHERE rule_code = 'R4' AND valid_to IS NULL AND [status] = 'A' AND [action] = 'R'
          AND target_table = 'staging.weather' AND target_column = 'wind_speed'
    """)
    rules = cur.fetchall()
    if len(rules) != 1 or rules[0][1] != 200:
        return "R4 chưa ghi. Cần đúng một rule hoạt động với ngưỡng 200 mph như stg_weather."

    rule_key, threshold = rules[0]
    cur.execute("""
        INSERT INTO meta.dq_reject (rule_key, table_name, row_key, row_content, run_id)
        OUTPUT INSERTED.reject_key
        SELECT ?, 'weather', k.row_key,
               (SELECT w.* FOR JSON PATH, INCLUDE_NULL_VALUES, WITHOUT_ARRAY_WRAPPER), ?
        FROM staging.weather AS w
        CROSS APPLY (VALUES (CONCAT(w.origin, '|', CONVERT(VARCHAR(19), w.time_hour, 126), 'Z'))) AS k(row_key)
        WHERE w.wind_speed > ?
          AND NOT EXISTS (
              SELECT 1 FROM meta.dq_reject AS d WITH (UPDLOCK, HOLDLOCK)
              WHERE d.rule_key = ? AND d.table_name = 'weather' AND d.row_key = k.row_key
          )
    """, rule_key, run_id, threshold, rule_key)
    rejected = len(cur.fetchall())
    if rejected:
        cur.execute("""
            INSERT INTO meta.event_log (
                run_id, package_key, event_type_key, status_key, event_category,
                rule_key, rows_rejected, message
            )
            OUTPUT INSERTED.event_log_key
            VALUES (?, ?, ?, ?, 'DQ', ?, ?, ?)
        """, run_id, package_key, event_key, status_key, rule_key, rejected, message)
        event_log_key = cur.fetchone()[0]
        cur.execute("""
            UPDATE meta.dq_reject SET event_log_key = ?
            WHERE run_id = ? AND rule_key = ? AND table_name = 'weather'
        """, event_log_key, run_id, rule_key)
    return f"R4 new rows_rejected={rejected}"


def invoke_dbt(args, dbt_args, artifact_path, profile, dbt_vars):
    command = [
        args.command, *dbt_args, "--project-dir", str(DBT_DIR),
        "--profiles-dir", str(args.profiles_dir), "--profile", profile.profile_name,
        "--target", args.target, "--vars", dbt_vars, "--target-path", str(artifact_path.parent),
        "--write-json",
    ]
    result = dbtRunner().invoke(command)
    error = str(result.exception) if result.exception else None
    artifact = None
    if artifact_path.is_file():
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    return result.success, error, artifact


def audit_dbt(conn, args, dbt_args, profile, cli_vars):
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)
    target_db = profile.credentials.database
    artifact_path = DBT_DIR / "target" / "audit" / run_id / "run_results.json"
    cur = conn.cursor()
    actual_db = cur.execute("SELECT DB_NAME()").fetchone()[0]
    if actual_db.casefold() != target_db.casefold():
        raise RuntimeError(f"Kết nối trả về database {actual_db}, dự kiến {target_db}.")

    package_key, statuses, events = get_keys(cur)
    summary = f"command={args.command}; target={args.target}; target_database={actual_db}"
    fact_capture = None
    dbt_vars = args.vars
    if args.command in ("test", "build"):
        installed = cur.execute(
            "SELECT OBJECT_ID(N'meta.dbt_fact_test_failure', N'U')"
        ).fetchone()[0]
        if installed is not None:
            suffix = uuid.UUID(run_id).hex
            fact_capture = (f"{profile.credentials.schema}_dbt_test__audit", suffix)
            dbt_vars = yaml.safe_dump({**cli_vars, FACT_FAILURE_VAR: suffix})
        else:
            summary += "; fact_failure_capture=disabled (install sql/24_dbt_fact_test_failure.sql)"
    write_event(cur, run_id, package_key, None, events["START"], statuses["RUNNING"], summary)
    conn.commit()
    print(f"Audit run_id={run_id} | {summary}", flush=True)

    try:
        success, error, artifact = invoke_dbt(args, dbt_args, artifact_path, profile, dbt_vars)
    except (Exception, KeyboardInterrupt) as exc:
        success, error, artifact = False, str(exc), None

    invocation_id = None
    nodes_logged = 0
    fact_rows = 0
    dq_result = ""
    try:
        if artifact is not None:
            results = [
                r for r in artifact["results"] if r["unique_id"].startswith(("model.", "test."))
            ]
            invocation_id = artifact["metadata"]["invocation_id"]
            failed, fact_rows = log_results(
                cur, run_id, package_key, statuses, events, actual_db,
                started_at, invocation_id, results, bool(cli_vars.get("batch_start")), fact_capture,
            )
            nodes_logged = len(results)
            success = success and not failed
            if any(r["unique_id"] == "model.nyc_flights_dbt.stg_weather"
                   and r["status"] == "success" for r in results):
                dq_result = log_weather_rejects(
                    cur, run_id, package_key, statuses["SUCCEEDED"], events.get("DQ_REJECT"),
                    f"R4 wind_speed > 200 mph; target_database={actual_db}; dbt_invocation={invocation_id}",
                )
    except Exception as exc:
        conn.rollback()
        success, error, nodes_logged = False, f"Lỗi ghi audit: {exc}", 0
        fact_rows = 0

    success = success and nodes_logged > 0
    final_status = "SUCCEEDED" if success else "FAILED"
    final_event = "END" if success else "ERROR"
    detail = (
        f"{summary}; dbt_invocation={invocation_id}; nodes_logged={nodes_logged}; fact_failure_rows={fact_rows}; "
        f"error={error or ('none' if artifact else 'missing run_results.json')}; {dq_result}"
    )
    write_event(cur, run_id, package_key, None, events[final_event], statuses[final_status], detail)
    conn.commit()

    print(f"Audit {final_status} | {detail}")
    if artifact:
        print(f"Artifact: {artifact_path}")
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(
        description="Chạy dbt và ghi audit vào cùng database của target đã xác nhận.",
        allow_abbrev=False,
    )
    parser.add_argument("command", choices=("run", "test", "build"))
    parser.add_argument("--target", "-t", required=True)
    parser.add_argument("--expect-database", required=True)
    parser.add_argument("--profiles-dir", type=Path)
    parser.add_argument("--profile")
    parser.add_argument("--vars", default="{}")
    args, dbt_args = parser.parse_known_args()
    reserved = {"--project-dir", "--target-path", "--no-write-json", "--write-json", "--"}
    if any(arg.split("=")[0] in reserved for arg in dbt_args):
        parser.error("project-dir, target-path và write-json do wrapper quản lý.")

    local_profiles = DBT_DIR if (DBT_DIR / "profiles.yml").is_file() else Path.home() / ".dbt"
    args.profiles_dir = Path(
        args.profiles_dir or os.environ.get("DBT_PROFILES_DIR") or local_profiles
    ).expanduser().resolve()
    set_from_args(
        argparse.Namespace(PROJECT_DIR=str(DBT_DIR), PROFILES_DIR=str(args.profiles_dir)), None
    )
    cli_vars = parse_cli_vars(args.vars)
    if FACT_FAILURE_VAR in cli_vars:
        parser.error(f"{FACT_FAILURE_VAR} do wrapper quản lý.")
    renderer = ProfileRenderer(cli_vars)
    profile_name = args.profile or os.environ.get("DBT_PROFILE")
    if profile_name is None:
        profile_name = renderer.render_value(load_raw_project(str(DBT_DIR))["profile"])
    profile = Profile.from_raw_profiles(
        read_profile(str(args.profiles_dir)), profile_name, renderer, target_override=args.target
    )
    credentials = profile.credentials
    if credentials.type != "sqlserver":
        parser.error("Wrapper yêu cầu profile SQL Server.")
    if credentials.database.casefold() != args.expect_database.casefold():
        parser.error(f"Target {args.target} trỏ tới {credentials.database}, khác --expect-database.")

    connection = SQLServerConnectionManager.open(Connection("sqlserver", "dbt_audit", credentials))
    with closing(connection.handle) as conn:
        conn.autocommit = False
        return audit_dbt(conn, args, dbt_args, profile, cli_vars)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"Audit không hoàn tất: {exc}", file=sys.stderr)
        sys.exit(1)
