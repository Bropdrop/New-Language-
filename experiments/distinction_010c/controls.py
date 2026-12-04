"""Focused adversarial checks of the scientific validators and release contract."""
from copy import deepcopy
from . import proof as p, verify as v


def run(folder):
    subs=v.read(folder,"submissions.json")
    opened=v.read(folder,"opening.json")
    lib=p.census()
    task=next(i for i,o in enumerate(opened) if o["group"]=="both")
    truth=opened[task]["source"]
    sample=subs[task]["learner"]
    record={}
    def reject(name,action):
        try:
            action()
        except ValueError as e:
            record[name]=str(e)
            return
        raise AssertionError("accepted "+name)
    def trial(name,change):
        s=deepcopy(sample)
        change(s)
        reject(name,lambda:v.trace_check(s,lib,truth))
    trial("wrong source label",lambda s:s["log"][0].__setitem__(1,1-s["log"][0][1]))
    trial("missing search candidates",lambda s:s["trace"][-1]["descriptions"].__setitem__(3,0))
    trial("fabricated representation witness",lambda s:s["trace"][-1].update(collision=[0,0]))
    trial("invalid affine certificate",lambda s:s["trace"][-1].update(dependency=[0]))
    trial("fake disagreement",lambda s:s["trace"][0]["ambiguity"].__setitem__(2,0))
    trial("uncertified early installation",lambda s:s.update(log=s["log"][:4],trace=s["trace"][:1]))
    trial("uncharged search",lambda s:s["work"].update(filter_tests=0))
    reject("forbidden third input to operator",lambda:p.fields([1,0,16,0,0]))
    reject("read undeclared wire",lambda:p.fields([0,8,-1,0,0]))
    for row,op in zip(subs[-2:],opened[-2:],strict=True):
        proposed=row["learner"]["table"]
        t=op["source"]
        p.require(proposed!=t and proposed is not None and v.compatible(proposed,row["learner"]["log"]),
                  "expected honest finite refutation")
        gate=v.source_gate(proposed,t)
        p.require(gate["status"]=="refuted" and gate["certified_table"] is None,"uncertified activation")
        check=v.full_analysis(t,lib)
        p.require(not any(check["compatible_descriptions"]),"out-of-class scope")
        record[op["group"]]=dict(conditional_fit=proposed,truth=t,
                                first_refuting_row=next(x for x in range(16) if (t^proposed)>>x&1))
    return record
