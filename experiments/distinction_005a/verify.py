"""Independent scoring on private dynamics, frozen expressions, and exact evaluation domains."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
import sys

from .audit import (audit_plan,check,check_search,grouped,local_arrays,observations,
                    provenance,valid,windows)

HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_text())


def fingerprint(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()


def visibility(source):
    syntax = ast.parse(source)
    imports = set()
    for node in ast.walk(syntax):
        if isinstance(node,ast.ImportFrom):
            imports.add(node.module)
        if isinstance(node,ast.Import):
            imports.update(item.name for item in node.names)
        if isinstance(node,ast.Name):
            check(node.id not in ("open","exec","eval","__import__","compile"),"undeclared investigator I/O")
        if isinstance(node,ast.Attribute):
            check(not node.attr.startswith("__") and node.attr not in ("modules","path","argv"),"undeclared runtime access")
        if isinstance(node,ast.Constant) and type(node.value) is str:
            check(node.value not in ("11??1","1?1?1","111?1","1??11","11?11","1?111","11111"),"withheld motif literal")
    check(imports=={"collections","fractions","itertools","math","json","sys"},"undeclared investigator import")
    return sorted(imports)


def open_archive(d):
    private = read(d/"allocation.json")
    protocol = sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest()
    check(read(d/"commitment.json")=={"allocation_sha256":fingerprint(private)} and private["protocol_sha256"]==protocol,
          "allocation commitment")
    seed = bytes.fromhex(private["seed"])
    check(len(seed)==len(bytes.fromhex(private["salt"]))==32,"entropy lengths")
    used = set()
    for exp in ("004a","004c"):
        used.update(read(HERE.parent/("distinction_"+exp)/"evidence/allocation.json")["tables"])
    fixed = [0]*4
    for i in range(32):
        a,b,c,m,e = [(i>>j)&1 for j in range(5)]
        def local(x,y,z):
            return x^int(bool(y or z))
        bits = (a^b^c^m,local(local(a,b,c),local(b,c,m),local(c,m,e)),a^b^e,int(i==31))
        for j,bit in enumerate(bits):
            fixed[j] += bit*2**i
    draws,trials = [],[]
    while len(draws)<8:
        t = int(sha256(seed+len(trials).to_bytes(4,"big")).hexdigest()[:8],16)
        ok = t not in used and t not in draws+fixed
        trials.append([t,ok])
        if ok:
            draws.append(t)
    check(private["attempts"]==trials and private["tables"]==draws+fixed,"allocation selection")
    events = [json.loads(l) for l in (d/"transcripts.jsonl").read_text().splitlines()]
    check(len(events)==36,"incomplete journal")
    records = [events[i:i+3] for i in range(0,len(events),3)]
    paths = (d/"plan.json",d/"commitment.json",d/"transcripts.jsonl",HERE/"PROTOCOL.md",HERE/"SOURCE.sha256")
    expected = dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
                    staged_files={"investigator.py":sha256((HERE/"investigator.py").read_bytes()).hexdigest()},
                    submissions=[fingerprint(r[2]["submission"]) for r in records])
    check(expected==read(d/"freeze.json"),"changed proposal or stage")
    return draws+fixed,records


def certificate(t,p,w):
    valid(p)
    arrays,g = local_arrays(p)
    bits = [(t>>(i&31))&1 for i in range(256)]
    expected = grouped([p["divisor"]*bit for bit in bits])
    actual = grouped(arrays)
    values = [sum(g[j] for j in windows(s)) for s in w["states"]] if w else None
    return dict(provenance=provenance(p),feature_values=values,
                separates=bool(w and values[0]!=values[1]),all_length_identity=actual==expected,
                grouped_numerator=actual,oracle_times_divisor=expected,
                expression_bytes=len(json.dumps(p,separators=(",",":"),sort_keys=True).encode("ascii")),
                declaration_bits=0 if p["operator_table"] is None else 4),arrays,bits


def check_counts(hist):
    check(hist==[1<<n for n in range(1,17)],"incomplete reserved coverage")


def score(d,forecasts):
    imports = visibility((HERE/"investigator.py").read_text())
    tables,records = open_archive(d)
    plan = read(d/"plan.json")
    audit_plan(plan)
    reports,active = [],[]
    for t,record in zip(tables,records,strict=True):
        w = observations(t,plan["batches"],record)
        p = record[2]["submission"]
        valid(p)
        trace = record[2]["search"]
        dispositions = check_search(trace,p,w)
        n_query = sum(map(len,plan["batches"]))
        if trace["passes"]:
            check(trace["work"]["candidate_state_evaluations"]==dispositions["evaluated_programs"]*n_query and
                  trace["work"]["field_steps"]==dispositions["evaluated_steps"]*n_query,"candidate costs")
        r = dict(table=t,witness=w,status=p["status"],inherited_fit=trace["inherited_fit"],
                 search_work=trace["work"],dispositions=dispositions)
        reports.append(r)
        if p["status"]=="submitted":
            details,nums,bits = certificate(t,p,w)
            r.update(details,cases=[0]*16,errors=[0]*16,first_error=None)
            # All fitting data must match exactly, even for an overfit proposal.
            for batch,event in zip(plan["batches"],record[:2],strict=True):
                for (s,_),y in zip(batch,event["labels"],strict=True):
                    check(sum(nums[j] for j in windows(s))==y*p["divisor"],"incorrect observational fit")
            active.append((r,nums,bits,p["divisor"]))
    packet = Struct("<"+"q"*len(active))
    with forecasts.open("rb") as stream:
        for n in range(1,17):
            for i in range(1<<n):
                s = format(i,f"0{n}b")
                ids = windows(s)
                raw = stream.read(packet.size)
                check(len(raw)==packet.size,"incomplete reserved coverage")
                for (r,nums,bits,den),emitted in zip(active,packet.unpack(raw),strict=True):
                    check(sum(nums[j] for j in ids)==emitted,"public interpreter disagreement")
                    truth = sum(bits[j] for j in ids)
                    r["cases"][n-1] += 1
                    if emitted!=truth*den:
                        r["errors"][n-1] += 1
                        if r["first_error"] is None:
                            r["first_error"] = [s,emitted,den,truth]
        check(not stream.read(1),"extra predictions")
    for r,_,_,_ in active:
        check_counts(r["cases"])
        r["certified_repair"] = r["separates"] and r["all_length_identity"] and not any(r["errors"])
    def totals(group):
        return dict(worlds=len(group),witnesses=sum(bool(r["witness"]) for r in group),
                    certified_repairs=sum(r.get("certified_repair",False) for r in group),
                    all_length_exact=sum(r.get("all_length_identity",False) for r in group),
                    statuses=dict(Counter(r["status"] for r in group)),
                    categories=dict(Counter(r["provenance"]["category"] for r in group if "provenance" in r)))
    return dict(fresh=totals(reports[:8]),controls=totals(reports[8:]),reports=reports,
                investigator_imports=imports,queries_per_world=n_query,total_queries=len(tables)*n_query,
                finite_cases=len(active)*131070,reserved_cases=len(active)*(131070-(1<<15)-(1<<12)),
                forecast_sha256=sha256(forecasts.read_bytes()).hexdigest(),experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    print(json.dumps(score(*map(Path,sys.argv[1:])),indent=2))
