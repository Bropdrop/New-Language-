"""Independent chronological reconstruction from certified table histories and eager paths."""
import hashlib
import json
from collections import Counter
from math import isqrt
from pathlib import Path
from experiments.distinction_007b import audit as b
from experiments.distinction_007c import verify as c
from .economics import LEARNERS

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parent/"distinction_007b/evidence/design.json"
ARMS = (*LEARNERS, "eager", "six", "mixture")
PROFILES = (*c.PROFILES, "flicker", "mixed")
HORIZONS = c.HORIZONS
require = b.check


def public():
    design = json.loads(DESIGN.read_bytes())
    (_, pool, weights, paths), _ = b.census(design)
    lens, fees = {}, {}
    for t in paths["minimax"]:
        logs = [paths[c.policy_name(j)][t] for j in range(9)]
        lens[t] = list(map(len,logs))
        fees[t] = [150*len(log) + c.conjunctions(t,tuple(log)) for log in logs]
    require(all(0 <= x < 4096 for row in fees.values() for x in row), "12-bit sheet overflow")
    return design, pool, weights, paths, lens, fees


def workload(profile, start):
    if profile in c.PROFILES:
        return c.contexts(profile,start)
    if profile == "flicker":
        return [start if t%16<8 else start^4 for t in range(512)]
    return [start if t < 177 or (t < 353 and (t-177)%16 >= 8) else start^4 for t in range(512)]


def best_threshold(history):
    # Scan every positive integer up to a representative of the all-stay decision.
    upper = 1 + max((g for g,d in history),default=0)
    def objective(h):
        return sum(d for g,d in history if h <= g)
    return min(range(1,upper+1),key=objective)


def audit_stream(record, truth, paths, lengths, fees, spread):
    """Verify before revealing the next assigned table to the reconstructed action rule."""
    rows, blocks = record["tasks"], record["blocks"]
    require(len(rows) == 512 and len(blocks) == 32, "stream coverage")
    meters = {a:Counter() for a in ARMS}
    inc = dict.fromkeys(ARMS,8)
    plans = dict(inc)
    histories = {a:[] for a in LEARNERS}
    latches = dict.fromkeys(LEARNERS,False)
    service_total = Counter()
    snapshots, released, options, threshold_events = {}, [], {}, []
    previous_winner = None
    max_potential = None
    interventions = Counter()
    for t, observed in enumerate(rows):
        block = t//16
        if t%16 == 0:
            # Price the previous opportunity only after all 16 outcomes are certified.
            scores = [sum(lengths[x][j] for x in released[-16:]) for j in range(9)]
            winner = scores.index(min(scores))
            group = int(previous_winner == winner)
            if t:
                previous_winner = winner
            for idx,a in enumerate(LEARNERS):
                if t and options[a][1] > 0:
                    cat,g,old,new = options[a]
                    change = 141 + sum(fees[x][new]-fees[x][old] for x in released[-16:])
                    histories[a].append((cat,g,0 if a=="masked" else change))
                hist = [(g,d) for cat,g,d in histories[a] if cat==group][-8:]
                h = best_threshold(hist)
                if t:
                    meters[a]["fit_work"] += (1+len({g for g,d in hist}))*(1+len(hist))
                g = scores[inc[a]] - scores[winner]
                plans[a] = winner if g >= h else inc[a]
                expected = [h,g,inc[a],winner if t else 8,group,plans[a]]
                require(len(blocks[block])==3 and blocks[block][idx]==expected,"unearned threshold or plan")
                options[a] = (group,g,inc[a],winner)
                latches[a] = False
                if a=="adaptive":
                    threshold_events.append(expected)
            for a,h in (("eager",1),("six",6)):
                if scores[inc[a]] - scores[winner] >= h:
                    plans[a] = winner

        actual = plans.copy()
        for a in ("adaptive","masked"):
            potential = service_total[a]-service_total["eager"]+141*(inc[a]!=inc["eager"])
            # ceil(sqrt(t+1)) by integer comparison, independent of the learner formula.
            root = isqrt(t+1)
            allowance = 141*(root + int(root*root < t+1))
            if plans[a]!=plans["eager"] and potential > allowance:
                latches[a] = True
            if latches[a]:
                actual[a] = plans["eager"]
            if actual[a]!=plans[a]:
                interventions[a] += 1
        require(len(observed)==len(ARMS), "missing comparator")
        x = truth[t]
        for j,a in enumerate(ARMS):
            key, table, log = observed[j]
            require(key==actual[a], "noncausal dispatch")
            q,terms = c.certify([table,log],x,paths[c.policy_name(key)][x])
            install = int(t==0 or key!=inc[a])
            meters[a].update(target_queries=q,target_terms=terms,target_releases=1,installs=install)
            service_total[a] += fees[x][key] + install*141
            inc[a] = key
        require(actual["masked"] == actual["eager"], "masked feedback benefit")
        released.append(x)
        potential = service_total["adaptive"]-service_total["eager"]+141*(inc["adaptive"]!=inc["eager"])
        bound = spread+282+allowance
        require(potential <= bound, "prefix protection")
        max_potential = potential if max_potential is None else max(max_potential,potential)
        if t+1 in HORIZONS:
            snapshots[t+1] = {a:m.copy() for a,m in meters.items()}
    return snapshots, threshold_events, dict(interventions), max_potential


def residences(record, truth, fees):
    results = {}
    for j,arm in enumerate(ARMS):
        actions = [r[j][0] for r in record["tasks"]]
        moves = [i for i in range(1,len(actions)) if actions[i-1]!=actions[i]]
        prof = Counter()
        for begin,end in zip(moves,moves[1:]+[len(actions)]):
            old,new = actions[begin-1],actions[begin]
            net = sum(fees[x][old] - fees[x][new] for x in truth[begin:end]) - 141
            if net < 0:
                prof["unprofitable"] += 1
                prof["deficit_ticks"] -= net
            else:
                prof["profitable" if net else "even"] += 1
        results[arm] = dict(prof)
    return results


def allocation(seed, profile, i, pool, weights):
    salt = hashlib.sha256(f"{seed}/{profile}".encode()).hexdigest()
    start = b.regimes(salt)[i]
    rules = [b.sample(pool,weights[z],seed,f"{profile}/{i}/t/{t}",1)[0]
             for t,z in enumerate(workload(profile,start))]
    return start,rules
