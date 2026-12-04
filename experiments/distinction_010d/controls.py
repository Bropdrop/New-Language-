"""Adversarial checks of the actual release and certification interfaces."""
from collections import Counter
from copy import deepcopy
from . import broker,gate


def run(folder):
    receipts=broker.load(folder,"receipts.json")
    subs=broker.load(folder,"submissions.json")
    results={}
    def reject(name,action):
        try:
            action()
        except ValueError as e:
            results[name]=str(e)
            return
        raise AssertionError("accepted "+name)
    def mutate(task,cap,name,change):
        j=task*3+(9,15,16).index(cap)
        rec,sub=deepcopy(receipts[j]),deepcopy(subs[j])
        change(rec,sub["payload"]["decision"])
        reject(name,lambda:gate.release(rec,sub,f"{task}/{cap}",Counter()))
    mutate(16,16,"duplicate hidden direction",lambda r,d:d["hidden"].__setitem__(1,d["hidden"][0]))
    mutate(16,16,"altered prediction",lambda r,d:d["program"].update(residual=1))
    mutate(17,16,"incomplete cube",lambda r,d:d["nonlinearity"]["cube"].pop())
    mutate(17,16,"missing trusted observation",lambda r,d:r["rows"].pop())
    mutate(17,16,"receipt substituted across tasks",lambda r,d:r.update(id="0/16"))
    mutate(17,16,"degree-four instruction",lambda r,d:d["program"].update(sensors=[1,2],terms=[15]))
    mutate(18,16,"altered rank certificate",lambda r,d:d["nonlinearity"]["polar"].__setitem__(0,1))
    mutate(19,16,"unnecessary sensor",lambda r,d:d["program"].update(sensors=[1]))
    mutate(19,16,"incorrect refusal",lambda r,d:d.update(status="beyond repair language",quartic=list(range(16))))
    mutate(19,9,"premature nine-answer deployment",lambda r,d:d.update(status="proposed"))
    mutate(21,15,"identical ambiguity alternatives",lambda r,d:d.update(twins=[0,0]))
    j=17*3+2
    fake=deepcopy(subs[j])
    fake["rows"]=receipts[j]["rows"]
    reject("submission-supplied observation authority",lambda:gate.release(receipts[j],fake,f"{17}/16",Counter()))
    bad=deepcopy(subs[j]["payload"]["nine"])
    bad["exclusions"][0]=[]
    reject("fabricated nine-row exclusion",lambda:gate.nine_check(receipts[j]["rows"],bad,Counter()))
    return results
