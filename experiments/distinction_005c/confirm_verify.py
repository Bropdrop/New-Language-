"""Independent rank selection, confirmation openings, decisions and all-length scoring."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_005a.audit import check
from experiments.distinction_005a.verify import fingerprint,read
from .audit import build,verify_coverage
from .verify import HERE,PLAN,opening,outcome,score


def verify_open(d):
    obj = read(d/"allocation.json")
    master = bytes.fromhex(obj["master"])
    old_tables = set(read(HERE/"evidence/allocation.json")["tables"])
    check(len(master)==32 and len(obj["rejected"])<32,"seed commitment")
    for k,pool in enumerate([*obj["rejected"],obj]):
        expected_seed = sha256(master+k.to_bytes(4,"big")).hexdigest()
        check(pool["seed"]==expected_seed and pool["salt"]==obj["salt"],"master seed derivation")
        if k<len(obj["rejected"]):
            with TemporaryDirectory() as tmp:
                td = Path(tmp)
                (td/"allocation.json").write_text(json.dumps(pool))
                (td/"commitment.json").write_text(json.dumps(dict(allocation_sha256=fingerprint(pool))))
                attempted = opening(td)
                check(not old_tables.isdisjoint(attempted),"discarded disjoint pool")
        else:
            check(old_tables.isdisjoint(opening(d)),"overlap with first cohort")
    files = [d/"freeze.json",d/"selections.jsonl",HERE/"CONFIRM_SOURCE.sha256",HERE/"CONFIRMATION.md"]
    digests = {p.name:sha256(p.read_bytes()).hexdigest() for p in files}
    check(obj["confirm_source"]==digests["CONFIRM_SOURCE.sha256"] and
          obj["confirm_protocol"]==digests["CONFIRMATION.md"],"commitment to policy")
    staged = ["experiments/distinction_005a/investigator.py","experiments/distinction_005b/learner.py",
              "experiments/distinction_005c/investigator.py","experiments/distinction_005c/strategy.py"]
    check(read(d/"decision_freeze.json")==dict(files=digests,staged=staged),"changed confirmation freeze")


def rank_plan(diag):
    rows,anchors,indices = {},{},set()
    for i,(s,k) in enumerate(diag):
        words = (s*2)
        h = Counter(int(words[j:j+7],2) for j in range(len(s)))
        a,first = anchors.setdefault(tuple(k),(i,h))
        if i==a:
            continue
        v = Counter({j:Fraction(first[j]-h[j]) for j in first.keys()|h.keys() if first[j]!=h[j]})
        while v:
            col = min(v)
            coef = v[col]
            if col not in rows:
                rows[col] = {j:q/coef for j,q in v.items()}
                indices.update((a,i))
                break
            for j,q in rows[col].items():
                v[j] -= coef*q
                if not v[j]:
                    del v[j]
        if len(rows)==32:
            return sorted(indices)
    raise ValueError("confirmation planning failure")


def confirmation(d,path):
    verify_open(d)
    result = score(d,path)
    diag = read(PLAN)["batches"][0]
    indices = rank_plan(diag)
    geom = build([diag[j] for j in indices])
    check(len(geom[0])==32,"missing independent edges")
    journal = list(map(json.loads,(d/"transcripts.jsonl").read_text().splitlines()))
    selected = list(map(json.loads,(d/"selections.jsonl").read_text().splitlines()))
    for i,(r,s) in enumerate(zip(result["reports"],selected,strict=True)):
        check(s["indices"]==indices,"incorrect public independent rows")
        ys = journal[3*i]["labels"]
        base,ext = verify_coverage(geom,[ys[j] for j in indices],s["coverage"])
        roles,expr = r["roles"],r["expressions"]
        p = expr.get(roles["extended40"])
        chosen = "base256" if roles["base256"] else "unresolved"
        if roles["base40"]:
            chosen = "base40"
        elif (base and r["witness"] and p and p["provenance"]["registered_new"]
              and p["provenance"]["effective_nonbase"] and
              (roles["base256"] is None or p["bits"]<len(roles["base256"]))):
            check(p["separates"],"ineffective measurement")
            chosen = "extended40"
        check(chosen==s["action"],"incorrect confirmation decision")
        r["confirmation"] = dict(selected=chosen,base40=outcome(expr.get(roles["base40"]),base),
                                  extended40=outcome(p,ext),base256=r["outcomes"]["base256"])
    result["independent_rows"] = 32
    result["rank_policy_syntax_coverage"] = [v for _,v in geom[1]]
    return result


if __name__=="__main__":
    print(json.dumps(confirmation(*map(Path,sys.argv[1:])),indent=2))
