
import hashlib
import json
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pyodbc


ROOT = Path(__file__).resolve().parent.parent
DBT_DIR = ROOT / "nyc_flights_dbt"
ARTIFACT = DBT_DIR / "target" / "run_results.json"

# Thay server nếu instance SQL Server của bạn thay đổi.
SERVER = r"DESKTOP-EF4Q034\SQLEXPRESS"
DATABASE = "NYCFlightsBI"
DRIVER = "ODBC Driver 18 for SQL Server"


def connect_db():
    return pyodbc.connect(
        f"DRIVER={{{DRIVER}}};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        "Trusted_Connection=yes;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;",
        autocommit=False,
        timeout=15,
    )


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_keys(cur):
    cur.execute("""
        SELECT package_key
        FROM meta.package
        WHERE package_name = 'dbt_nyc_flights'
    """)
    row = cur.fetchone()

    if row is None:
        raise RuntimeError(
            "Chưa đăng ký meta.package = dbt_nyc_flights. "
            "Hãy chạy SQL ở Bước 1."
        )

    package_key = row[0]

    cur.execute("SELECT status_key, status_code FROM meta.status")
    statuses = {code: key for key, code in cur.fetchall()}

    cur.execute(
        "SELECT event_type_key, event_code FROM meta.event_type"
    )
    events = {code: key for key, code in cur.fetchall()}

    for code in ("RUNNING", "SUCCEEDED", "FAILED"):
        if code not in statuses:
            raise RuntimeError(f"Missing status: {code}")

    for code in ("START", "END", "ERROR", "VALIDATION"):
        if code not in events:
            raise RuntimeError(f"Missing event type: {code}")

    return package_key, statuses, events


def register_flow(cur, package_key, unique_id, relation_name):
    # A deterministic name that fits VARCHAR(150).
    digest = hashlib.sha256(
        unique_id.encode("utf-8")
    ).hexdigest()[:16]

    readable = unique_id.split(".")[-1][:105]
    flow_name = f"dbt_{readable}_{digest}"

    source_name = unique_id[:260]
    target_table = (relation_name or "dbt_test")[:150]

    cur.execute("""
        SELECT data_flow_key
        FROM meta.data_flow
        WHERE flow_name = ?
    """, flow_name)

    row = cur.fetchone()
    if row is not None:
        return row[0]

    cur.execute("""
        INSERT INTO meta.data_flow (
            package_key,
            flow_name,
            source_name,
            target_table,
            load_mode
        )
        OUTPUT INSERTED.data_flow_key
        VALUES (?, ?, ?, ?, 'FULL')
    """,
        package_key,
        flow_name,
        source_name,
        target_table
    )

    return cur.fetchone()[0]


def write_event(
    cur, run_id, package_key, flow_key,
    event_key, status_key, message,
    rows_inserted=None
):
    cur.execute("""
        INSERT INTO meta.event_log (
            run_id,
            package_key,
            data_flow_key,
            event_type_key,
            status_key,
            event_at_utc,
            rows_inserted,
            message
        )
        VALUES (?, ?, ?, ?, ?, SYSUTCDATETIME(), ?, ?)
    """,
        run_id,
        package_key,
        flow_key,
        event_key,
        status_key,
        rows_inserted,
        message,
    )


def read_fresh_artifact(started_at):
    if not ARTIFACT.exists():
        return None

    # Prevent reading the previous invocation's artifact.
    modified_at = datetime.fromtimestamp(
        ARTIFACT.stat().st_mtime,
        timezone.utc,
    )

    if modified_at < started_at:
        return None

    with ARTIFACT.open("r", encoding="utf-8") as f:
        data = json.load(f)

    invocation_time = data.get(
        "metadata", {}
    ).get("invocation_started_at")

    if not invocation_time:
        return None

    parsed = datetime.fromisoformat(
        invocation_time.replace("Z", "+00:00")
    )

    if parsed < started_at:
        return None

    return data


def audit_dbt(command):
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    with connect_db() as conn:
        cur = conn.cursor()
        package_key, statuses, events = get_keys(cur)

        # Record start before executing dbt.
        write_event(
            cur, run_id, package_key, None,
            events["START"], statuses["RUNNING"],
            f"dbt command started: {' '.join(command)}"
        )
        conn.commit()

        print(f"\nAudit Run ID: {run_id}")

        try:
            proc = subprocess.run(
                ["dbt", *command],
                cwd=DBT_DIR,
                check=False,
            )
            exit_code = proc.returncode
        except Exception as exc:
            exit_code = 1
            execution_error = repr(exc)
        else:
            execution_error = None

        try:
            artifact = read_fresh_artifact(started_at)
        except (OSError, ValueError) as exc:
            artifact = None
            execution_error = (
                f"Could not read run_results.json: {exc}"
            )

        node_failures = False
        result_count = 0

        if artifact is not None:
            dbt_invocation_id = artifact.get(
                "metadata", {}
            ).get("invocation_id", "unknown")

            for result in artifact.get("results", []):
                unique_id = result["unique_id"]
                raw_status = str(result["status"]).lower()

                success = raw_status in ("success", "pass")
                node_failures |= not success

                status_key = (
                    statuses["SUCCEEDED"]
                    if success else statuses["FAILED"]
                )

                is_test = unique_id.startswith("test.")

                event_name = (
                    "ERROR" if not success
                    else "VALIDATION" if is_test
                    else "END"
                )

                flow_key = register_flow(
                    cur,
                    package_key,
                    unique_id,
                    result.get("relation_name")
                )

                adapter = result.get("adapter_response") or {}
                rows_affected = adapter.get("rows_affected")

                duration = result.get("execution_time")
                detail = result.get("message") or ""

                message = (
                    f"node={unique_id}; "
                    f"dbt_invocation={dbt_invocation_id}; "
                    f"status={raw_status}; "
                    f"duration_s={duration}; "
                    f"adapter_rows_affected={rows_affected}; "
                    f"details={detail}"
                )

                # Do not confuse rows_affected with
                # actual rows inserted into the warehouse.
                write_event(
                    cur, run_id, package_key, flow_key,
                    events[event_name], status_key,
                    message
                )

                cur.execute("""
                    UPDATE meta.data_flow
                    SET last_status_key = ?,
                        last_started_at_utc = ?,
                        last_finished_at_utc = ?,
                        last_rows_inserted = NULL
                    WHERE data_flow_key = ?
                """,
                    status_key,
                    started_at.replace(tzinfo=None),
                    utc_now(),
                    flow_key
                )

                result_count += 1

        succeeded = (
            exit_code == 0
            and not node_failures
            and artifact is not None
            and result_count > 0
        )

        final_status = (
            statuses["SUCCEEDED"]
            if succeeded else statuses["FAILED"]
        )

        final_event = (
            events["END"] if succeeded else events["ERROR"]
        )

        message = (
            f"dbt command={' '.join(command)}; "
            f"exit_code={exit_code}; "
            f"nodes_logged={result_count}; "
            f"error={execution_error or 'none'}"
        )

        write_event(
            cur, run_id, package_key, None,
            final_event, final_status, message
        )
        conn.commit()

        print("\nDBT AUDIT SUMMARY")
        print("------------------------------")
        print("Run ID:", run_id)
        print("Command:", " ".join(command))
        print("Nodes logged:", result_count)
        print("Status:", "SUCCEEDED" if succeeded else "FAILED")
        print("SQL Server table: meta.event_log")

        return 0 if succeeded else 1


if __name__ == "__main__":
    command = sys.argv[1:]

    if not command or command[0] not in (
        "run", "test", "build"
    ):
        print(
            "Usage: python scripts/run_dbt_audit.py "
            "{run|test|build} [dbt arguments]"
        )
        sys.exit(2)

    sys.exit(audit_dbt(command))
