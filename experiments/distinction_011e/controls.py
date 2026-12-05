"""Mutate genuine receipts, test closed failure and verify indistinguishable devices."""
from copy import deepcopy
import json
from pathlib import Path
from subprocess import run as subprocess_run
import sys
from tempfile import TemporaryDirectory
from .instrument import Instrument
from .monitor import run
from .packet import export
from .score import METRICS, scores
from .verify import audit, check_session, reference
from .wire import HERE, encode, read, require, save


def controls(folder):
    p = read(folder,"public.json")
    ref = reference(folder)
    rows = [json.loads(x) for x in (folder/"submissions.jsonl").read_bytes().splitlines()]
    log = {}
    def reject(name, action):
        try:
            action()
        except ValueError as err:
            log[name] = str(err)
            return
        raise ValueError("control accepted: "+name)
    def corrupt(name,h,fn,access="open"):
        arm = ["active",access,8,h]
        report = deepcopy(next(row[-1] for row in rows if row[:4]==arm))
        fn(report)
        reject(name,lambda:check_session(ref,*arm,report))
    def ep0(r):
        return r["epochs"][0]
    corrupt("false_alarm",0,lambda r:ep0(r).update(first_violation=[1,0,0,1]))
    corrupt("forged_reading",5,lambda r:ep0(r)["history"][0].update(read=2))
    corrupt("discarded_competitor",5,lambda r:ep0(r)["live"].pop())
    corrupt("recovery_erases_witness",14,lambda r:r["epochs"][1].update(first_violation=None))
    corrupt("invented_stability",0,lambda r:ep0(r).update(law="stable"),"ordered")
    corrupt("unsupported_forecast",5,lambda r:ep0(r).update(next=ep0(r)["now"]))
    corrupt("false_refusal_witness",0,lambda r:ep0(r)["now"].update(address=0),"ordered")
    corrupt("unbounded_release",0,lambda r:r.update(unrestricted_future="certified"))
    corrupt("undercharged_search",0,lambda r:r["work"].update(screen=0))
    broker = Instrument(0,p["words"],"ordered",1)
    reject("unauthorized_descent",lambda:broker.purchase(1,p["words"].index([1,0])))
    broker.purchase(1,0)
    reject("over_budget",lambda:broker.purchase(1,1))
    broker.purchase(2,1)
    reject("epoch_rollback",lambda:broker.purchase(1,0))
    outside = run(p,"active","open",8,lambda epoch,q:99)
    require(all(e["law"]=="outside_model" and e["now"]=={"status":"outside_model"}
                and e["live"]==[] and e["first_violation"] for e in outside["epochs"]) and
            sum(len(e["history"]) for e in outside["epochs"])==1,"out-of-class failure")
    log["unexpected_numeric_reading"] = outside["epochs"][0]
    # One unrestricted instrument changes solely on the unpurchasable exact word 0000.
    def arbitrary(word):
        return 3 if list(word)==[0]*4 else sum(x in (1,2) for x in word)
    comparisons = [arbitrary(w) == p["readings"][t][q][0] for t in range(3) for q,w in enumerate(p["words"])]
    require(all(comparisons) and arbitrary([0]*4)>2 and int(p["profiles"][0][0],16)&1,
            "unrestricted counterexample")
    log["outside_class_indistinguishable"] = {"equal_permitted_readings":len(comparisons),
        "address":[0]*4,"old_reading":0,"other_reading":3,"old_accepts":True,"other_accepts":False}
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ("public.json","freeze.json","submission-seal.json","submissions.jsonl"):
            (tmp/name).write_bytes((folder/name).read_bytes())
        (tmp/"submissions.jsonl").write_bytes((tmp/"submissions.jsonl").read_bytes().splitlines(keepends=True)[0])
        reject("truncated_sealed_sessions",lambda:audit(tmp))
        save(tmp,"public.json",{})
        reject("changed_public_contract",lambda:reference(tmp))
        stage = tmp/"packet"
        export(stage)
        require({f.name for f in stage.iterdir()}=={"PACKET.sha256","CUSTODY.md","monitor.py","score.py"},
                "unexpected packet input")
        actual = next(r[-1] for r in rows if r[:4]==["active","ordered",1,5])
        path = [(e["history"],t) for t,e in enumerate(actual["epochs"],1)]
        expected = [{"ask":o["q"],"epoch":t} for history,t in path for o in history]
        setup = {"public":p,"policy":"active","access":"ordered","cap":1}
        replies = [{"reading":o["read"]} for history,t in path for o in history]
        proc = subprocess_run([sys.executable,"-I","-S","-B","monitor.py"],cwd=stage,check=True,
                              input=b"".join(map(encode,[setup,*replies])),capture_output=True)
        require([json.loads(line) for line in proc.stdout.splitlines()]==expected+[{"submission":actual}],
                "standalone packet mismatch")
        log["packet_development_only"] = {"identical_queries":len(replies),"identical_submission":True}
    reject("external_empty_roster",lambda:scores([]))
    zero = dict.fromkeys(METRICS,0)
    reject("external_unmatched_control",lambda:scores([["public",0,"active",zero]]))
    bill = scores([["public",0,"active",dict(zero,ticks=3)],["public",0,"coverage",dict(zero,ticks=8)]])
    require(bill["macro_difference"]["ticks"]=="-5","paired score")
    return log
