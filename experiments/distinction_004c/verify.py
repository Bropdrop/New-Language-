"""Independent table, transcript, expression and prediction certification for 004C."""
from collections import Counter
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
from struct import Struct
import sys

from experiments.distinction_004a.audit import expression, windows
from experiments.distinction_004a.verify import encoded, hashed
from .audit import (HERE, MASKS, NEW, OLD, audit_plan, check_alternatives, check_universal,
                    coefficients, direct, dot, read, require, table_value)


def allocation(obj):
    seed = bytes.fromhex(obj["seed"])
    require(len(seed)==len(bytes.fromhex(obj["salt"]))==32,"seed/salt length")
    controls = [0]*5
    for i in range(32):
        b = [int(z) for z in f"{i:05b}"[::-1]]
        v = b
        for _ in range(2):
            v = [a ^ int(bool(m or c)) for a,m,c in zip(v,v[1:],v[2:])]
        flags = (sum(b[:4])%2,b[0]^b[4],v[0],b[0]*b[4]*(b[1:4] not in ([0,0,0],[1,1,0])),all(b))
        for j,bit in enumerate(flags):
            controls[j] += int(bit)*(1<<i)
    old = read(HERE.parent/"distinction_004a/evidence/allocation.json")["tables"][:8]
    draws,attempts = [],[]
    while len(draws)<8:
        t = int(sha256(seed+len(attempts).to_bytes(4,"big")).hexdigest()[:8],16)
        take = t not in old+draws+controls
        attempts.append([t,take])
        if take:
            draws.append(t)
    require(obj["attempts"]==attempts and obj["tables"]==draws+controls,"fresh allocation replay")
    require(obj["protocol_sha256"]==hashed((HERE/"PROTOCOL.md").read_bytes()),"protocol changed")


def archive(d):
    obj = read(d/"allocation.json")
    allocation(obj)
    require(read(d/"commitment.json")=={"allocation_sha256":hashed(encoded(obj))},"allocation opening")
    events = list(map(json.loads,(d/"transcripts.jsonl").read_text().splitlines()))
    require(len(events)==39,"world count")
    records = [events[i:i+3] for i in range(0,len(events),3)]
    files = {p.name:hashed(p.read_bytes()) for p in
             (d/"transcripts.jsonl",d/"plan.json",d/"commitment.json",HERE/"PROTOCOL.md",HERE/"SOURCE.sha256")}
    require(read(d/"freeze.json")==dict(files=files,submissions=[
        hashed(encoded(r[2]["submission"])) for r in records]),"changed joint freeze")
    return obj["tables"], records


def disclosed(t,states,record):
    witness = None
    for i,batch in enumerate((states[:12],states[12:])):
        event = record[i]
        q = {"observe":batch}
        if i:
            q["witness"] = witness
        require(encoded(event["request"])==encoded(q),"schedule or pre-completion diagnosis")
        ys = [table_value(t,s) for s in batch]
        require(encoded(event["labels"])==encoded(ys),"corrupted population")
        if not i:
            for j in range(0,12,2):
                a,b = batch[j:j+2]
                ka,ra = direct(a)
                kb,rb = direct(b)
                require(ka==kb,"unequal full K")
                if ys[j]!=ys[j+1] and witness is None:
                    witness = dict(states=[a,b],key=list(ka),populations=ys[j:j+2],contrast=[
                        x-y for x,y in zip(ra[-7:],rb[-7:])])
    return witness


def grammar(p,positive):
    for terms,names in ((p["feature"],NEW),(p["predictor"],OLD+("g",))):
        require(type(terms) is list and len(terms)<=16 and all(type(a) is list and len(a)==2 and
                type(a[0]) is int and 0<abs(a[0])<=64 and a[1] in names for a in terms),"invalid grammar")
        require(len({name for w,name in terms})==len(terms),"duplicate term")
    d = p["divisor"]
    require(type(d) is int and d in (1,2) and gcd(d,*(w for w,_ in p["predictor"]))==1,"invalid exact divisor")
    feature = p["feature"]
    use = [w for w,k in p["predictor"] if k=="g"]
    require(bool(feature)==positive and use==([1] if positive else []) and (not positive or d==1),"diagnostic grammar")
    require(len(p["coefficients"])==17 and all(type(v) is int and abs(v)<=64 for v in p["coefficients"]),
            "canonical coefficient contract")


def certify(t,p,witness,plan,fit_cells):
    grammar(p,witness is not None)
    true = coefficients(t)
    require(p["coefficients"]==true,"incorrect canonical vector")
    poly = expression(dict(feature=p["feature"],prediction=p["predictor"]))
    grouped = [poly.get(tuple(j for j in range(5) if m>>j&1),0) for m in MASKS]
    require(grouped==[p["divisor"]*x for x in true],"incorrect executable polynomial")
    require(p["fit_work"]==dict(systems=1,rank_reduction_cells=fit_cells,inverse_order=17,
            inverse_apply_products=289,exact_quotients=17,consistency_products=17*len(plan["states"])),"fit costs")
    feature_vals = None
    if witness:
        feature_vals = [sum(w*direct(s)[1][11+NEW.index(name)] for w,name in p["feature"]) for s in witness["states"]]
        require(feature_vals[0]-feature_vals[1]==witness["populations"][0]-witness["populations"][1],
                "witness separation")
    expr_bytes = len(encoded({key:p[key] for key in ("feature","predictor","divisor")}))
    return dict(status="certified",table=t,witness=witness,feature_values=feature_vals,canonical=true,
                emitted_numerator=grouped,divisor=p["divisor"],all_length_identity=True,
                feature_terms=len(p["feature"]),predictor_terms=len(p["predictor"]),
                feature_bytes=len(encoded(p["feature"])),expression_bytes=expr_bytes)


def coverage(counts,errors):
    require(counts==[1<<n for n in range(1,17)] and len(errors)==16,"incomplete finite domain")


def finite(accepted,forecasts):
    # Evaluate the emitted expression independently, retaining actual denominators.
    readers = []
    for t,p,r in accepted:
        terms = [(w,OLD.index(k)) for w,k in p["predictor"] if k!="g"]
        terms += [(w,11+NEW.index(k)) for w,k in p["feature"]]
        readers.append(([(t>>j)&1 for j in range(32)],terms,p["divisor"],r))
        r.update(cases_by_length=[0]*16,errors_by_length=[0]*16,first_error=None)
    packet = Struct("<"+"i"*len(readers))
    with forecasts.open("rb") as stream:
        for n in range(1,17):
            for i in range(1<<n):
                state = format(i,f"0{n}b")
                _,row = direct(state)
                words = windows(state)
                raw = stream.read(packet.size)
                require(len(raw)==packet.size,"incomplete finite domain")
                for (bits,terms,d,r),y in zip(readers,packet.unpack(raw),strict=True):
                    numerator = sum(w*row[j] for w,j in terms)
                    require(y*d==numerator,"predictor execution mismatch")
                    true = sum(bits[j] for j in words)
                    r["cases_by_length"][n-1] += 1
                    if y!=true:
                        r["errors_by_length"][n-1] += 1
                        if r["first_error"] is None:
                            r["first_error"] = [state,y,true]
        require(not stream.read(1),"extra forecasts")
    for _,_,r in accepted:
        coverage(r["cases_by_length"],r["errors_by_length"])


def verify(d,forecast):
    tables,records = archive(d)
    p = read(d/"plan.json")
    fit_cells = audit_plan(p)
    universal = check_universal(p)
    alternatives = check_alternatives(p,read(d/"alternatives.json"))
    reports,accepted = [],[]
    for t,rec in zip(tables,records,strict=True):
        w = disclosed(t,p["states"],rec)
        obj = rec[2]["submission"]
        if obj["status"]=="submitted":
            r = certify(t,obj,w,p,fit_cells)
            accepted.append((t,obj,r))
        else:
            require(obj["status"] in ("out_of_contract","inconsistent"),"invalid terminal")
            r = dict(table=t,status=obj["status"],reason=obj["reason"],witness=w)
        reports.append(r)
    finite(accepted,forecast)
    def summary(group):
        return dict(worlds=len(group),observed_obstructions=sum(r["witness"] is not None for r in group),
                    certified=sum(r["status"]=="certified" and not any(r["errors_by_length"]) for r in group))
    num = len(accepted)
    return dict(fresh=summary(reports[:8]),controls=summary(reports[8:]),reports=reports,
                universal=universal,alternatives=alternatives,submissions=len(records),systems=len(records),
                statuses=dict(Counter(r["status"] for r in reports)),population_observations=len(tables)*len(p["states"]),
                observation_cell_updates=len(tables)*sum(map(len,p["states"])),finite_predictions=num*131070,
                reserved_predictions=num*81918,finite_cell_updates=num*sum(n*(1<<n) for n in range(1,17)),
                forecasts_sha256=hashed(forecast.read_bytes()),experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    print(json.dumps(verify(*map(Path,sys.argv[1:])),indent=2))
