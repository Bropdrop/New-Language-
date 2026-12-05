"""Scientific falsification controls and refusal paths."""
from copy import deepcopy
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from . import verify
from .independent import mask
from .investigator import plan
from .pilot import Broker, finish
from .inspect_transfer import inspect


def controls(folder):
    plans=json.loads((folder/"plans.json").read_bytes())
    sessions=json.loads((folder/"sessions.json").read_bytes())
    sparse=plans["sparse"]
    full=plans["full"]
    rejected={}
    def reject(name,action):
        try:
            action()
        except ValueError as e:
            rejected[name]=str(e)
        else:
            raise ValueError("accepted corruption: "+name)

    def corrupt(name,change):
        lane=deepcopy(sparse)
        change(lane)
        reject(name,lambda:verify.audit_lane("sparse",lane,sessions["logs"]["sparse"],sessions["scores"]["sparse"]))
    corrupt("missing compatible program",lambda p:p["programs"].pop())
    corrupt("fabricated agreement",lambda p:p["requests"][0]["decisions"]["all"].update(status="CERTIFIED"))
    corrupt("wrong target witness",lambda p:p["requests"][0]["witness"].update(word=0))
    corrupt("expensive or nonresolving query",lambda p:p["requests"][0]["decisions"]["all"].update(query=123))
    corrupt("false query partition",lambda p:p["queries"][103]["branches"].pop())
    corrupt("wrong released answer",lambda p:p["requests"][1]["classes"][0].update(answer=0))
    logs=deepcopy(sessions["logs"]["sparse"])
    receipt=next(row[3] for row in logs if row[3])
    receipt[1]=66
    reject("invented broker reply",lambda:verify.audit_lane("sparse",sparse,logs,sessions["scores"]["sparse"]))
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        (out/"plans.json").write_bytes((folder/"plans.json").read_bytes()+b" ")
        (out/"freeze.txt").write_bytes((folder/"freeze.txt").read_bytes())
        reject("tampered freeze",lambda:verify.audit(out))

    program=full["programs"][0][1]
    def broker(auth):
        return Broker(program,full["rows"],auth)
    reject("over budget",lambda:broker("budget-three").observe(65))
    reject("forbidden meter",lambda:broker("graph-only").observe(94))
    b=broker("all")
    b.observe(65)
    reject("second observation",lambda:b.observe(65))
    reject("unattainable response",lambda:inspect(full,"deadline",8,"all",3,2))
    reject("unrequested observation",lambda:inspect(full,"relative",8,"all",None,0))
    req=sparse["requests"][0]
    h,g=req["witness"]["ids"]
    for q,p in enumerate(sparse["queries"]):
        groups=dict(p["branches"])
        conflict=next((y for y,hs in groups.items() if
                    len([c for c in req["classes"] if set(c["members"]).intersection(hs)])>1),None)
        if conflict is not None and not any(h in hs and g in hs for hs in groups.values()):
            reject("one separated pair with a mixed response branch",
                   lambda:finish(req,sparse["queries"],q,conflict))
            partial_query=dict(query=q,branch=conflict,pair=[h,g])
            break
    else:
        raise ValueError("missing partial-separation control")
    invalid=plan(full["rows"]+[[0,1,1]],(8,))
    verify.same(invalid,{"status":"INCONSISTENT","release":None},"empty version space")

    # An unrestricted scalar can be changed only at width 6; every permitted probe still agrees.
    def outside(n,x):
        return 31 if (n,x)==(6,0) else x.bit_count()
    def base(n,x):
        return x.bit_count()
    for p in full["queries"]:
        kind,w,x=p["kind"],p["width"],p["word"]
        if kind=="graph":
            w,x=4,mask(x)
        if outside(w,x)!=base(w,x):
            raise ValueError("out-of-class control changed a permitted answer")
    separated=[int(fn(6,0)<=3) for fn in (base,outside)]
    verify.same(separated,[1,0],"unrestricted counterexample")
    cases=[inspect(full,"relative",8,"all"),inspect(full,"deadline",8,"graph-only",3),
           inspect(full,"deadline",8,"all",3),inspect(full,"deadline",8,"all",3,0),
           inspect(full,"deadline",8,"all",3,1)]
    verify.same([c["initial_status"] for c in cases],["CERTIFIED","AMBIGUOUS"]+["RESOLVABLE"]*3,"CLI statuses")
    verify.same([c["release"]["answer"] for c in cases[-2:]],[0,1],"conditional point releases")
    return dict(rejections=rejected,partial_separator=partial_query,inconsistent=invalid,
                outside_family=dict(matching_permitted_probes=124,task="deadline",width=12,word=0,answers=separated))
