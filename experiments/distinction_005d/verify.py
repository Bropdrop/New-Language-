"""Replay the panel and all registry minima, with independent table-side certificates."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import json
import sys

from experiments.distinction_005a.audit import check, full_key, grouped, windows
from experiments.distinction_005b.verify import old_values
from .audit import Auditor,lower_bounds
from .semantics import decode,execute,polynomial

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_text())


def check_panel(panel,observations):
    origins = defaultdict(list)
    origins[1<<31].append("005B AND")
    origins[sum(((m&19).bit_count()%2)<<m for m in range(32))].append("005B sparse parity")
    for name in ("evidence","confirmation"):
        for i,t in enumerate(read(HERE.parent/"distinction_005c"/name/"allocation.json")["tables"]):
            origins[t].append(f"005C {name} {i+1}")
    for a in (1,2,4,7,8,11,13,14):
        for b in (1,2,4,7,8,11,13,14):
            if a==b:
                continue
            t = 0
            for i in range(32):
                original = [(i>>k)&1 for k in range(5)]
                z = original
                for gate in (a,b,a,b):
                    z = [(gate>>(v+2*w))&1 for v,w in zip(z[1:],original)]
                t += z[0]<<i
            origins[t].append(f"fold {a} {b}")
    check(panel==[dict(table=t,origins=o) for t,o in origins.items()],"panel coverage")
    expected = read(HERE.parent/"distinction_004c/evidence/plan.json")["states"][:12]
    expected += ["0"*15]+[format(m,"08b")[::-1]+"0"*7 for m in range(1,256,2)]
    check(observations["states"]==expected and len(set(expected))==141,"public states")
    for j in range(0,12,2):
        check(full_key(expected[j])==full_key(expected[j+1]),"false K collision")
    ids = [windows(s) for s in expected]
    witnesses = []
    for task,y in zip(panel,observations["labels"],strict=True):
        t = task["table"]
        check(all(type(z) is int for z in y) and y==[sum(t>>(i&31)&1 for i in row) for row in ids],
              "false observation")
        witnesses.append(next((j//2 for j in range(0,12,2) if y[j]!=y[j+1]),None))
    return witnesses


def verdict(wire,witness,complete,bound,audited):
    if wire is not None:
        if witness is not None and audited:
            check(bound is not None and bound<=len(wire),"impossible lower bound for witness")
        return ("certified_possible",wire,
                len(wire) if witness is not None and audited and bound==len(wire) else None)
    if witness is None or not (complete and audited):
        return "unresolved",None,None
    check(bound is None,"missing possible wire or modular collision")
    return "certified_impossible",None,None


def union(cells):
    fits = [v for v in cells if v[0]=="certified_possible"]
    if fits:
        best = min((v[1] for v in fits),key=lambda w:(len(w),w))
        optimal = all(v[0]=="certified_impossible" or v[2] is not None for v in cells)
        return "certified_possible",best,len(best) if optimal else None
    if any(v[0]=="unresolved" for v in cells):
        return "unresolved",None,None
    return "certified_impossible",None,None


@lru_cache(maxsize=1)
def small_rings():
    result = []
    for n in range(1,9):
        for m in range(1<<n):
            s = format(m,f"0{n}b")
            result.append((s,list(old_values(s).values()),windows(s)))
    return result


@lru_cache(maxsize=None)
def certify(t,wire):
    d,poly,_ = polynomial(wire)
    target = grouped([d*((t>>(i%32))&1) for i in range(256)])
    check(poly==target,"all-length polynomial mismatch")
    for s,old,ids in small_rings():
        check(execute(wire,s,old)==(sum(t>>(j&31)&1 for j in ids),0),"small-ring executable mismatch")
    return dict(table=t,wire=wire,divisor=d,grouped_numerator=poly,small_ring_cases=510)


def verify(d):
    panel,data,catalogue = [read(d/(f+".json")) for f in ("panel","observations","catalogue")]
    witnesses = check_panel(panel,data)
    check(witnesses==catalogue["witness_pair_indices"],"witness provenance")
    tables = [r["table"] for r in panel]
    checker = Auditor(data["states"],tables)
    regs = [reg for k in range(3) for reg in combinations(range(16),k)]
    exact,available,work,certs = {},{},[],{}
    for reg,row in zip(regs,catalogue["rows"],strict=True):
        check(row["registry"]==list(reg) and type(row["complete"]) is bool,"registry coverage")
        bounds,operations = lower_bounds(checker,reg)
        work.append(operations)
        exact[reg] = []
        for j,(w,t) in enumerate(zip(row["wires"],tables,strict=True)):
            if w is not None:
                check(decode(w)[0]==reg,"unused or unauthorized declaration")
                certs[t,w] = certify(t,w)
            exact[reg].append(verdict(w,witnesses[j],row["complete"],bounds[j] if bounds else None,bounds is not None))
        subsets = [s for s in exact if set(s)<=set(reg)]
        available[reg] = [union([exact[s][i] for s in subsets]) for i in range(len(tables))]
    states = sorted({v for matrix in (exact,available) for column in matrix.values() for v in column},key=repr)
    lookup = {v:i for i,v in enumerate(states)}
    tasks = []
    for j,t in enumerate(tables):
        best = []
        for k in range(3):
            subset = [r for r in regs if len(r)<=k]
            answer = union([exact[r][j] for r in subset])
            ties = [r for r in subset if answer[2] is not None and exact[r][j][2]==answer[2]]
            if answer not in lookup:
                lookup[answer] = len(states)
                states.append(answer)
            best.append(dict(outcome=lookup[answer],all_optimal_used_sets=ties))
        tasks.append(dict(table=t,best_at_most=best))
    return dict(ordered_registries=regs,world_order=tables,outcome_dictionary=states,
                exact_used=[[lookup[v] for v in exact[r]] for r in regs],
                available=[[lookup[v] for v in available[r]] for r in regs],
                best_by_world=tasks,independent_work=work,certificates=list(certs.values()),
                census_counts=dict(Counter(v[0] for col in available.values() for v in col)),
                distinct_observations=len(tables)*len(data["states"]),small_ring_comparisons=len(certs)*510,
                experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    d,out = map(Path,sys.argv[1:])
    out.write_text(json.dumps(verify(d),separators=(",",":"))+"\n")
