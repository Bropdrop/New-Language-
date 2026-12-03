"""Independent replay and per-world certification. Imports no runner, planner or learner."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from struct import Struct
import sys

from .audit import (NEW, OLD, audit_attempts, audit_design, check, direct, expression,
                    target, truth_polynomial, windows)

HERE = Path(__file__).resolve().parent


def encoded(obj):
    return json.dumps(obj,separators=(",",":"),sort_keys=True).encode("ascii")


def hashed(data):
    return hashlib.sha256(data).hexdigest()


def load(directory, name):
    return json.loads((directory/name).read_text())


def allocation(obj):
    seed = bytes.fromhex(obj["seed"])
    check(len(seed)==len(bytes.fromhex(obj["salt"]))==32,"entropy fields")
    controls = [0,0,0]
    # Construct the last control by updating adjacent triples in two shrinking lists.
    for i in range(32):
        bits = [int(b) for b in f"{i:05b}"[::-1]]
        reduced = bits
        for _ in range(2):
            reduced = [a ^ int(bool(b or c)) for a,b,c in zip(reduced,reduced[1:],reduced[2:])]
        for j,result in enumerate((sum(bits[:4])%2,bits[0]!=bits[4],reduced[0])):
            controls[j] += int(result)*2**i
    fresh,attempts = [],[]
    while len(fresh)<8:
        candidate = int(hashlib.sha256(seed+len(attempts).to_bytes(4,"big")).hexdigest()[:8],16)
        accepted = candidate not in controls+fresh
        attempts.append([candidate,accepted])
        if accepted:
            fresh.append(candidate)
    check(obj["tables"]==fresh+controls and obj["attempts"]==attempts,"unfiltered allocation replay")
    check(obj["protocol_sha256"]==hashed((HERE/"PROTOCOL.md").read_bytes()),"protocol commitment")


def check_freeze(d):
    private = load(d,"allocation.json")
    allocation(private)
    check(load(d,"commitment.json")=={"allocation_sha256":hashed(encoded(private))},"allocation opening")
    lines = list(map(json.loads,(d/"transcripts.jsonl").read_text().splitlines()))
    check(len(lines)==33,"incomplete worlds")
    records = [lines[i:i+3] for i in range(0,33,3)]
    expected = {name:hashed((d/name).read_bytes()) for name in ("plan.json","commitment.json","transcripts.jsonl")}
    expected["PROTOCOL.md"] = hashed((HERE/"PROTOCOL.md").read_bytes())
    check(load(d,"freeze.json")==dict(files=expected,terminals=[hashed(encoded(r[2]["terminal"])) for r in records]),
          "changed freeze")
    return private["tables"], records


def validate(p):
    check(p["status"]=="submitted" and set(p)=={"status","witness","feature","prediction"},"proposal shape")
    for terms,names in ((p["feature"],NEW),(p["prediction"],OLD+("g",))):
        check(type(terms) is list and len(terms)<=16,"expression limit")
        check(all(type(t) is list and len(t)==2 and type(t[0]) is int and 0<abs(t[0])<=64 and
                  t[1] in names for t in terms),"forbidden expression")
        check(len({t[1] for t in terms})==len(terms),"repeated term")
    check([w for w,k in p["prediction"] if k=="g"]==([1] if p["feature"] else []),"extension weight")


def weights(p):
    validate(p)
    g = [0]*18
    for w,motif in p["feature"]:
        g[11+NEW.index(motif)] = w
    total = g.copy()
    for w,name in p["prediction"]:
        if name!="g":
            total[OLD.index(name)] = w
    return g,total


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def collision(witness, table):
    (s,y),(t,z) = witness
    check(s!=t and len(s)==len(t)==14 and not (set(s+t)-set("01")),"invalid witness")
    k,row = direct(s)
    other,other_row = direct(t)
    check(k==other,"false full-key collision")
    check((y,z)==(target(table,s),target(table,t)) and y!=z,"false witness outcomes")
    return k,row,other_row


def disclosures(table, plan, record):
    states,labels = [],[]
    for stage,field in enumerate(("diagnostic","completion")):
        event = record[stage]
        check(event["request"]["observe"]==plan[field] and set(event)=={"request","reply"},"observation schedule")
        check(set(event["request"])==({"observe","diagnosis"} if stage else {"observe"}),"observation interface")
        ys = [target(table,s) for s in plan[field]]
        check(encoded(ys)==encoded(event["reply"]),"false population disclosure")
        states.extend(plan[field])
        labels.extend(ys)
    first = len(plan["diagnostic"])
    keys = [direct(s)[0] for s in states[:first]]
    witness = next(([[states[i],labels[i]],[states[j],labels[j]]] for j in range(first) for i in range(j)
                    if keys[i]==keys[j] and labels[i]!=labels[j]),None)
    p = record[2]["terminal"]
    check(p["witness"]==record[1]["request"]["diagnosis"]==witness,"observed diagnosis provenance")
    rows = tuple(direct(s)[1] for s in states)
    audit_attempts(record[2]["attempts"],rows,labels,p)
    attempts = record[2]["attempts"]
    report = dict(table=table, observations=[first,len(states)-first], attempts=len(attempts),
                  dispositions=dict(Counter(a["status"] for a in attempts)),
                  fit_reduction_cells_proxy=sum(a["reduction_cells_proxy"] for a in attempts),
                  witness=witness, separated=False, status=p["status"])
    if p["status"]=="no_fit":
        return report,None
    g, coeff = weights(p)
    check([dot(coeff,row) for row in rows]==labels,"fit to disclosed observations")
    if witness:
        key,r,s = collision(witness,table)
        vals = [dot(g,r),dot(g,s)]
        report.update(witness_key=key, feature_values=vals, separated=vals[0]!=vals[1])
    report.update(feature=p["feature"],prediction=p["prediction"], feature_bytes=len(encoded(p["feature"])),
                  prediction_bytes=len(encoded(p["prediction"])), local_patterns_checked=32,
                  all_length_identity=expression(p)==truth_polynomial(table))
    return report,coeff


def verify_counts(splits):
    check([s["cases"] for s in splits]==[(1<<15)-2,(1<<17)-(1<<15)],"missing evaluation cases")


def verdicts(reports, tables, coeffs, forecasts):
    active = [(r,[(j,w) for j,w in enumerate(c) if w], [t>>j&1 for j in range(32)])
              for r,t,c in zip(reports,tables,coeffs,strict=True) if c is not None]
    packet = Struct("<"+"i"*len(active))
    for r,_,_ in active:
        r["splits"] = [dict(cases=0,errors=0,first_error=None) for _ in range(2)]
    with forecasts.open("rb") as stream:
        for n in range(1,17):
            for i in range(1<<n):
                state = format(i,f"0{n}b")
                ids = windows(state)
                _,row = direct(state)
                emitted = packet.unpack(stream.read(packet.size))
                for (r,terms,bits),actual in zip(active,emitted,strict=True):
                    pred = sum(w*row[j] for j,w in terms)
                    check(pred==actual,"public predictor implementation mismatch")
                    truth = sum(bits[j] for j in ids)
                    split = r["splits"][int(n>=15)]
                    split["cases"] += 1
                    if pred!=truth:
                        split["errors"] += 1
                        if split["first_error"] is None:
                            split["first_error"] = [state,pred,truth]
        check(not stream.read(1),"extra forecast cases")
    for r in reports:
        if "splits" in r:
            verify_counts(r["splits"])
            r["finite_exact"] = all(s["errors"]==0 for s in r["splits"])
            r["certified_extension"] = bool(r["witness"] and r["separated"] and r["finite_exact"])
        else:
            r.update(finite_exact=False,certified_extension=False)


def main(d, forecasts):
    tables,records = check_freeze(d)
    plan = load(d,"plan.json")
    audit_design(plan)
    reports, coeffs = zip(*(disclosures(t,plan,r) for t,r in zip(tables,records,strict=True)))
    verdicts(reports,tables,coeffs,forecasts)
    def totals(group):
        return dict(worlds=len(group), observed_collisions=sum(bool(r["witness"]) for r in group),
                    finite_exact=sum(r["finite_exact"] for r in group),
                    certified_extensions=sum(r["certified_extension"] for r in group),
                    old_only_exact=sum(r["finite_exact"] and not r["feature"] for r in group),
                    no_fit=sum(r["status"]=="no_fit" for r in group),
                    attempts=sum(r["attempts"] for r in group))
    result = dict(fresh=totals(reports[:8]),controls=totals(reports[8:]),reports=reports,
                  planning=plan["work"], forecast_sha256=hashed(forecasts.read_bytes()),
                  observations=sum(sum(r["observations"]) for r in reports),
                  finite_world_states=sum(s["cases"] for r in reports for s in r.get("splits",[])),
                  evaluator_cell_lookups=sum(n*(1<<n) for n in range(1,17))*sum(c is not None for c in coeffs),
                  experimental_model_calls=0,paid_inference_calls=0)
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
