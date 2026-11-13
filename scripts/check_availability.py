"""Member 1 - single low-rate Tor reachability measurement of approved benign sites."""
import argparse
import csv
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import requests

FIELDS = ["run_id", "session_id", "timestamp_utc", "service_id", "reachable",
          "http_ok", "http_status", "elapsed_seconds", "error_type", "proxy"]


def is_allowed_url(url):
    parsed = urlparse(url)
    return (parsed.scheme in {"http", "https"} and parsed.hostname is not None
            and parsed.hostname.lower().endswith(".onion")
            and not parsed.username and not parsed.password)


def approved_services(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    allowed = []
    seen = set()
    for row in rows:
        if str(row.get("approved", "")).strip().lower() not in {"yes", "true", "1"}:
            continue
        url = (row.get("onion_url") or "").strip()
        sid = (row.get("service_id") or "").strip()
        if sid in seen or not sid or not is_allowed_url(url):
            raise ValueError(f"Invalid or duplicate approved service: {sid!r}. Verify list.")
        seen.add(sid)
        allowed.append((sid, url))
    return allowed


def append_rows(path, rows):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=FIELDS)
        if not exists:
            wr.writeheader()
        wr.writerows(rows)


def measure(sid, url, session_id, run_id, proxy, conn_timeout, read_timeout):
    now = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    row = dict(run_id=run_id, session_id=session_id, timestamp_utc=now,
               service_id=sid, reachable=False, http_ok=False, http_status="",
               elapsed_seconds="", error_type="", proxy=proxy)
    try:
        # SOCKS5H resolves onion names through Tor. Never follow redirects or download body.
        with requests.get(url, proxies={"http": proxy, "https": proxy},
                          timeout=(conn_timeout, read_timeout),
                          allow_redirects=False, stream=True) as response:
            row["http_status"] = response.status_code
            row["reachable"] = True
            row["http_ok"] = 200 <= response.status_code < 400
    except requests.RequestException as exc:
        row["error_type"] = type(exc).__name__
    row["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--services", default="config/services.csv")
    p.add_argument("--output", default="data/availability.csv")
    p.add_argument("--session-id", required=True, help="Shared ID e.g. D01-AM")
    p.add_argument("--proxy", default="socks5h://127.0.0.1:9150")
    p.add_argument("--connect-timeout", type=float, default=10)
    p.add_argument("--read-timeout", type=float, default=30)
    p.add_argument("--delay", type=float, default=5, help="Seconds between approved sites")
    p.add_argument("--dry-run", action="store_true", help="List eligible services only; no requests")
    args = p.parse_args()
    if not args.proxy.startswith("socks5h://"):
        p.error("Proxy must start with socks5h:// to prevent local onion DNS resolution")
    if min(args.connect_timeout, args.read_timeout) <= 0 or args.delay < 0:
        p.error("Timeouts must be > 0 and delay >= 0")
    allowed = approved_services(args.services)
    print(f"Approved services: {len(allowed)}. Session: {args.session_id}")
    if args.dry_run:
        for sid, url in allowed:
            print(sid, url)
        return
    if not allowed:
        print("No approved services. Team must populate and verify config/services.csv first.")
        return
    run_id = f"AV-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:6]}"
    rows = []
    for idx, (sid, url) in enumerate(allowed):
        if idx:
            time.sleep(args.delay)
        row = measure(sid, url, args.session_id, run_id, args.proxy,
                      args.connect_timeout, args.read_timeout)
        rows.append(row)
        print(f"{sid}: reachable={row['reachable']} status={row['http_status']} "
              f"elapsed={row['elapsed_seconds']}s error={row['error_type']}")
    append_rows(Path(args.output), rows)
    print("Wrote", args.output)


if __name__ == "__main__":
    main()
