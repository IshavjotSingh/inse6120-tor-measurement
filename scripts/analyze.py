"""Member 3 - summarize actual or explicitly synthetic measurements, draw basic figures."""
import argparse
from pathlib import Path
from itertools import combinations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def load_optional(path):
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        print("Missing/empty input:", p)
        return pd.DataFrame()
    try:
        return pd.read_csv(p)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def bool_series(s):
    return s.astype(str).str.lower().str.strip().isin(["true", "yes", "1"])


def analyze(services, availability, runs, results, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    valid = services.copy()
    if not valid.empty:
        valid = valid[bool_series(valid["approved"])]
    approved_ids = set(valid["service_id"]) if not valid.empty else set()
    denom = len(approved_ids)
    print(f"Approved test universe: {denom} services")
    if not availability.empty:
        avail = availability[availability["service_id"].isin(approved_ids)].copy()
        avail["reachable_bool"] = bool_series(avail["reachable"])
        avail["elapsed_seconds"] = pd.to_numeric(avail["elapsed_seconds"], errors="coerce")
        out = []
        for sid, g in avail.groupby("service_id"):
            ok = g[g["reachable_bool"]]
            out.append(dict(service_id=sid, attempts=len(g), reachable=len(ok),
                            availability_pct=round(100*len(ok)/len(g), 2),
                            mean_success_latency_s=round(ok["elapsed_seconds"].mean(), 3)
                            if not ok.empty else None,
                            median_success_latency_s=round(ok["elapsed_seconds"].median(), 3)
                            if not ok.empty else None))
        df = pd.DataFrame(out)
        df.to_csv(outdir/"availability_by_service.csv", index=False)
        fig, ax = plt.subplots(figsize=(8.4, 4.1))
        ax.bar(df["service_id"], df["availability_pct"])
        ax.set(ylabel="Reachable attempts (%)", xlabel="Approved service ID",
               title="Observed availability by service", ylim=(0, 100))
        fig.tight_layout()
        fig.savefig(outdir/"figure_availability.png", dpi=160)
        plt.close(fig)
        succ = avail[avail["reachable_bool"] & avail["elapsed_seconds"].notna()]
        if not succ.empty:
            fig, ax = plt.subplots(figsize=(8.4, 4.1))
            ax.hist(succ["elapsed_seconds"], bins=min(10, max(3, len(succ))))
            ax.set(xlabel="Seconds to HTTP response headers", ylabel="Count",
                   title="Successful-response latency distribution")
            fig.tight_layout()
            fig.savefig(outdir/"figure_latency.png", dpi=160)
            plt.close(fig)
    if not runs.empty:
        finished = runs[runs["run_status"].astype(str).str.lower() == "completed"].copy()
        if not finished.empty:
            if results.empty:
                result_by_run = {}
                result_ids = {}
            else:
                results = results[results["service_id"].isin(approved_ids)].copy()
                result_by_run = {rid:g for rid,g in results.groupby("run_id")}
                result_ids = {rid:set(g["service_id"]) for rid,g in results.groupby("run_id")}
            rows = []
            for _, r in finished.iterrows():
                hit_ids = result_ids.get(r["run_id"], set())
                n = len(result_by_run[r["run_id"]]) if r["run_id"] in result_by_run else 0
                rows.append(dict(run_id=r["run_id"], session_id=r["session_id"],
                                 query_id=r["query_id"], model=r["model"],
                                 unique_approved_found=len(hit_ids),
                                 duplicates_within_approved=max(0, n-len(hit_ids)),
                                 discoverability_pct=round(100*len(hit_ids)/denom, 2)
                                 if denom else None))
            disc = pd.DataFrame(rows)
            disc.to_csv(outdir/"discoverability_by_run.csv", index=False)
            if denom:
                g = disc.groupby("query_id")["discoverability_pct"].mean()
                fig, ax = plt.subplots(figsize=(8.4,4.1))
                ax.bar(g.index, g.values)
                ax.set(title="Mean measured discoverability by predefined query",
                       ylabel="Approved services found (%)", xlabel="Query ID", ylim=(0,100))
                fig.tight_layout()
                fig.savefig(outdir/"figure_discoverability.png",dpi=160)
                plt.close(fig)
            overlap = []
            for query, grp in finished.groupby("query_id"):
                for (_, ra), (_, rb) in combinations(grp.iterrows(), 2):
                    if ra["session_id"] == rb["session_id"]:
                        continue
                    A=result_ids.get(ra["run_id"], set())
                    B=result_ids.get(rb["run_id"], set())
                    union=A|B
                    overlap.append(dict(query_id=query, run_a=ra["run_id"],
                                        run_b=rb["run_id"], intersection=len(A&B),
                                        union=len(union), jaccard=round(len(A&B)/len(union),3)
                                        if union else None))
            pd.DataFrame(overlap,columns=["query_id","run_a","run_b","intersection","union","jaccard"]).to_csv(
                outdir/"overlap_same_query.csv",index=False)
    print("Analysis complete:", outdir)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--services", default="config/services.csv")
    p.add_argument("--availability", default="data/availability.csv")
    p.add_argument("--robin-runs", default="data/robin_runs.csv")
    p.add_argument("--robin-results", default="data/robin_results.csv")
    p.add_argument("--outdir", default="results/real")
    a=p.parse_args()
    analyze(load_optional(a.services), load_optional(a.availability),
            load_optional(a.robin_runs), load_optional(a.robin_results), a.outdir)

if __name__ == "__main__":
    main()
