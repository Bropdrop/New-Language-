"""Independent numerical replay; no synthesis, deployment, oracle or invoice modules."""
import json
from functools import lru_cache
from hashlib import sha256
from math import comb
from pathlib import Path
from .source_audit import certify, need, value

HERE = Path(__file__).resolve().parent
WIDTHS = (8,12,16,20)
TASKS = ("queues","brackets")


def artifact_size(obj):
    return 1+len(json.dumps(obj,separators=(",",":"),sort_keys=True).encode())


def published(sub):
    runs = sub["runs"]
    return {"learned":["fold",runs["learned"]["program"]["definition"]],
            "alternate":["fold",runs["learned"]["alternate"]["definition"]],
            "matched_parity":["fold",runs["matched_parity"]["program"]["definition"]],
            "catalogue":["macro",runs["catalogue"]["program"]["definition"]],
            "prior":["macro",2],"raw_source":["cache",runs["raw_source"]["cache"]]}


@lru_cache(None)
def balanced(n):
    # Unique first-return decomposition: '(' u ')' v.
    if n==0:
        return (0,)
    return tuple(1+(u<<1)+(v<<(p+2)) for p in range(0,n,2)
                 for u in balanced(p) for v in balanced(n-p-2))


def oracle(task,n):
    if task=="queues":
        h=n//2
        mask=2**h-1
        return (bytes((x&mask).bit_count()<=n//4 and (x>>h).bit_count()<=n//4 for x in range(2**n)),
                h*2**h+3*2**n)
    labels = bytearray(2**n)
    for x in balanced(n):
        labels[x]=1
    need(sum(labels)==comb(n,n//2)//(n//2+1),"Catalan count")
    visits=0
    for k in range(n+1):
        for h in range(k%2,min(k,n-k)+1,2):
            a=(k+h)//2
            visits += comb(k,a)-comb(k,a+1)
    return bytes(labels),2**n+visits


def outputs(mem,task,n):
    if task=="queues":
        h=n//2
        accepted = {x for x in range(1<<h) if value(mem,h,x)<=n//4}
        mask=2**h-1
        return bytes((x&mask) in accepted and (x>>h) in accepted for x in range(1<<n))
    # Extend only still-legal prefixes. Compute numeric values directly from the definition.
    live = [0]
    for k in range(1,n+1):
        choices = (x + (b<<(k-1)) for x in live for b in (0,1))
        if k<n:
            live = [x for x in choices if 2*value(mem,k,x)>=k]
        else:
            live = [x for x in choices if 2*value(mem,k,x)==k]
    result = bytearray(2**n)
    for x in live:
        result[x]=1
    return bytes(result)


def expected_gate(mem,n,task,reverse):
    if reverse:
        return False,1
    if mem[0]!="fold":
        return mem==["macro",2],2
    seed,op,l,r=mem[1]
    if seed:
        return False,2
    # Enumerate register transitions independently of proof.py.
    for a in range(32):
        for b in range(2):
            args=[a,b,0,1]
            left,right=args[l],args[r]
            following=(left if op==-1 else [left+right,left-right,left^right,left&right,left|right][op])&31
            if following!=(a+b)%32:
                return False,3+2*a+b
    return True,66


def service_work(mem,task,n):
    kind,arg=mem
    def units(k):
        return (1+k*(1+int(arg[1]>=0)) if kind=="fold" else
                2+min(k,4) if kind=="cache" else 1+k)
    if task=="queues":
        return 256*(4+2*units(n//2))
    cost=0
    for j in range(256):
        x=j*(2**n-1)//255
        cost+=1
        for k in range(1,n+1):
            cost+=3+units(k)
            if 2*value(mem,k,x%(1<<k))<k:
                break
    return cost


def charges(arm,mode,mem,sub,panels):
    observed=arm not in ("dense","prior")
    files=["tariff","specs","dense"]
    if arm!="dense":
        files += ["adapters","proof","execution","catalogue","machine"]
    if observed:
        files += ["source","source_audit","worker"]
    run=sub["runs"].get("learned" if arm=="alternate" else arm,{})
    work=sum(run.get("work",{}).values())
    c=dict(code=sum((HERE/(p+".py")).stat().st_size for p in files),
           source_observations=2752*int(observed),source_search=work,
           source_certification=(work+128)*int(observed),source_receipt=artifact_size(run)*int(observed),
           installed_operation=8*artifact_size(mem) if mem else 0)
    fields=("target_queries","target_spec","finite_comparison","structural_certificate","installed_raw",
            "pack_and_verify_raw","delivery","service_io","service_compute")
    c.update(dict.fromkeys(fields,0))
    for p in panels:
        n=p["width"]
        cells=1<<n
        spec=mode=="structural"
        d=p["arms"][arm]["tariff_inputs"]
        proof_tried=spec and bool(mem)
        scan=not (proof_tried and d["authorized"])
        cache=not mem or not d["exact"]
        if scan:
            c["target_spec"]+=d["oracle_work"]
            if mem or not spec:
                c["target_queries"]+=cells*(n+33)
            if mem:
                c["finite_comparison"]+=cells+d["batch_work"]
        if proof_tried:
            c["structural_certificate"]+=96+d["proof_ops"]
        if cache:
            c["installed_raw"]+=cells
            c["pack_and_verify_raw"]+=2*cells
        c["service_compute"]+=256 if cache else d["service_ops"]
        c["service_io"]+=256*(n+1)
        c["delivery"]+=1
    return dict(charges=c,ticks=sum(c.values()),panels=len(panels))


def audit(folder):
    source=(folder/"submissions.json").read_bytes()
    sub=json.loads(source)
    report=json.loads((folder/"report.json").read_bytes())
    digest=sha256(source).hexdigest()
    need(digest==(folder/"freeze.txt").read_text().strip()==report["freeze"],"broken source freeze")
    certify(sub)
    arms=published(sub)
    need(arms==report["memories"],"memory substitution")
    all_panels=report["panels"]
    scope=[(n,t,r) for n in WIDTHS for t in TASKS for r in (False,True)]
    need([(p["width"],p["task"],p["reverse"]) for p in all_panels]==scope,"evaluation scope")
    for j in range(0,len(all_panels),2):
        straight,flipped=all_panels[j:j+2]
        n,task=straight["width"],straight["task"]
        reference,oracle_ops=oracle(task,n)
        cells=1<<n
        for panel in (straight,flipped):
            target=reference[::-1] if panel["reverse"] else reference
            need((panel["rows"],panel["true_count"],panel["truth_sha256"])==
                 (cells,sum(target),sha256(target).hexdigest()),"evaluator profile")
            need(set(panel["arms"])==set(arms)|{"dense"},"comparator scope")
        cache={}
        for arm,mem in {**arms,"dense":None}.items():
            if mem:
                key=json.dumps(mem)
                if key not in cache:
                    cache[key]=outputs(mem,task,n)
                pred=cache[key]
                upto=n if task=="brackets" else n//2
                visits=2**(upto+1)-2
                batch=visits+(64*upto if mem[0]=="fold" else 0)
                batch+=(256*upto+2*visits if task=="brackets" else (1<<upto)+cells)
                cost=service_work(mem,task,n)
            for p in (straight,flipped):
                rev=p["reverse"]
                target=reference[::-1] if rev else reference
                answer=pred if mem else target
                first=next(([i,v,target[i]] for i,v in enumerate(answer) if target[i]!=v),None)
                mismatch=sum(a!=b for a,b in zip(answer,target,strict=True))
                authorized,proof_ops=expected_gate(mem,n,task,rev) if mem else (False,0)
                expected=dict(errors=mismatch,first_error=first,prediction_sha256=sha256(answer).hexdigest(),
                              tariff_inputs=dict(width=n,exact=mismatch==0,authorized=authorized,
                              proof_ops=proof_ops,oracle_work=oracle_ops+rev*cells,batch_work=batch if mem else 0,
                              service_ops=cost if mem else 256))
                need(p["arms"][arm]==expected,"prediction, gate or work: "+str((n,task,arm,rev)))
                need(not authorized or not mismatch,"unsound proof gate")
    invoices={}
    for rev in (0,1):
        for n in (0,*WIDTHS):
            selected=[p for p in all_panels if p["reverse"]==bool(rev) and n in (0,p["width"])]
            for arm,mem in {**arms,"dense":None}.items():
                for mode in ("unrestricted","structural"):
                    invoices[f"{rev}/{n}/{arm}/{mode}"]=charges(arm,mode,mem,sub,selected)
    need(report["invoices"]==invoices,"cold fleet accounting")
    return report
