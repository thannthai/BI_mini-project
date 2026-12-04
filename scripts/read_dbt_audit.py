
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

# Locate the project root relative to this script
ROOT_DIR = Path(__file__).resolve().parent.parent

# Locate dbt artifact
default_path = (
    ROOT_DIR
    / "nyc_flights_dbt"
    / "target"
    / "run_results.json"
)
parser = argparse.ArgumentParser(description="Đọc kết quả chạy dbt từ run_results.json.")
parser.add_argument("artifact", nargs="?", type=Path, default=default_path)
path = parser.parse_args().artifact

if not path.exists():
    raise FileNotFoundError(
        f"Không tìm thấy file audit: {path}\n"
        "Hãy chạy dbt run trước khi đọc audit."
    )

with path.open("r", encoding="utf-8") as f:
    data = json.load(f)

meta = data["metadata"]

print("=" * 72)
print("DBT AUDIT REPORT")
print("=" * 72)

print("dbt version:", meta["dbt_version"])
print("Run ID:", meta["invocation_id"])

generated_at = datetime.fromisoformat(
    meta["generated_at"].replace("Z", "+00:00")
)

print(
    "Generated at (UTC):",
    generated_at.strftime("%Y-%m-%d %H:%M:%S")
)

print(
    "Total time:",
    round(data["elapsed_time"], 3),
    "seconds"
)

print("-" * 72)
print(
    f"{'MODEL':<25} "
    f"{'STATUS':<12} "
    f"{'ROWS':<8} "
    f"{'TIME (s)':<10}"
)
print("-" * 72)

for result in data["results"]:
    model = result["unique_id"].split(".")[-1]
    status = result["status"]

    rows = result.get(
        "adapter_response", {}
    ).get("rows_affected", "-")

    duration = round(
        result.get("execution_time", 0),
        3
    )

    print(
        f"{model:<25} "
        f"{status:<12} "
        f"{str(rows):<8} "
        f"{duration:<10}"
    )

print("=" * 72)
