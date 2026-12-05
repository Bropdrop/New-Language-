"""Two phases: source-only planning, then one-query sessions with frozen decisions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from ..distinction_011b.source_audit import component, value

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AUTHORITIES={"graph-only":({"graph"},12),"budget-three":({"graph","threshold","meter"},3),
             "all":({"graph","threshold","meter"},12),"meter-access":({"graph","meter"},12)}


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def freeze(folder):
    archived=json.loads((HERE.parent/"distinction_011b/evidence/submissions.json").read_bytes())
    plans={}
    for tag,rows,widths in (("full",archived["observations"],[8,12,16,20]),
                            ("sparse",archived["observations"][:4],[8])):
        payload=encode(dict(rows=rows,widths=widths))
        stream=subprocess.check_output([sys.executable,"-E","-s","-S","-B","-m",
                          "experiments.distinction_011c.investigator"],cwd=ROOT,input=payload,timeout=120)
        plans[tag]=json.loads(stream)
    data=encode(plans)
    (folder/"plans.json").write_bytes(data)
    (folder/"freeze.txt").write_text(sha256(data).hexdigest()+"\n")


class Broker:
    """Trusted, reset for every hidden world and policy. No target-answer endpoint."""
    def __init__(self,program,rows,authority):
        self.program=program
        self.seen={x for x,_,_ in rows}
        self.kinds,self.budget=AUTHORITIES[authority]
        self.receipt=None

    def observe(self,q):
        if self.receipt is not None or type(q) is not int or not 0<=q<124:
            raise ValueError("invalid or repeated probe")
        body,head=self.program
        if q<64:
            kind="graph"
            cost=1 if q in self.seen else 2
            v=value(["fold",body],4,component(q))
            rel,literal=head
            answer=int((v==literal,v!=literal,v<=literal)[rel])
        else:
            kind="threshold" if q<94 else "meter"
            address=q-(64 if kind=="threshold" else 94)+2
            w=address.bit_length()-1
            x=address-(1<<w)
            cost=2+w+x.bit_count() if kind=="threshold" else 5+w
            v=value(["fold",body],w,x)
            answer=int(v<=1) if kind=="threshold" else v
        if kind not in self.kinds or cost>self.budget:
            raise ValueError("unauthorized probe")
        self.receipt=[q,answer,cost]
        return answer


def finish(request,queries,q,answer):
    if type(answer) is not int:
        raise ValueError("invalid oracle reply")
    survivors=next((ids for y,ids in queries[q]["branches"] if y==answer),None)
    if not survivors:
        raise ValueError("reply outside version space")
    for c in request["classes"]:
        if set(survivors)<=set(c["members"]):
            return survivors[0]
    raise ValueError("posterior still disagrees")


def session(req,queries,authority,broker):
    policy=req["decisions"][authority]
    if policy["status"]=="CERTIFIED":
        return policy["release"]
    if policy["status"]=="AMBIGUOUS":
        return None
    q=policy["query"]
    y=broker.observe(q)
    released=finish(req,queries,q,y)
    if [y,released] not in policy["releases"]:
        raise ValueError("changed contingent release")
    return released


def execute(folder):
    data=(folder/"plans.json").read_bytes()
    if sha256(data).hexdigest()!=(folder/"freeze.txt").read_text().strip():
        raise ValueError("changed frozen plan")
    logs={}
    scores={}
    for lane,plan in json.loads(data).items():
        entries=[]
        totals={a:Counter() for a in ("investigator","first-fit","abstain","meter-first")}
        for index,req in enumerate(plan["requests"]):
            cls={h:i for i,c in enumerate(req["classes"]) for h in c["members"]}
            probes=plan["queries"]
            for auth in AUTHORITIES:
                kinds,budget=AUTHORITIES[auth]
                meter=next((q for q in req["single_resolvers"] if "meter" in kinds
                            and probes[q]["kind"]=="meter" and probes[q]["price"]<=budget),None)
                for hidden,program in plan["programs"]:
                    b=Broker(program,plan["rows"],auth)
                    release=session(req,probes,auth,b)
                    comparator=Broker(program,plan["rows"],auth)
                    first=plan["programs"][0][0]
                    meter_release=first if len(req["classes"])==1 else None
                    if meter is not None:
                        meter_release=finish(req,probes,meter,comparator.observe(meter))
                    entries.append([index,auth,hidden,b.receipt,release,comparator.receipt,meter_release])
                    for arm,pred,receipt in (("investigator",release,b.receipt),("first-fit",first,None),
                                              ("abstain",None,None),("meter-first",meter_release,comparator.receipt)):
                        score=totals[arm]
                        score["sessions"]+=1
                        score["refused" if pred is None else "correct" if cls[pred]==cls[hidden] else "wrong"]+=1
                        score["queries"]+=int(receipt is not None)
                        score["observation_price"]+=receipt[2] if receipt else 0
        logs[lane]=entries
        scores[lane]=totals
    (folder/"sessions.json").write_bytes(encode(dict(freeze=sha256(data).hexdigest(),logs=logs,scores=scores)))


if __name__=="__main__":
    phase,path=sys.argv[1:]
    {"freeze":freeze,"execute":execute}[phase](Path(path))
