# Repository Guidelines

## Project Structure

- `data/` contains the five NYC flights source CSVs. `ssis/NYCFlights_ETL/` contains the Visual Studio solution and the full and incremental SSIS packages that load SQL Server staging.
- `sql/` contains numbered scripts for staging and metadata setup, incremental procedures, and validation. `scripts/` contains PowerShell and Python helpers for setup, execution, auditing, and fault testing.
- `nyc_flights_dbt/` contains staging models under `models/staging/`, warehouse dimensions and facts under `models/marts/`, and standalone SQL assertions under `tests/`. See `docs/` for handoff and reporting notes and `evidence/` for recorded runs.

## Build and Development

Follow [the setup guide](HUONG_DAN_SETUP_VA_CHAY.md) for SQL Server, `sqlcmd`, and the SSIS runtime. From the repository root in PowerShell:

- `.\scripts\setup_db.ps1 -Server '.\BI_LAB'` initializes the database. Use `-SqlcmdPath` if needed.
- `.\scripts\run_tv1.ps1 -Mode Full` reloads staging. Use `-Mode Incremental` to load the next month. Coordinate full loads on shared databases because they replace staging data.
- After loading staging, enter `nyc_flights_dbt/`. Configure a local profile using [the dbt run guide](HUONG_DAN_CHAY_THU_DBT_TV2.md), run `dbt debug` to check connectivity, and run `dbt build` to build and test in dependency order.

## Style and Naming

Match surrounding formatting. Use four spaces in Python and two spaces in dbt YAML. Use snake_case for dbt models with `stg_`, `dim_`, and `fact_` prefixes. Follow the numbered naming pattern for standalone SQL scripts. Keep local `profiles.yml` files, credentials, and generated dbt artifacts out of commits.

## Testing

Run `dbt test` against built models. Add generic checks such as `unique` and `not_null` in the relevant YAML and standalone assertions as `tests/assert_<condition>.sql`. For SSIS retry or recovery changes, run `python scripts/test_tv1_faults.py` from the root using the isolated database clone workflow described in [the fault-test guide](docs/KIEM_THU_LOI_VA_AUDIT_V2.md).

## Commits and Pull Requests

Commit each completed, verified change on the current branch before ending the task. Keep commits focused, stage only files related to the change, and leave local caches, credentials, and unrelated work out of the commit.

Use concise, action-oriented subjects. History includes `Add origin and destination airport dimensions` and scoped prefixes such as `feat(meta):`. In pull requests, describe affected pipeline stages, link related issues when available, and include validation results or relevant logs.

## Flag Issues in Requests

If a request contains a mistake, likely misunderstanding, conflicting instructions, or a concrete risk, tell the user promptly. Identify the issue, explain its likely impact, and suggest a correction or safer approach. Continue independent work where possible. Ask for clarification before taking a step if the unresolved issue could materially change the outcome or make the action unsafe.
