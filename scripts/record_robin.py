"""Member 2 - whitelist Robin's manually reviewed URL-list results; no web requests."""
import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

RUN_FIELDS = ["run_id", "session_id", "query_id", "timestamp_utc", "model",
              "run_status", "raw_line_count", "approved_result_count",
              "unapproved_skipped", "notes"]
RESULT_FIELDS = ["run_id", "session_id", "query_id", "timestamp_utc", "model",
                 "rank", "service_id", "onion_url"]


def csv_append(path, fields, rows):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields)
        if not exists:
            wr.writeheader()
        wr.writerows(rows)


def host_only(url):
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in {"http", "https"}:
            return None
        host = parsed.hostname
        if host and host.lower().endswith(".onion"):
            return host.lower()
    except ValueError:
        return None
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--services", default="config/services.csv")
    p.add_argument("--queries", default="config/queries.csv")
    p.add_argument("--query-id", required=True)
    p.add_argument("--session-id", required=True)
    p.add_argument("--model", required=True, help="Actual model name/version used by Robin")
    p.add_argument("--input", default="", help="Approved human-reviewed URL list; one per line")
    p.add_argument("--status", choices=["completed", "failed"], required=True)
    p.add_argument("--notes", default="")
    p.add_argument("--runs-output", default="data/robin_runs.csv")
    p.add_argument("--results-output", default="data/robin_results.csv")
    a = p.parse_args()
    with open(a.services, encoding="utf-8-sig", newline="") as fh:
        srows = list(csv.DictReader(fh))
    allowed = {host_only(r.get("onion_url", "")): r["service_id"] for r in srows
               if str(r.get("approved", "")).lower().strip() in {"yes", "true", "1"}
               and host_only(r.get("onion_url", ""))}
    with open(a.queries, encoding="utf-8-sig", newline="") as fh:
        qrows = list(csv.DictReader(fh))
    valid_q = {r.get("query_id") for r in qrows
               if str(r.get("approved", "")).lower().strip() in {"yes", "true", "1"}}
    if a.query_id not in valid_q:
        p.error("Query ID not in approved queries.csv")
    if a.status == "completed" and not a.input:
        p.error("For completed search, provide --input, even if empty (0 results)")
    if a.status == "failed" and a.input:
        p.error("For failed search, do not pass --input")
    lines = []
    if a.input:
        lines = [line.strip() for line in Path(a.input).read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    now = datetime.now(timezone.utc).isoformat()
    run_id = f"RB-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:6]}"
    result_rows = []
    for rank, url in enumerate(lines, 1):
        sid = allowed.get(host_only(url))
        if sid:
            result_rows.append(dict(run_id=run_id, session_id=a.session_id,
                                    query_id=a.query_id, timestamp_utc=now,
                                    model=a.model, rank=rank, service_id=sid,
                                    onion_url=url))
    unique_hits = {x["service_id"] for x in result_rows}
    r = dict(run_id=run_id, session_id=a.session_id, query_id=a.query_id,
             timestamp_utc=now, model=a.model, run_status=a.status,
             raw_line_count=len(lines), approved_result_count=len(unique_hits),
             unapproved_skipped=len(lines)-len(result_rows), notes=a.notes)
    csv_append(Path(a.runs_output), RUN_FIELDS, [r])
    csv_append(Path(a.results_output), RESULT_FIELDS, result_rows)
    print(f"Saved Robin run {run_id}; approved unique hits={len(unique_hits)}; "
          f"unapproved skipped={r['unapproved_skipped']}. No websites were accessed.")


if __name__ == "__main__":
    main()
