# Immutable shared data contract (version 1)
All CSV files are UTF-8 with a header. `session_id` is an agreed window such as `D01-AM`, `D01-PM`, `D01-EVE`. All timestamps are ISO 8601 UTC (`Z` or `+00:00`). Missing numeric data should remain blank, not zero.

## config/services.csv
`service_id,name,onion_url,official_source_url,category,approved`
Use unique IDs S01, S02, etc. `approved` is yes/no; use only yes in experiments. `official_source_url` must be the legitimate organization web page confirming the onion address. No placeholder service is treated as approved.

## data/availability.csv (Member 1)
`run_id,session_id,timestamp_utc,service_id,reachable,http_ok,http_status,elapsed_seconds,error_type,proxy`
- `reachable`: True only when an HTTP status was received (including 404 and 500).
- `http_ok`: True only for status 200-399; False otherwise.
- `elapsed_seconds`: time until response headers or error, includes Tor overhead. For latency graphs, include only rows with reachable True.
- `error_type`: exception class on error, blank on response.
- `proxy`: SOCKS proxy URL, e.g. socks5h://127.0.0.1:9150.

## data/robin_runs.csv (Member 2)
`run_id,session_id,query_id,timestamp_utc,model,run_status,raw_line_count,approved_result_count,unapproved_skipped,notes`
- `run_status`: `completed` or `failed`. Only completed attempts enter discoverability denominators.
- `raw_line_count`: URLs listed in manually reviewed file; `approved_result_count` = distinct approved service IDs found.
- `unapproved_skipped`: URLs omitted because not matched to approved service list; do not examine unknown targets.
- `notes`: source investigation filename, engine health, changes in model, etc. No secrets.

## data/robin_results.csv (Member 2)
`run_id,session_id,query_id,timestamp_utc,model,rank,service_id,onion_url`
One row for each approved URL occurrence in a completed Robin run. If the same service appears twice, preserve both rows for duplicate analysis. `rank` is the order in the operator-reviewed text file, not necessarily a native search-engine rank.

## Output (Member 3)
`results/real/availability_by_service.csv`, `discoverability_by_run.csv`, `overlap_same_query.csv`, `figure_*.png`.

## Schema synchronization
Any field change needs all three members' approval and a version bump. Preserve original evidence separately; do not silently change old CSV headers. Add a README data-provenance note for each run.
