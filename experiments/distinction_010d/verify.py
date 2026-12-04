"""Independent scientific audit. No generator, learner, deployment checker or enumeration imports."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from . import independent as a

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def inventory(root,manifest):
    for line in manifest.read_text().splitlines():
        h,n=line.split("  ",1)
        a.check(sha256((root/n).read_bytes()).hexdigest(),h,"hash "+n)


def decision(d,rows,truth,role):
    cap=len(rows)
    if cap<16:
        a.check(d["status"],"insufficient observations","released without evidence")
        u,v=d["twins"]
        z=d["row"]
        a.check(0<=u<65536 and 0<=v<65536 and cap<=z<16 and ((u^v)>>z)&1,1,"invalid ambiguity")
        for x,y in rows:
            a.check(((u>>x)&1,(v>>x)&1),(y,y),"twins contradict receipts")
        return None
    ys=dict(rows)
    dim,mode=role
    if mode==3:
        a.check(d["status"],"beyond repair language","quartic release")
        a.check(a.odd(d["quartic"],4,ys),True,"false quartic certificate")
        return None
    a.check(d["status"],"proposed","unjustified refusal")
    pg=d["program"]
    a.check((len(pg["sensors"]),pg["mode"]),(dim,("affine","product","poly")[mode]),"unnecessary or inadequate machinery")
    out=sum(a.ev(pg,x)<<x for x in range(16))
    a.check(out,truth,"wrong predictions")
    for x,y in d["hidden"]:
        a.check(x%4==y%4 and ys[x]!=ys[y],True,"false hidden collision")
    a.check(len({x^y for x,y in d["hidden"]}),(0,1,3)[dim],"insufficient hidden lower bound")
    witness=d["nonlinearity"]
    if mode==0:
        a.check(witness,None,"extra proof")
    elif "polar" in witness:
        a.check((mode,set(witness["polar"])),(2,{x for x in range(16) if x.bit_count()<=2}),"polar witness scope")
    else:
        k=2 if mode==1 else 3
        a.check(a.odd(witness["square" if mode==1 else "cube"],k,ys),True,"false nonlinear witness")
    return out


def audit(folder,prices,gate_results):
    inventory(folder,folder/"freeze.sha256")
    seed=(folder/"seed.txt").read_text().strip()
    a.check(sha256(bytes.fromhex(seed)).hexdigest(),(folder/"commitment.txt").read_text().strip(),"allocation commitment")
    books=a.catalogue()
    tasks=a.allocation(seed,books)
    a.check(tasks,read(folder,"opening.json"),"allocation opening")
    raw=read(folder,"receipts.json")
    subs=read(folder,"submissions.json")
    a.check((len(raw),len(subs),len(gate_results)),(66,66,66),"session scope")
    old=[t for t in range(65536) if (lambda q:q[0]<=1 and q[1]<=1)(a.classify(t))]
    a.check(len(old),352,"inherited scope")
    refs=read(folder,"comparators.json")
    a.check(len(refs),len(tasks),"reference coverage")
    results=[]
    for i,(group,truth) in enumerate(tasks):
        role=a.classify(truth)
        for off,cap in enumerate((9,15,16)):
            j=3*i+off
            expect=[[x,truth>>x&1] for x in range(cap)]
            sid=f"{i}/{cap}"
            a.check(raw[j],dict(id=sid,rows=expect),"observation provenance")
            a.check(subs[j]["id"],sid,"wrong investigator")
            sub=subs[j]["payload"]
            carried=a.check_prefix(sub,expect,old)
            value=decision(sub["decision"],expect,truth,role)
            a.check(gate_results[j],value,"release gate disagreement")
            if off<2:
                a.check(sub["trace"],subs[j+2-off]["payload"]["trace"][:cap],"cap regression")
        earliest=next((q for q in range(1,17) if not any((z^truth)&((1<<q)-1)==0 for z in old)),None)
        a.check(refs[i]["raw"]["program"],truth,"raw memory")
        attempts=evals=0
        expected=None
        for g,book in enumerate(books):
            for params,t in book:
                attempts+=1
                delta=t^truth
                evals+=16 if not delta else (delta&-delta).bit_length()
                if not delta:
                    expected=[g,params]
                    break
            if expected is not None:
                break
        a.check(refs[i]["catalogue"],dict(program=expected,work=dict(descriptions_tried=attempts,generator_evaluations=evals)),
                "catalogue synthesis and search")
        results.append(dict(group=group,table=truth,hidden_dimension=role[0],mode=("affine","product","poly","outside")[role[1]],
            inherited=truth in old,earliest_possible_exclusion=earliest,first_carried_exclusion=carried,
            nine_excludes="exclusions" in sub["nine"],nine_counterexample=sub["first_refutation"],
            decision=sub["decision"],released=value,catalogue_fit=expected is not None))
    prior=read(ROOT/"experiments/distinction_010c/evidence","controls.json")
    history={}
    for i,key in ((16,"two hidden bits"),(17,"degree three")):
        previous=prior[key]
        a.check(previous["truth"],results[i]["table"],"historical table identity")
        delta=previous["conditional_fit"]^previous["truth"]
        a.check(previous["first_refuting_row"],(delta&-delta).bit_length()-1,"prior refutation")
        history[key]=previous
    for arm,bill in prices["invoices"].items():
        a.check(bill["total"],sum(bill["items"].values()),"invoice")
        a.check(bill["items"]["observations"],16*16*37,"all paid answers")
        a.check([v["table"] for v in bill["tasks"]],[t for _,t in tasks[:16]],"priced releases")
        a.check(bill["items"]["release_check"],sum(sum(v["release_check"].values()) for v in bill["tasks"]),"gate costs")
        a.check([v["output_sum"] for v in bill["tasks"]],[4*t.bit_count() for _,t in tasks[:16]],"deployed workload")
    fresh=results[:16]
    return dict(tasks=results,history=history,fresh_released=sum(r["released"] is not None for r in fresh),
        distinct_fresh_tables=len({r["table"] for r in fresh}),fresh_inherited=sum(r["inherited"] for r in fresh),
        fresh_excluded_at_nine=sum(r["nine_excludes"] for r in fresh),independent_capped_runs=44,
        total_worker_queries=22*(9+15+16),primary_queries=16*16,
        capped_and_control_research_queries=22*(9+15+16)-256,all_fresh_explanations=sum(r["first_carried_exclusion"] is not None for r in fresh),
        experimental_model_calls=0,paid_inference_calls=0,independent_families=0)
