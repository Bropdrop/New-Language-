"""Check the scope of machine observations and summarize without requiring identical timing."""
import argparse
import json
from math import ceil
from pathlib import Path
from statistics import median


def summary(panel):
    rows = {}
    for arm in ("vce","wolf"):
        phases = {"dispatch":[],"publish":[]}
        wall,cpu,rss = [],[],[]
        for trial in ("first","second"):
            m = panel[trial][arm]
            whole = m["whole_process"]
            wall.append(round(whole["wall_ns"]/1e9,3))
            cpu.append(round(whole["user_seconds"]+whole["system_seconds"],3))
            rss.append(whole["peak_kib"])
            if min(m["database_bytes"])<=0 or any(a>262144 for a in m["database_bytes"]):
                raise ValueError("unbilled physical storage")
            for phase in phases:
                samples = m["boundary_ns"][phase]
                if len(samples)!=256 or min(samples)<=0:
                    raise ValueError("incomplete phase timings")
                phases[phase].extend(samples)
        traced = panel["traced"][arm]
        calls = traced["storage"]["calls"]
        if calls.get("fsync",0)+calls.get("fdatasync",0)<512 or min(calls[k] for k in ("pread64","pwrite64"))<=0:
            raise ValueError("missing observed I/O")
        rows[arm] = dict(wall_seconds=wall,cpu_seconds=cpu,peak_kib=rss,retained_bytes=traced["database_bytes"],
                         milliseconds_p50_p95={k:[round(median(v)/1e6,3),round(sorted(v)[ceil(.95*len(v))-1]/1e6,3)]
                                               for k,v in phases.items()},storage=traced["storage"])
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("panel",type=Path)
    args=parser.parse_args()
    print(json.dumps(summary(json.loads(args.panel.read_bytes())),indent=2))
