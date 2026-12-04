"""Post-opening arithmetic on committed matrices. This command cannot award CEI qualification."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from .audit import require, strict_json

MATCHED = tuple(f"matched{i:02}" for i in range(24))
ARMS = ("learned","identity",*MATCHED,"label_free")
FAILURES = ("resource_exhausted","failed","incompatible")


def encoded(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def hash_field(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}",value) is not None


def identifier(value):
    return type(value) is str and 1 <= len(value) <= 128


def fields(obj, names):
    require(type(obj) is dict and set(obj)==set(names.split()),"unexpected or missing record fields")


def indexed(records):
    require(type(records) is list,"expected an ordered task list")
    by_id = {}
    for row in records:
        require(type(row) is dict and identifier(row.get("id")) and row["id"] not in by_id,"invalid or duplicate task")
        by_id[row["id"]] = row
    return by_id


def matrix(value, n):
    require(type(value) is list and len(value)==n and
            all(type(x) is int and 0 <= x < 1<<n for x in value),"invalid whole matrix")
    return value


def compare(out, truth, n, eligible):
    require(type(out) is dict and "status" in out,"missing arm status")
    if out["status"] in FAILURES:
        fields(out,"status")
        require((out["status"]=="incompatible") == (not eligible),"incompatibility differs from the allocation")
        return {"status":out["status"]}
    fields(out,"status matrix")
    require(eligible and out["status"]=="predicted","undeclared prediction disposition")
    rows = matrix(out["matrix"],n)
    errors = sum((x^y).bit_count() for x,y in zip(rows,truth))
    if not errors:
        return {"status":"exact"}
    i = next(i for i in range(n) if rows[i]!=truth[i])
    diff = rows[i]^truth[i]
    j = (diff & -diff).bit_length()-1
    return dict(status="refuted",errors=errors,counterexample=[i,j,(rows[i]>>j)&1,(truth[i]>>j)&1])


def score(allocation_raw, submission_raw, opening_raw, allocation_hash, submission_hash):
    require(digest(allocation_raw)==allocation_hash and digest(submission_raw)==submission_hash,
            "input differs from externally supplied commitment")
    allocation, sub, opening = map(strict_json, (allocation_raw,submission_raw,opening_raw))
    fields(allocation,"version packet_sha256 label_free_policy_sha256 tasks")
    require(allocation["version"]=="layout-score/1" and hash_field(allocation["label_free_policy_sha256"])
            and allocation["packet_sha256"]==digest((Path(__file__).resolve().parent.parent/
                    "distinction_009b/PACKET.sha256").read_bytes()),"wrong policy commitments")
    fields(sub,"allocation_sha256 tasks")
    fields(opening,"allocation_sha256 submission_sha256 tasks")
    require(sub["allocation_sha256"]==opening["allocation_sha256"]==allocation_hash and
            opening["submission_sha256"]==submission_hash,"unbound opening or submission")
    plan, predictions, answers = map(indexed,(allocation["tasks"],sub["tasks"],opening["tasks"]))
    require(plan and list(plan)==list(predictions)==list(answers),"changed evaluation scope or task order")
    counts=defaultdict(Counter)
    blocks=defaultdict(set)
    source_by_block={}
    per_task=[]
    for task,row in plan.items():
        fields(row,"id family block n compatible graph_sha256 observations_sha256")
        family,block,n,ok = row["family"],row["block"],row["n"],row["compatible"]
        require(identifier(family) and identifier(block) and type(ok) is bool and hash_field(row["graph_sha256"])
                and hash_field(row["observations_sha256"]),"invalid allocation metadata")
        require((ok and type(n) is int and 1<=n<=32) or (not ok and n is None),"incompatible graph scope")
        blocks[family].add(block)
        require(source_by_block.setdefault((family,block),row["observations_sha256"])==row["observations_sha256"],
                "different source in one block")
        pred, ans=predictions[task],answers[task]
        fields(pred,"id arms")
        fields(ans,"id matrix")
        fields(pred["arms"]," ".join(ARMS))
        truth=matrix(ans["matrix"],n) if ok else None
        require(ok or ans["matrix"] is None,"incompatible truth record")
        verdicts={}
        for arm in ARMS:
            out=pred["arms"][arm]
            result=compare(out,truth,n,ok)
            if arm=="identity" and out["status"]=="predicted":
                require(out["matrix"]==[1<<i for i in range(n)],"wrong identity control")
            verdicts[arm]=result
            counts[family][arm]+=int(result["status"]=="exact")
        counts[family]["tasks"]+=1
        per_task.append(dict(id=task,family=family,block=block,verdicts=verdicts))
    families={}
    means=Counter()
    for family,row in counts.items():
        accuracy={arm:Fraction(row[arm],row["tasks"]) for arm in ARMS}
        matched=sum(accuracy[a] for a in MATCHED)/len(MATCHED)
        effects={"learned_minus_matched":accuracy["learned"]-matched,
                 "learned_minus_label_free":accuracy["learned"]-accuracy["label_free"]}
        means.update(effects)
        families[family]=dict(tasks=row["tasks"],blocks=len(blocks[family]),correct={a:row[a] for a in ARMS},
                              mean_matched_accuracy=str(matched),**{k:str(v) for k,v in effects.items()})
    return dict(status="numerical_replay_only",custody_provenance="not_assessed",source_semantic_fidelity="not_assessed",
                meets_minimum_cohort_shape=len(families)>=3 and all(len(bs)>=4 for bs in blocks.values()),
                allocation_sha256=allocation_hash,submission_sha256=submission_hash,families=families,tasks=per_task,
                family_weighted_effects={k:str(v/len(families)) for k,v in means.items()})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("allocation","submissions","opening"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--allocation-sha256",required=True)
    parser.add_argument("--submission-sha256",required=True)
    a=parser.parse_args()
    print(json.dumps(score(a.allocation.read_bytes(),a.submissions.read_bytes(),a.opening.read_bytes(),
                           a.allocation_sha256,a.submission_sha256),indent=2))
