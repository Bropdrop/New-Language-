"""Post hoc replay of published graphs. Projection explicitly keeps truths outside preparation."""
import argparse
from collections import Counter
import json
from pathlib import Path

from experiments.distinction_009b.check_graph import semantic_library
from experiments.distinction_009b.layout.execute import matrix as forward_matrix
from experiments.distinction_009b.layout.transfer import rename
from itertools import permutations

from .audit import MAX_WORK, Support, classify, require
from .score import MATCHED, digest, encoded, score

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"distinction_009b"
PERMS=list(permutations(range(4)))


def old(name):
    return json.loads((PREVIOUS/"evidence"/name).read_bytes())


def key(row):
    return f'{row["family"]}/{row["block"]}/{row["kind"]}'


def save(folder,name,data):
    (folder/name).write_bytes(encoded(data))


def prepare(folder):
    archive=old("layouts.json")[:12]
    supports=[Support(b["observations"]) for b in archive]
    cases=[(key(r),r["family"],r["block"],r["graph"]) for r in old("layout-graphs.json")]
    plan=[]
    predicted=[]
    audits=[]
    costs=Counter()
    for id_,family,index,graph in cases:
        obs=archive[index-1]["observations"]
        plan.append(dict(id=id_,family=family,block=str(index),compatible=True,n=graph["n"],
                         graph_sha256=digest(encoded(graph)),observations_sha256=digest(encoded(obs))))
        body=archive[index-1]["submission"]["program"]
        report,_=classify(supports[index-1],graph)
        audits.append(dict(id=id_,audit=report))
        require(supports[index-1].witness and body in list(supports[index-1].programs()),"invalid archived installation")
        matrices={}
        def issue(arm,values):
            matrices[arm]=dict(status="predicted",matrix=list(values))
        bank={"learned":body,**{arm:rename(body,perm) for arm,perm in zip(MATCHED,PERMS)}}
        for arm,b in bank.items():
            values,counter=forward_matrix(graph,b)
            costs.update(counter)
            issue(arm,values)
        require(report.get("matrix")==matrices["learned"]["matrix"],"conditional prediction differs from archive")
        lib,eye=semantic_library(graph)
        weights=Counter(result for (_,op),result in lib.items() if op=="direct")
        issue("label_free",min(weights,key=lambda m:(-weights[m],m)))
        issue("identity",eye)
        predicted.append(dict(id=id_,arms=matrices))
    allocation=dict(version="layout-score/1",packet_sha256=digest((PREVIOUS/"PACKET.sha256").read_bytes()),
                    label_free_policy_sha256=digest((PREVIOUS/"layout/transfer.py").read_bytes()),tasks=plan)
    submissions=dict(allocation_sha256=digest(encoded(allocation)),tasks=predicted)
    for name,data in (("allocation.json",allocation),("submissions.json",submissions),("audit.json",audits)):
        save(folder,name,data)
    commitments={name:digest((folder/name).read_bytes()) for name in ("allocation.json","submissions.json","audit.json")}
    save(folder,"freeze.json",commitments)
    return dict(source_blocks=len(supports),distinct_replayed_replies=341*len(supports),
                source_filter_mask_intersections=sum(s.filter_work for s in supports),
                target_observations=0,forward_learned_and_24_matched_work=dict(costs))


def public_packets():
    # Project only the frozen public inputs from previously published development records.
    objects=[r["observations"] for r in old("layouts.json")[:12]]+[r["graph"] for r in old("layout-graphs.json")]
    return {digest(encoded(obj)):encoded(obj) for obj in objects}


def opened(folder):
    commitments=json.loads((folder/"freeze.json").read_bytes())
    require(all(digest((folder/n).read_bytes())==h for n,h in commitments.items()),"changed replay freeze")
    archive=old("layout-graphs.json")
    cases=[]
    for row in archive:
        g=row["graph"]
        library,_=semantic_library(g)
        m=tuple(map(tuple,row["matching"]))
        truth=library[m,"direct"]
        require(list(truth)==row["truth"],"incorrect development truth")
        cases.append(dict(id=key(row),matrix=list(truth)))
    opening=dict(allocation_sha256=commitments["allocation.json"],submission_sha256=commitments["submissions.json"],tasks=cases)
    report=score((folder/"allocation.json").read_bytes(),(folder/"submissions.json").read_bytes(),encoded(opening),
                 commitments["allocation.json"],commitments["submissions.json"])
    aggregates=Counter()
    aliases={"identity":"empty","label_free":"prior"}
    for record,prior in zip(report["tasks"],archive,strict=True):
        require(record["id"]==key(prior),"scope reordered")
        for arm,result in record["verdicts"].items():
            expected=prior["arms"][aliases.get(arm,arm)]
            require((result["status"]=="exact")==expected["exact"] and result.get("errors",0)==expected["errors"] and
                    result.get("counterexample")==expected["counterexample"],"changed archived outcome")
        aggregates[(prior["family"],prior["kind"],record["verdicts"]["learned"]["status"])]+=1
    save(folder,"opening.json",opening)
    save(folder,"scores.json",report)
    return {"/".join(k):v for k,v in sorted(aggregates.items())}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("phase",choices=["prepare","opened","export-public"])
    cli.add_argument("folder",type=Path)
    args=cli.parse_args()
    if args.phase=="export-public":
        args.folder.mkdir(parents=True,exist_ok=True)
        for h,raw in public_packets().items():
            target=args.folder/(h+".json")
            require(not target.exists() or target.read_bytes()==raw,"public packet already exists with different bytes")
            target.write_bytes(raw)
    else:
        print(json.dumps((prepare if args.phase=="prepare" else opened)(args.folder),indent=2))
