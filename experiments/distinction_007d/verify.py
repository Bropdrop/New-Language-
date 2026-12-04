"""Independently score committed or regenerated decisions and all-prefix cost guarantees."""
import argparse
import gzip
import json
from collections import Counter
from math import isqrt
from pathlib import Path
from experiments.distinction_007c.prices import sensitivity
from . import audit
from .economics import setup, bill

HERE = Path(__file__).resolve().parent


def read(directory):
    data = json.loads(gzip.decompress((directory/"sessions.json.gz").read_bytes()))
    audit.require(data["seed"] == (directory/"seed.txt").read_text().strip(), "wrong seed")
    return data


def report(data):
    seed = data["seed"]
    audit.require(len(bytes.fromhex(seed))==32 and data["arms"]==list(audit.ARMS)
                  and len(data["streams"])==48, "incomplete allocation")
    design,pool,weights,paths,lengths,fees = audit.public()
    spread = max(max(row)-min(row) for row in fees.values())
    extremum = next([x,row.index(min(row)),row.index(max(row))] for x,row in fees.items()
                    if max(row)-min(row)==spread)
    startups = {a:setup(a,design,paths,fees) for a in audit.ARMS}
    streams = []
    for idx,s in enumerate(data["streams"]):
        profile = audit.PROFILES[idx//8]
        i = idx%8
        start, truth = audit.allocation(seed,profile,i,pool,weights)
        audit.require((s["profile"],s["i"],s["initial"])==(profile,i,start), "wrong workload")
        snaps, events, guards, high = audit.audit_stream(s,truth,paths,lengths,fees,spread)
        history = [row[0] for row in events[1:]]
        behavior = {"threshold_histogram":dict(Counter(history)),
                    "threshold_changes":sum(a!=b for a,b in zip([1]+history,history)),
                    "learned_stays_vs_one":sum(0<g<h for h,g,*rest in events),
                    "plans_different_from_six":sum((g>=6)!=(g>=h) for h,g,*rest in events),
                    "threshold_stays_dispatched":sum(0<g<h and s["tasks"][16*j][0][0]==old
                                                    for j,(h,g,old,*rest) in enumerate(events)),
                    "guard_overridden_tasks":guards.get("adaptive",0)}
        streams.append({"profile":profile,"i":i,"behavior":behavior,"max_potential":high,
                        "residences":audit.residences(s,truth,fees),"snapshots":snaps})
    cohorts = {}
    for name, selected in (("primary",streams[:32]), ("stress",streams[32:])):
        count = len(selected)
        series = {}
        profile_deltas = Counter()
        wins = Counter()
        fixed_cost = startups["adaptive"]["extra_setup_ticks"]
        for h in audit.HORIZONS:
            bills = {a:bill(a,sum((s["snapshots"][h][a] for s in selected),Counter()),
                            startups[a],count,h) for a in audit.ARMS}
            adapted = bills["adaptive"]
            delta = adapted["total_ticks"] - bills["eager"]["total_ticks"]
            additive = adapted["incremental_learning_ticks"]
            root = isqrt(h)
            operating_bound = count*(spread+282+141*(root + (root*root<h)))
            blocks = (h+15)//16
            extra_cap = fixed_cost + count*(1024+10*blocks+16*h+(16+81)*(blocks-1))
            audit.require(delta <= additive+operating_bound and additive<=extra_cap, "full invoice bound")
            series[str(h)] = {"bills":bills, "adaptive_minus_eager":delta,"operating_delta":delta-additive,
                              "operating_bound":operating_bound,"full_bound":operating_bound+additive,
                              "ex_ante_full_bound":operating_bound+extra_cap}
        for s in selected:
            m = s["snapshots"][512]
            diff = (bill("adaptive",m["adaptive"],startups["adaptive"],1,512)["total_ticks"]
                    - bill("eager",m["eager"],startups["eager"],1,512)["total_ticks"])
            # Common infrastructure cancels; distribute the adaptive-only setup equally.
            numerator = (diff-fixed_cost)*count + fixed_cost
            s["charged_delta_numerator"] = numerator
            profile_deltas[s["profile"]] += numerator
            wins["wins" if numerator<0 else "losses" if numerator else "ties"] += 1
        audit.require(sum(profile_deltas.values())==count*series["512"]["adaptive_minus_eager"],
                      "shared setup allocation")
        cohorts[name] = {"prefixes":series,"stream_denominator":count,"per_stream_outcomes":dict(wins),
                         "profile_delta_numerators":dict(profile_deltas),
                         "sensitivity":sensitivity(series["512"]["bills"])}
    for s in streams:
        del s["snapshots"]
    return {"cohorts":cohorts,"streams":streams,"max_task_spread":spread,
            "spread_witness_table_low_high":extremum,"startup":startups,
            "checks":{"target_draws":48*512,"certified_arm_sessions":48*512*6,"source_queries":0,
                      "adaptive_prefixes":48*512,"independently_held_out_families":0,
                      "experimental_model_calls":0,"paid_inference_calls":0}}


def canonical(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory",type=Path,nargs="?",default=HERE/"evidence")
    args = p.parse_args()
    actual = report(read(args.directory))
    audit.require(canonical(actual)==(args.directory/"report.json").read_bytes(),"unreproduced report")
    print("Verified learned hurdles, releases, residence costs and eager-relative bounds.")


if __name__=="__main__":
    main()
