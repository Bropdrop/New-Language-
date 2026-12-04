"""Audit submitted learned and matched matrices from public packets before opening truth."""
import argparse
from itertools import permutations
import json
from pathlib import Path

from experiments.distinction_009b.layout.audit import census
from .audit import MAX_WORK, Exhausted, Meter, Support, matrix, require, strict_json, validate_graph
from .score import ARMS, MATCHED, digest, fields, hash_field, indexed, matrix as validate_matrix

PERMS=tuple(permutations(range(4)))


def recolour(body, perm):
    def digit(x):
        if not x:
            return 0
        offset=1 if x<=4 else 5
        return offset+perm[x-offset]
    return dict(body,moves=[[digit(d) for d in move] for move in body["moves"]])


def audit(allocation_raw, submissions_raw, load, ah, sh, budget=MAX_WORK):
    require(digest(allocation_raw)==ah and digest(submissions_raw)==sh,"wrong committed bytes")
    alloc,sub=map(strict_json,(allocation_raw,submissions_raw))
    fields(alloc,"version packet_sha256 label_free_policy_sha256 tasks")
    fields(sub,"allocation_sha256 tasks")
    require(sub["allocation_sha256"]==ah and alloc["version"]=="layout-score/1" and
            alloc["packet_sha256"]==digest((Path(__file__).resolve().parent.parent/"distinction_009b/PACKET.sha256").read_bytes())
            and hash_field(alloc["label_free_policy_sha256"]),"wrong frozen policies")
    planned,submitted=map(indexed,(alloc["tasks"],sub["tasks"]))
    require(planned and list(planned)==list(submitted),"incomplete submission cohort")
    def public(h):
        require(hash_field(h),"invalid public handle")
        raw=load(h)
        require(digest(raw)==h,"public packet mismatch")
        return strict_json(raw)
    sources={}
    tasks=[]
    num=0
    for key,meta in planned.items():
        fields(meta,"id family block n compatible graph_sha256 observations_sha256")
        record=submitted[key]
        fields(record,"id arms")
        arms=record["arms"]
        fields(arms," ".join(ARMS))
        require(type(meta["compatible"]) is bool,"invalid compatibility flag")
        if not meta["compatible"]:
            require(meta["n"] is None and all(out=={"status":"incompatible"} for out in arms.values()),"incompatible disposition")
            tasks.append(dict(id=key,status="externally_allocated_incompatible"))
            continue
        source_id=meta["observations_sha256"]
        if source_id not in sources:
            labels=public(source_id)
            support=Support(labels)
            (rank,best),counts,universe=census(labels)
            require(counts==support.by_arity,"source scope")
            sources[source_id]=dict(witness=support.witness,program=best,installed=best if support.witness else None,
                                    search_rank=rank if best is not None else None,compatible=sum(counts),universe=universe)
        body=sources[source_id]["installed"]
        g=public(meta["graph_sha256"])
        validate_graph(g)
        require(type(meta["n"]) is int and meta["n"]==g["n"],"wrong public graph size")
        identity=tuple(1<<i for i in range(g["n"]))
        bank={"identity":None,"learned":body}
        bank.update({arm:recolour(body,p) if body else None for arm,p in zip(MATCHED,PERMS)})
        cache={}
        deferred={}
        work=0
        for arm,p in bank.items():
            out=arms[arm]
            if out in ({"status":"failed"},{"status":"resource_exhausted"}):
                deferred[arm]="external failure receipt required"
                continue
            fields(out,"status matrix")
            require(out["status"]=="predicted","incorrect numerical disposition")
            rows=tuple(validate_matrix(out["matrix"],g["n"]))
            key_program=json.dumps(p,sort_keys=True)
            if key_program not in cache:
                meter=Meter(budget)
                try:
                    cache[key_program]=matrix(g,p,meter) if p else identity
                except Exhausted:
                    cache[key_program]=None
                work+=sum(meter.counters.values())
            if cache[key_program] is None:
                deferred[arm]="independent verifier exhausted"
            else:
                require(rows==cache[key_program],"submitted matrix differs from frozen arm "+arm)
                num+=1
        tasks.append(dict(id=key,verified=len(bank)-len(deferred),pending=deferred,graph_work=work))
    return dict(verified_arm_matrices=num,tasks=tasks,sources=sources,
                label_free_implementation="separate frozen-policy review required",
                source_truth_and_isolation="external verification required")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ("allocation","submissions","public_packets"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--allocation-sha256",required=True)
    cli.add_argument("--submission-sha256",required=True)
    cli.add_argument("--budget",type=int,default=MAX_WORK)
    a=cli.parse_args()
    def read_packet(h):
        return (a.public_packets/(h+".json")).read_bytes()
    print(json.dumps(audit(a.allocation.read_bytes(),a.submissions.read_bytes(),read_packet,
                           a.allocation_sha256,a.submission_sha256,a.budget),indent=2))
