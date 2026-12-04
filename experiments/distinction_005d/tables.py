"""Readable views of the verified exact-used and available-registry matrices."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys


def export(d):
    v = json.loads((d/"verification.json").read_text())
    panel = json.loads((d/"panel.json").read_text())
    outcomes = v["outcome_dictionary"]
    with (d/"registries.csv").open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["available gates","possible","impossible","unresolved","possible using every gate",
                         "certified possible tables (hex)"])
        for reg,exact,available in zip(v["ordered_registries"],v["exact_used"],v["available"],strict=True):
            counts = Counter(outcomes[i][0] for i in available)
            ids = [f"{t:08x}" for t,i in zip(v["world_order"],available) if outcomes[i][0]=="certified_possible"]
            writer.writerow([reg,*[counts[c] for c in ("certified_possible","certified_impossible","unresolved")],
                             sum(outcomes[i][0]=="certified_possible" for i in exact)," ".join(ids)])
    with (d/"worlds.csv").open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        header = ["table (hex)","origins"]
        for k in range(3):
            header.extend(f"at most {k}: {field}" for field in ("verdict","minimum bits","all cheapest paid sets"))
        writer.writerow(header)
        for row,task in zip(v["best_by_world"],panel,strict=True):
            cells = [f'{task["table"]:08x}'," / ".join(task["origins"])]
            for best in row["best_at_most"]:
                status,_,size = outcomes[best["outcome"]]
                cells.extend([status,size,json.dumps(best["all_optimal_used_sets"],separators=(",",":"))])
            writer.writerow(cells)


if __name__=="__main__":
    export(Path(sys.argv[1]))
