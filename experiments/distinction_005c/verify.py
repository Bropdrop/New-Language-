"""Evaluator-only independent decisions, assignment opening and scientific replay."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from experiments.distinction_005a.audit import audit_plan, check, observations
from experiments.distinction_005a.verify import fingerprint, read
from experiments.distinction_005b.semantics import ticket
from experiments.distinction_005b.verify import submission, finite
from .audit import build, verify_coverage

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"distinction_005a/evidence/plan.json"
POLICIES = ("base40","extended40","base256","reference")


def opening(d):
    a = read(d/"allocation.json")
    seed = bytes.fromhex(a["seed"])
    check(len(seed)==32 and len(bytes.fromhex(a["salt"]))==32 and
          read(d/"commitment.json")=={"allocation_sha256":fingerprint(a)} and
          a["protocol_sha256"]==sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest(),"allocation opening")
    used = set()
    for prior in ("004a","004c","005a","005b"):
        used.update(read(HERE.parent/("distinction_"+prior)/"evidence/allocation.json")["tables"])
    draws,chosen = [],[]
    for attempt in range(1024):
        h = sha256(seed+attempt.to_bytes(4,"big")).digest()
        if len(chosen)>=4:
            table = int(h[:4].hex(),16)
        else:
            gate = [1,2,4,7,8,11,13,14][h[0]&7]
            table = 0
            for word in range(32):
                value = word>>4
                for level in range(4):
                    cell = word>>(3-level)&1
                    value = ((gate>>(2*cell+value))&1) if (h[1]>>level)&1 else value^cell
                table |= value<<word
        keep = table not in used
        draws.append([table,keep])
        if keep:
            used.add(table)
            chosen.append(table)
        if len(chosen)==8:
            break
    check(a["tables"]==chosen and a["draws"]==draws and a["status"]=="allocated" and len(chosen)==8,
          "allocation selection")
    return chosen


def archive(d):
    tables = opening(d)
    lines = (d/"transcripts.jsonl").read_text().splitlines()
    check(len(lines)==3*len(tables),"session count")
    records = [[json.loads(v) for v in lines[i:i+3]] for i in range(0,len(lines),3)]
    paths = [PLAN,HERE/"PROTOCOL.md",HERE/"SOURCE.sha256",d/"commitment.json",d/"transcripts.jsonl"]
    check(read(d/"freeze.json")==dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
          staged=["experiments/distinction_005a/investigator.py","experiments/distinction_005b/learner.py",
                  "experiments/distinction_005c/investigator.py"],
          terminals=[fingerprint(r[-1]) for r in records]),"invalid freeze")
    return tables,records


def outcome(certificate, excluded):
    if certificate is None:
        return "certified_impossible" if excluded else "unresolved_search"
    check(not (certificate["exact"] and excluded),"success contradicts impossibility")
    return "certified_repair" if certificate["exact"] else "refuted_submission"


def review_search(terminal):
    for name in ("base_search","extended_search"):
        logs = terminal[name]
        expected = [None]
        if name=="extended_search":
            expected.extend(i for i in range(16) if i not in (0,6,10,12))
        check([v["table"] for v in logs]==expected,"incomplete proposer trace")
        check(sum(v.get("transitions",0) for v in logs)<=1_500_000,"search cap")
    base,ref = terminal["base40"],terminal["reference"]
    check(terminal["base256"]==(base or (ref if ref and len(ref["wire"])<=256 else None)),"raised comparator")


def score(d,forecasts):
    tables,records = archive(d)
    plan = read(PLAN)
    audit_plan(plan)
    batches = plan["batches"]
    geom = build(batches[0])
    reports, active = [],[]
    for i,(table,record) in enumerate(zip(tables,records,strict=True)):
        witness = observations(table,batches,record)
        terminal = record[2]
        review_search(terminal)
        base_excluded,ext_excluded = verify_coverage(geom,record[0]["labels"],terminal["coverage"])
        expressions, roles = {},{}
        for name in POLICIES:
            entry = terminal[name]
            roles[name] = None
            if entry is None:
                continue
            arm = "extended" if name=="extended40" else "base"
            limit = {"base40":40,"extended40":40,"base256":256,"reference":None}[name]
            ticket(entry,arm,limit)
            wire = entry["wire"]
            roles[name] = wire
            if wire not in expressions:
                expressions[wire] = submission(table,witness,entry,arm,"bounded" if limit==40 else "reference",
                                               batches,record,active)
        chosen = "unresolved"
        ext = expressions.get(roles["extended40"])
        if roles["base40"]:
            chosen = "base40"
        elif (witness and base_excluded and ext and ext["provenance"]["registered_new"] and
              ext["provenance"]["effective_nonbase"] and
              (roles["base256"] is None or ext["bits"]<len(roles["base256"]))):
            chosen = "extended40"
        elif roles["base256"]:
            chosen = "base256"
        check(chosen==terminal["action"],"operator selection")
        if chosen=="extended40":
            check(ext["separates"],"selected measurement fails witness")
        reports.append(dict(table=table,stratum="structured" if i<4 else "uniform",witness=witness,
                            base_excluded=base_excluded,extended_excluded=ext_excluded,
                            selected=chosen,roles=roles,expressions=expressions))
    finite(active,forecasts)
    for r in reports:
        proofs = [r["base_excluded"],r["extended_excluded"],False,False]
        r["outcomes"] = {name:outcome(r["expressions"].get(r["roles"][name]),exc)
                         for name,exc in zip(POLICIES,proofs,strict=True)}
    return dict(reports=reports,syntax_coverage=[v for _,v in geom[1]],worlds=len(tables),queries=897*len(tables),
                distinct_expressions_per_world_summed=len(active),executable_cases=131070*len(active),
                reserved_cases=94206*len(active),exact=sum(r["exact"] for r,*_ in active),
                forecast_sha256=sha256(forecasts.read_bytes()).hexdigest(),experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    print(json.dumps(score(*map(Path,sys.argv[1:])),indent=2))
