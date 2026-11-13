"""Generate clearly synthetic example data. No Tor access and no live measurements."""
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

root=Path("data/demo")
root.mkdir(parents=True,exist_ok=True)

def dump(name,cols,rows):
    with (root/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

services=[dict(service_id=f"S{i:02}",name=f"SYNTHETIC-SERVICE-{i}",
               onion_url=f"http://{'abcde'[i-1]*56}.onion",official_source_url="SYNTHETIC-NOT-VERIFIED",
               category="DEMO_ONLY",approved="yes") for i in range(1,4)]
dump("services.csv",list(services[0]),services)
a=[];runs=[];results=[]
for day in range(1,4):
  ts=(datetime(2026,11,1,tzinfo=timezone.utc)+timedelta(days=day)).isoformat()
  session=f"DEMO-D{day}-AM"
  for i in range(1,4):
    reachable=(i+day)%4!=0
    a.append(dict(run_id=f"DEMOAV{day}",session_id=session,timestamp_utc=ts,
                  service_id=f"S{i:02}",reachable=reachable,http_ok=reachable,
                  http_status=200 if reachable else "",elapsed_seconds=round(i*.9+day*.4,2) if reachable else 30,
                  error_type="" if reachable else "ConnectTimeout",proxy="DEMO_NO_PROXY"))
  for qi in range(1,3):
    rid=f"DEMORB{day}Q{qi}"
    hits=[1,2] if (day+qi)%2==0 else [1,3]
    runs.append(dict(run_id=rid,session_id=session,query_id=f"Q{qi:02}",timestamp_utc=ts,
                     model="SYNTHETIC",run_status="completed",raw_line_count=len(hits),
                     approved_result_count=len(set(hits)),unapproved_skipped=0,notes="SYNTHETIC DEMO"))
    for rank,i in enumerate(hits,1):
      results.append(dict(run_id=rid,session_id=session,query_id=f"Q{qi:02}",timestamp_utc=ts,
                          model="SYNTHETIC",rank=rank,service_id=f"S{i:02}",onion_url=services[i-1]["onion_url"]))
dump("availability.csv",list(a[0]),a)
dump("robin_runs.csv",list(runs[0]),runs)
dump("robin_results.csv",list(results[0]),results)
print("Generated SYNTHETIC demo data only; never cite it as measured research.")
