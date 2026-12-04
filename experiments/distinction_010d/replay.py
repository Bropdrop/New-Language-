"""Verify manifests, regenerate staged observations, independently check and compare every record."""
import argparse
from collections import Counter
import json
from pathlib import Path
import resource
import shutil
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from . import algebraic,broker,gate,enumerator,controls,price,universe,verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=HERE/"evidence"


def certify(folder):
    fees=price.fleet(folder)
    # Post-opening sensitivity analysis using the same proposal and release contract.
    from copy import deepcopy
    recomputed=deepcopy(fees["invoices"]["exhaustive"])
    items=recomputed["items"]
    for key in ("index_build","index_storage_bits"):
        del items[key]
    items["code_bytes"]+=(HERE/"algebraic.py").stat().st_size-(HERE/"enumerator.py").stat().st_size
    items["release_check"]=0
    for row,receipt,submission in zip(recomputed["tasks"],broker.load(folder,"receipts.json")[2:48:3],
                                      broker.load(folder,"submissions.json")[2:48:3],strict=True):
        counter=Counter()
        gate.release(receipt,submission,receipt["id"],counter,algebraic.check)
        row["release_check"]=dict(counter)
        items["release_check"]+=sum(counter.values())
    recomputed["total"]=sum(items.values())
    fees["supplementary_algebraic"]=recomputed
    broker.save(folder,"costs.json",fees)
    gate_results=[]
    receipts=broker.load(folder,"receipts.json")
    subs=broker.load(folder,"submissions.json")
    work=Counter()
    for i,(r,s) in enumerate(zip(receipts,subs,strict=True)):
        pg=gate.release(r,s,f"{i//3}/{(9,15,16)[i%3]}",work)
        gate.nine_check(r["rows"],s["payload"]["nine"],work)
        t=None if pg is None else sum(gate.run(pg,x,work)<<x for x in range(16))
        gate_results.append(t)
    report=verify.audit(folder,fees,gate_results)
    report["all_session_gate_work"]=dict(work)
    broker.save(folder,"report.json",report)
    broker.save(folder,"negative.json",controls.run(folder))


def benchmark():
    receipts=broker.load(ARCHIVE,"receipts.json")[2:48:3]
    subs=broker.load(ARCHIVE,"submissions.json")[2:48:3]
    ts=[]
    for _ in range(3):
        start=perf_counter()
        index,_,_=enumerator.compile_index()
        ts.append(perf_counter()-start)
    alt=enumerator.checker(index)
    timings={"proof":[],"exhaustive":[],"algebraic":[]}
    for rep in range(10):
        order=list(timings)
        for arm in order[rep%3:]+order[:rep%3]:
            start=perf_counter()
            for r,s in zip(receipts,subs,strict=True):
                gate.release(r,s,r["id"],Counter(),{"proof":None,"exhaustive":alt,"algebraic":algebraic.check}[arm])
            timings[arm].append(perf_counter()-start)
    return dict(index_build_seconds=ts,warm_16_task_gate_seconds=timings,
        warm_median_seconds={a:median(v) for a,v in timings.items()})


def replay(runtime=None):
    for n in ("BASELINE.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        verify.inventory(ROOT,HERE/n)
    times={}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n in ("seed.txt","commitment.txt"):
            shutil.copyfile(ARCHIVE/n,p/n)
        seed=(p/"seed.txt").read_text().strip()
        for phase,job in (("collect_and_freeze",lambda:broker.freeze(p,seed)),("open",lambda:broker.open_tasks(p,seed)),
                          ("certification_and_controls",lambda:certify(p)),
                          ("full_universe_audit",lambda:broker.save(p,"universe.json",universe.run()))):
            start=perf_counter()
            job()
            times[phase]=perf_counter()-start
        verify.a.check(sorted(q.name for q in p.iterdir()),sorted(q.name for q in ARCHIVE.iterdir()),"evidence scope")
        for q in p.iterdir():
            verify.a.check(q.read_bytes(),(ARCHIVE/q.name).read_bytes(),"changed record "+q.name)
    if runtime:
        perf=benchmark()
        runtime.write_text(json.dumps(dict(seconds=times,benchmark=perf,
            peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            max_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss),indent=2)+"\n")
    print("010D verified the 9/15/16 observation gates, proof-carrying repairs, full decision universe and invoices.")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--runtime",type=Path)
    replay(cli.parse_args().runtime)
