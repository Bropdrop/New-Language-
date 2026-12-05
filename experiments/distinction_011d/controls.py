"""Tamper tests and explicit boundary of the stationary two-pin hypothesis."""
from copy import deepcopy
from tempfile import TemporaryDirectory
import shutil
from pathlib import Path
from .certify import check_panel, rebuild
from .gate import check
from .inspect_bridge import inspect
from .instrument import Instrument
from .verify import audit
from .wire import need, put, read


def controls(folder):
    m=read(folder,"model.json")
    plans=read(folder,"plans3.json")
    logs=read(folder,"sessions3.json")
    rejected={}
    def reject(label,fn):
        try:
            fn()
        except ValueError as exc:
            rejected[label]=str(exc)
        else:
            raise ValueError("escaped control: "+label)
    damaged=deepcopy(m)
    damaged["worlds"].pop()
    reject("discarded compatible syntax",lambda:rebuild(damaged))
    key="bridge/open/cold"
    def bad_panel(name,edit):
        p=deepcopy(plans[key])
        edit(p["tree"])
        reject(name,lambda:check_panel(m,key,p,3))
    bad_panel("omitted reply",lambda n:n["branches"].pop("1"))
    bad_panel("invented cheaper plan",lambda n:n.update(bound=2))
    bad_panel("false consensus",lambda n:n.update(action="release",bound=0,representative=0,target_class=0))
    assignment=next(e for e,_ in logs if e[:4]==[6,"bridge","open",False])
    def bad_receipt(name,edit):
        e=deepcopy(assignment)
        edit(e[-1])
        reject(name,lambda:check(m,plans,e,3))
    bad_receipt("inconsistent sensor answer",lambda r:r["path"][0].__setitem__(1,9))
    bad_receipt("pruned posterior",lambda r:r.update(live="40"))
    bad_receipt("wrong relationship",lambda r:r["outcome"].update(value="0"))
    bad_receipt("underpriced observation",lambda r:r["path"][0].__setitem__(2,0))
    reject("forbidden pins",lambda:Instrument(m["worlds"][0],"masked",3).observe([3]))
    reject("invalid fixture",lambda:Instrument(m["worlds"][0],"open",3).observe([1,0]))
    broker=Instrument(m["worlds"][0],"open",1)
    broker.observe([0])
    reject("depth exhausted",lambda:broker.observe([1]))
    broker=Instrument(m["worlds"][0],"open",3)
    longest=m["probes"][-1]["stream"]
    broker.observe(longest)
    reject("spend exhausted",lambda:broker.observe(longest))
    reject("unattainable external reading",lambda:inspect(folder,"bridge","open",3,None,[12]))
    masked=inspect(folder,"bridge","masked",3,None,[])
    need(masked["action"]=="refuse" and masked["reason"]=="unobservable","masked release")
    known=inspect(folder,"bridge","open",3,None,[0,1,1])
    need(known["target_bits_hex"]=="6" and len(known["remaining_joint_interpretations"])==2,"alias lost")
    with TemporaryDirectory() as tmp:
        other=Path(tmp)
        for f in folder.iterdir():
            shutil.copyfile(f,other/f.name)
        invoices=read(other,"invoices.json")
        invoices["3/matched/1"]["fixed"]["independent_plan_certification"]=0
        put(other,"invoices.json",invoices)
        reject("unbilled independent check",lambda:audit(other))
        with (other/"plans3.json").open("ab") as f:
            f.write(b" ")
        reject("altered frozen tree",lambda:audit(other))
    # Outside the class, the front-end may depend on order instead of the current two pins.
    def trigger(stream):
        return len(stream) if any(a>b for a,b in zip(stream,stream[1:])) else 0
    need(all(trigger(p["stream"])==0 for p in m["probes"]),"unexpected distinguishing probe")
    test=[1,0,0,0,0,0]
    need(trigger(test)>3,"missing external counterexample")
    return dict(rejected=rejected,masked=masked["counterexample"],outside_class=dict(
        source_program=218,stationary_table=0,indistinguishable_probes=len(m["probes"]),
        raw_word=test,packed_address=1,dispatch_answers=[1,int(trigger(test)<=3)]))
