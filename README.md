# INSE 6120 - Tor onion-service measurement (group starter)

Team: Ishavjot (Member 1: availability), Aniket (Member 2: Robin), Sahaj (Member 3: analysis).

**Important:** This is a starter framework, not completed live research. `data/demo/` is **synthetic demonstration data** and must NEVER be reported as actual findings. No real onion addresses are supplied. Human verification of legitimate services is required before network requests.

## Shared experiment
1. The team verifies and approves a common list in `config/services.csv`; never use unknown onion sites.
2. The team freezes a common query list in `config/queries.csv`.
3. Ishavjot uses an independent local Tor SOCKS proxy and `scripts/check_availability.py` to write `data/availability.csv`.
4. Aniket uses Robin (https://github.com/apurvsinghgautam/robin), saves its investigations, manually records approved result URLs (one per line) and imports them via `scripts/record_robin.py`. This produces `data/robin_runs.csv` and `data/robin_results.csv`.
5. Sahaj uses `scripts/analyze.py` to generate metrics and graphs. Only successful-response latency belongs in latency distributions; timeouts are failures, not valid completed requests.

## Windows setup (PowerShell in VS Code)
```powershell
python --version
git --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
`python -m venv` creates the local environment. VS Code terminal commands use PowerShell.

## Run a fully offline demo immediately (Sahaj)
```powershell
.\.venv\Scripts\python.exe scripts\make_demo.py
.\.venv\Scripts\python.exe scripts\analyze.py --services data\demo\services.csv --availability data\demo\availability.csv --robin-runs data\demo\robin_runs.csv --robin-results data\demo\robin_results.csv --outdir results\demo
```
All demo records are made-up. Never present demo graphs as study results.

## Member 1: connectivity test (only after services approved)
Tor Browser usually offers SOCKS on 127.0.0.1:9150 when it is running; a separately installed tor service usually listens on 127.0.0.1:9050. Confirm the actual port using your system. SOCKS5H ensures onion hostname resolution occurs through Tor.
```powershell
.\.venv\Scripts\python.exe scripts\check_availability.py --dry-run --session-id PILOT-01
.\.venv\Scripts\python.exe scripts\check_availability.py --session-id PILOT-01 --proxy socks5h://127.0.0.1:9150
```
No URLs are included initially; the first command should report zero approved services until the team adds verified addresses. The script never follows redirects and does not download response bodies.

## Member 2: Robin Docker (PowerShell)
Robin's current official Docker image starts its own Tor process. Docker Desktop must be running. In the repository folder:
```powershell
docker pull apurvsg/robin:latest
New-Item -ItemType File -Name .env -Force
# Add one supported API key to .env; or configure local Ollama as documented by Robin.
# Do not commit .env to Git.
docker run --rm -v "${PWD}/.env:/app/.env" -v robin-investigations:/app/investigations --add-host=host.docker.internal:host-gateway -p 8501:8501 apurvsg/robin:latest
```
Visit http://localhost:8501. In the Robin sidebar verify Tor/search-engine health and LLM model connection before recording a run. Official instructions may change: https://github.com/apurvsinghgautam/robin

**Persistence note:** This command saves investigations in a Docker named volume, NOT in the local project directory. For exported JSON, use Robin's Past Investigations UI or an appropriately configured bind mount. The CSV import in this starter intentionally uses an operator-reviewed URL list; it does NOT claim to parse arbitrary Robin JSON schemas or automate Robin's interface.

To import a controlled query run, create a text file with **only whitelisted/approved .onion result URLs**, one per line. Make sure the Robin query completed. Example:
```powershell
.\.venv\Scripts\python.exe scripts\record_robin.py --query-id Q01 --session-id PILOT-01 --model PROVIDER_MODEL --input data\reviewed_urls.txt --status completed
```
The importer ignores URLs not on the approved list, so only benign approved services enter the dataset. It records an empty completed search as zero results, NOT as a failure. For an unsuccessful search use `--status failed` and do not treat it as a zero-result successful search. Always keep raw Robin investigation archives separately for provenance.

## Member 3: real analysis
```powershell
.\.venv\Scripts\python.exe scripts\analyze.py --services config\services.csv --availability data\availability.csv --robin-runs data\robin_runs.csv --robin-results data\robin_results.csv --outdir results\real
```
Running this before measurements exist prints which inputs are missing.

## Research definitions
- Reachable: an HTTP response status was received; 404/500 still indicates network reachability. `http_ok` separately means HTTP 200-399.
- Duration: wall-clock seconds until HTTP response headers (or failure/timeout), including circuit/proxy overhead, NOT a precise isolated server processing time.
- Availability: number of reachable attempts / number of attempted requests. State the observation window.
- Discoverability: approved services returned by Robin / number of approved services eligible for that run. NOT a claim about all Tor sites.
- Repetition: same approved list, query wording, model, timeouts, and run conditions; record deviations.
- Overlap: Jaccard similarity = |intersection of unique approved services| / |union| between repeated runs of SAME query.
- Freshness: only a **search visibility change proxy** (new/removed results) unless actual indexed-at timestamps can be verified.
- AI filtering: optional; accuracy requires independent manual labels / comparison baseline.

## Shared work rules
- Use a private GitHub repository and invite all three collaborators.
- Work in branches `member1-availability`, `member2-robin`, and `member3-analysis`, then make pull requests into `main`.
- Never commit `.env`, keys, full unreviewed scraped pages, user-identifying/private content, or unknown onion addresses.
- Use the exact CSV headers in `docs/DATA_DICTIONARY.md`; coordinate schema changes BEFORE merging.
- All timestamps are UTC ISO 8601; session IDs match across teammates (e.g. `D01-AM`).
- Confirm institutional policy and site permission/rate limits; no authentication bypass, exploitation, crawling illicit services, deanonymization, or aggressive scans.
- Review README and `docs/TEAM_HANDBOOK_SUMMARY.md` for handoffs and milestones.

## Links
- Original project proposal: team-provided INSE 6120 document.
- Robin official: https://github.com/apurvsinghgautam/robin
- Robin troubleshooting: https://github.com/apurvsinghgautam/robin/blob/main/TROUBLESHOOTING.md
- Tor official onion service directory: https://onion.torproject.org/
- GitHub team collaboration: https://docs.github.com/en/repositories
