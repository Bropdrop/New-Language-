"""Independent schedule, observation, certificate, drift and economic replay."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from fractions import Fraction
from functools import cache
from pathlib import Path
from experiments.distinction_007b import audit as prior
from .prices import startup, invoice, sensitivity

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "distinction_007b"
HORIZONS = (64, 128, 129, 192, 256, 384, 512)
ARMS = ("never","always","matched","refresh","governed","eager","relabelled","oracle")
PROFILES = ("stable","single","returning","volatile")
ONLINE = ("governed","eager","relabelled")
require = prior.check


def contexts(profile, first):
    breaks = {"stable": [], "single": [177], "returning": [177,353],
              "volatile": list(range(47,512,47))}[profile]
    return [first ^ (4 if sum(b <= i for b in breaks)%2 else 0) for i in range(512)]


def policy_name(k):
    return str(k) if k < 8 else ("mixture" if k == 8 else "minimax")


@cache
def conjunctions(table, observed):
    terms = [q for q in prior.boundary(table) if table & (1 << q)]
    return sum(next((i for i,m in enumerate(terms,1) if m & (v//2) == m),len(terms))
               for v in observed)


def certify(entry, truth, path):
    table, trace = entry
    require(table == truth, "incorrect release")
    require(trace == path and all((truth >> (x//2) & 1) == x%2 for x in trace),
            "corrupt observation or wrong query")
    require(prior.hull(trace) == (table,table), "uncertified release")
    return len(trace), conjunctions(table, tuple(trace))


def check_batch(batch, rules, rows, source, minimax):
    require(len(batch["sessions"]) == 16, "missing source sessions")
    measurements = Counter()
    scores = [Fraction(1) for _ in rows]
    totals = [sum(w[t] for t in source) for w in rows]
    for entry, t in zip(batch["sessions"], rules, strict=True):
        queries, terms = certify(entry, t, minimax[t])
        measurements.update(source_queries=queries, source_terms=terms, source_releases=1)
        for i,w in enumerate(rows):
            scores[i] *= Fraction(w[t], totals[i])
    memory = scores.index(max(scores))
    require(batch["memory"] == memory, "unearned source choice")
    return memory, measurements


def online_choice(old, history, path_cost, hurdle):
    costs = [sum(path_cost[t][j] for t in history) for j in range(9)]
    best_cost = min(costs)
    if costs[old] - best_cost < hurdle:
        return old, costs
    return costs.index(best_cost), costs


def drift_metrics(schedule, decisions, expected):
    changes = [t for t in range(1,512) if schedule[t] != schedule[t-1]]
    records = []
    for start,end in zip(changes,changes[1:] + [512]):
        z, old = schedule[start], decisions[start-1]
        stale = old < 8 and expected[z][old] > expected[z][z]
        at = next((i for i in range(start,end) if decisions[i] != old),None)
        replacement = decisions[at] if at is not None else None
        records.append({"change":start, "context":z, "old":old, "stale":stale,
                        "latency":None if at is None else at-start, "new":replacement,
                        "improves":at is not None and expected[z][replacement] < expected[z][old]})
    return records


def independent(data):
    design = json.loads((OLD/"evidence/design.json").read_bytes())
    (source,target,rows,paths), _ = prior.census(design)
    names = [policy_name(k) for k in range(9)]
    depths = {t:[len(paths[k][t]) for k in names] for t in paths["minimax"]}
    expected = [[sum(w[t]*depths[t][j] for t in target) for j in range(9)] for w in rows]
    seed = data["seed"]
    require(len(seed) == 64 and len(bytes.fromhex(seed)) == 32, "bad allocation seed")
    require(data["arms"] == list(ARMS) and len(data["streams"]) == 32, "incomplete workload")
    starts = {a:startup(a,design,paths) for a in ARMS}
    snapshots = []
    changes = []
    for profile_id, profile in enumerate(PROFILES):
        group = data["streams"][8*profile_id:8*(profile_id+1)]
        initial = prior.regimes(hashlib.sha256(f"{seed}/{profile}".encode()).hexdigest())
        acquisitions = []
        for i,s in enumerate(group):
            require((s["profile"],s["stream"],s["initial"]) == (profile,i,initial[i]),
                    "allocated context mismatch")
            require(len(s["batches"]) == 4 and len(s["tasks"]) == 512, "incomplete stream")
            states = contexts(profile,initial[i])
            batches = []
            for j,batch in enumerate(s["batches"]):
                t = j*128
                material = prior.sample(source,rows[states[t]],seed,f"{profile}/{i}/s/{t}",16)
                batches.append(check_batch(batch,material,rows,source,paths["minimax"]))
            acquisitions.append(batches)
        for i,s in enumerate(group):
            states = contexts(profile,initial[i])
            meters = {a:Counter() for a in ARMS}
            last = dict.fromkeys(ARMS)
            internal = dict.fromkeys(ONLINE,8)
            seen = []
            actions = []
            switches = []
            for t,entries in enumerate(s["tasks"]):
                # Independent implementation constructs actions from completed history.
                scheduled = {"never":8, "oracle":states[t], "always":acquisitions[i][0][0],
                             "matched":acquisitions[(i+1)%8][0][0],
                             "refresh":acquisitions[i][t//128][0]}
                if t == 0:
                    meters["always"].update(acquisitions[i][0][1])
                    meters["matched"].update(acquisitions[(i+1)%8][0][1])
                if t % 128 == 0:
                    meters["refresh"].update(acquisitions[i][t//128][1])
                for a in ONLINE:
                    if t and t%16 == 0:
                        old = internal[a]
                        internal[a], costs = online_choice(old,seen[-16:],depths,1 if a=="eager" else 6)
                        if a == "governed" and internal[a] != old:
                            switches.append([t,old,internal[a],costs[old],costs[internal[a]]])
                    key = internal[a]
                    scheduled[a] = key ^ 1 if a == "relabelled" and key < 8 else key
                require(len(entries) == len(ARMS), "incomplete comparator")
                target_rule, = prior.sample(target,rows[states[t]],seed,f"{profile}/{i}/t/{t}",1)
                for a,entry in zip(ARMS,entries,strict=True):
                    k = scheduled[a]
                    require(entry[0] == k, "action inconsistent with prior observations")
                    queries, terms = certify(entry[1:],target_rule,paths[policy_name(k)][target_rule])
                    meters[a].update(target_queries=queries, target_terms=terms, target_releases=1,
                                     installs=int(k != last[a]))
                    last[a] = k
                seen.append(target_rule)
                actions.append(scheduled["governed"])
                if t+1 in HORIZONS:
                    snapshots.append((profile,i,t+1,{a:m.copy() for a,m in meters.items()}))
            changes.append({"profile":profile, "stream":i, "switch_log":switches,
                            "changes":drift_metrics(states,actions,expected)})
    results = {}
    for scope in (*PROFILES,"all"):
        series = {}
        for h in HORIZONS:
            subset = [m for p,i,k,m in snapshots if k==h and (scope=="all" or scope==p)]
            bills = {a:invoice(a,sum((s[a] for s in subset),Counter()),starts[a],len(subset),h)
                     for a in ARMS}
            series[str(h)] = bills
        results[scope] = series
    # Apportion each policy bank once across the 32 streams. Keep integer numerators.
    stream_bills = []
    for profile,i,h,meters in snapshots:
        if h == 512:
            totals = {}
            for a in ARMS:
                bill = invoice(a,meters[a],starts[a],1,h)
                shared = bill["bits"]["shipped"] + bill["work"]["preparation"]
                totals[a] = 32 * (bill["total_ticks"] - shared) + shared
            stream_bills.append({"profile":profile,"stream":i,"ticks_times_32":totals})
    return {"startup":starts, "prefixes":results, "primary_sensitivity":sensitivity(results["all"]["512"]),
            "stream_primary":stream_bills, "drift":changes, "units":32, "target_draws":16384, "physical_source_releases":2048,
            "arm_target_releases":131072,"experimental_model_calls":0,"paid_inference_calls":0,
            "independent_families":0}


def read_data(directory):
    data = json.loads(gzip.decompress((directory/"sessions.json.gz").read_bytes()))
    require(data["seed"] == (directory/"seed.txt").read_text().strip(), "seed substitution")
    return data


def check_report(result, archived):
    require(result == archived, "accounting or coverage mismatch")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path, nargs="?", default=HERE/"evidence")
    args = p.parse_args()
    result = independent(read_data(args.directory))
    check_report(result,json.loads((args.directory/"report.json").read_bytes()))
    print("Verified allocations, pre-query decisions, certificates, drift and cumulative costs.")


if __name__ == "__main__":
    main()
