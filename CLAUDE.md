# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project status

This is a university Business Intelligence mini project (team of 4, Windows machines). TV1 SSIS/staging delivery is in `ssis/`, `sql/`, `scripts/`, and `evidence/`. Read `docs/BAT_DAU_BAN_GIAO_TV1.md` and `HUONG_DAN_SETUP_VA_CHAY.md`. Two packages were verified with exit code 0 and no warnings. Audit v2 (`sql/12_quality_audit_v2.sql`) now follows outline R1-R5, with P1/P2 as supplementary checks: 30 PASS, 5 WARN, 0 FAIL. Real SSIS fault injection and retry passed on an isolated database clone; see `docs/KIEM_THU_LOI_VA_AUDIT_V2.md`. No `.dtsx` XML or raw CSV was edited. The repo still has no dbt project, Power BI model, or AI implementation. Expanded metadata/rule_key integration with TV4 and review by TV2 remain pending; see `docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md`.

Command available today (needs Python with pandas; prints Markdown to stdout, never writes to `data/`):

```bash
python3 scripts/profiling.py > profiling_output.md   # profiling_output.md is git-ignored
```

## Documents in `docs/`

| File | Purpose |
|---|---|
| `plan.md` | Decisions already made, draft topic/audiences/goals/business questions (Q1–Q8), 4-person work split, week 6–11 schedule, GenAI design, risks |
| `phan_cong.md` | Per-person task briefs for TV1–TV4 (report chapters, inputs, deliverables, reviewer, dependencies) |
| `report_outline.md` | Skeleton of the final report: every section with content, evidence needed, and target week; section 5.6 is the metadata/audit design |
| `data_profiling.md` | Data quality findings; every number comes from `scripts/profiling.py` |
| `report/` | `report.md` is the single source for the report draft (chapters 1–4 so far; later chapters are added after the team splits the work). Plan: finish and approve the content in Markdown, then convert once to Word, add screenshots and diagrams, and export PDF; after that Word is the only source. Red markers `**[Đề xuất]**` / `**[CẦN BỔ SUNG: …]**` show what is unapproved or missing. | One-off export `Bao_cao_Mini_Project_BI.docx` (chapters 1–4, for upload to Google Docs) was generated from `report.md` on the team's request; once the team edits it in Google Docs, that copy becomes the source and `report.md` is no longer updated. |
| `reference/` | Lesson 4 slides (data integration, metadata, audit) and a sample report `main.pdf` from another group: use it only for structure and presentation, never copy its content or topic |

## Architecture decisions (agreed, instructor approved)

- **SSIS** loads CSV → `staging`; **dbt** transforms `staging` → `dw` (the course calls this the DDS, Dimensional Data Store). There is no NDS layer.
- SQL Server schemas: `staging`, `dw`, and `meta` for ETL metadata and audit.
- **Metadata (`meta` schema)** follows lesson 4 slides 88–111; design is in `report_outline.md` section 5.6. The watermark and run log are reused from it: `meta.data_flow` holds status and the LSET/CET watermark (LSET = last successful extraction, CET = current extraction), `meta.event_log` holds every SSIS and dbt run (run id, object, status, rows, duration).
- **Star schema:** one fact `fact_flight` (one row per scheduled flight departure, 336,776 rows) and 7 dimensions. Rows that do not match a dimension get an `Unknown` member (`key = -1`) but keep the original codes (`dest_code`, `tailnum`) on the fact.
- **Incremental batches:** by month, watermark on `year/month/day` (New York time). Load weather before flights in each run; `airlines`, `airports`, `planes` load in full.

## Assignment requirements (from `2627.Yêu cầu.pdf`)

Build an end-to-end BI system with integrated Generative AI using this required stack:

1. **SSIS (ingestion):** package from source CSVs into a **Staging** area in SQL Server (the brief names Mage.ai; the instructor approved SSIS instead). It must:
   - run basic schema and data-quality checks;
   - support both **Full Load and Incremental Load** (simulate batches via a watermark/control table, since the dataset is static);
   - log run status, rows processed, and errors (SSISDB catalog or a custom log table);
   - be safely re-runnable (truncate-and-load or upsert, no duplicates on rerun).
2. **dbt (transformation):** Staging → Data Warehouse. It needs:
   - cleaning, standardisation, and integration models with clear dependencies;
   - **dbt tests** for data quality;
   - **dbt docs**.
3. **Data Warehouse:** SQL Server. Use a dimensional model (Star or Snowflake) with a defined business process, fact grain, facts, dimensions, and measures. All warehouse tables are loaded through dbt models.
4. **Power BI (.pbix):**
   - Semantic model: relationships, DAX measures, and hierarchies.
   - At least 2 dashboard pages: (1) Overview/descriptive, with KPIs, trends, distributions, and multi-dimensional filtering; (2) Diagnostic, with drill-down/drill-through and quantitative evidence for the contributing factors.
5. **Generative AI:**
   - An LLM produces summaries from KPIs and explains trends or anomalies.
   - Output must be **grounded in computed metrics and verifiable**, with no unsupported speculation.
   - Natural-language Q&A over the data is encouraged.
   - Chosen LLM: Google Gemini API (free tier). Keep the provider/model switchable via environment variables. The API key lives in `.env` and must never be committed. Free-tier limits are not published in the docs, so check them in Google AI Studio before relying on them.

Deliverables: a PDF report, source code (SSIS, dbt, SQL, AI component), the .pbix file, the Kaggle link plus setup and run instructions, and a demo video.

## Dataset: NYC flights 2013 (`data/`)

This is the `nycflights13` dataset. All flights departed from EWR, JFK, or LGA during 2013.

Source: https://www.kaggle.com/datasets/aephidayatuloh/nyc-flights-2013 (title "NYC Flights 2013", owner `aephidayatuloh`, license "Unknown", last updated 2019-05-15; per the Kaggle API metadata, the page itself could not be read). Profiling results are in `docs/data_profiling.md`, reproducible with `scripts/profiling.py`.

| File | Rows | Natural key | Notes |
|---|---|---|---|
| `nyc_flights.csv` | ~336.8k | (year, month, day, carrier, flight, origin, sched_dep_time) | Main fact source, 30 MB |
| `nyc_weather.csv` | ~26.1k | (origin, time_hour) | Hourly weather for the 3 origin airports |
| `nyc_planes.csv` | ~3.3k | tailnum | Aircraft attributes |
| `nyc_airports.csv` | ~1.5k | faa | Airport name, location, and timezone |
| `nyc_airlines.csv` | 16 | carrier | Carrier name |

Flight status (KPI definition, used consistently in dbt, DAX, and AI prompts): every flight falls in exactly one of four states. `cancelled` = `dep_time` is NA; `departed_no_arrival` = has `dep_time` but `arr_delay` is NA (do not call this "diverted", the data cannot confirm it); `late` = `arr_delay` >= 15 min; `on_time` = `arr_delay` < 15 min. The on-time rate uses flights with `arr_delay` as denominator; the cancellation rate uses all flights.

Data gotchas to handle in staging and dbt:
- Missing values appear as the literal string `NA`, not as empty fields. About 8.3k flights have `dep_time = NA`; treat these as **cancelled flights**.
- `dep_time`, `arr_time`, `sched_dep_time`, and `sched_arr_time` are local times stored as `HHMM` integers (for example `517` means 05:17). `arr_time` can be earlier than `dep_time` for overnight flights. `2400` appears and means midnight.
- `dep_time`/`sched_dep_time` are New York time, but `arr_time`/`sched_arr_time` are the **local time of the destination airport** (verified in `docs/data_profiling.md` §5.3: the gap `arr_time - dep_time - air_time` shifts by about 60 minutes per time zone). Use `airports.tz` to get an exact arrival instant.
- `time_hour` is an ISO UTC timestamp (`...Z`), but `year/month/day/hour` are local New York time. Join flights to weather on `(origin, time_hour)`, never on New York local hour: weather has 6 duplicate rows at 2013-11-03 01:00 (the hour repeated when daylight saving ends).
- `planes.year` is the aircraft **manufacture year**, which collides with `flights.year`, so rename it in staging.
- Some `tailnum` values in flights have no match in planes, and some `dest` codes have no match in airports. Do not use inner joins against those dimensions without handling unknown members.

## Working conventions
- Reply and write code comments in Vietnamese; keep variable, table, and column names in English
- NEVER modify the raw files in `data/`; write processed data elsewhere
- Every number in reports or AI summaries must come from code or a query, never estimated
- Always propose a plan and wait for my approval before creating code or folder structure
- After each step, verify results (row counts, passing tests) before moving on
- Do not hand-write .dtsx files; give step-by-step GUI instructions and SQL instead
