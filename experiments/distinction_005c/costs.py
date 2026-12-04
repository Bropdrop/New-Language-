"""Optional host sample. The estimator compares a cold full registry audit with a raised base cap."""
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
import sys
from time import process_time_ns

from experiments.distinction_005a.audit import check, windows
from experiments.distinction_005a.investigator import inherited
from experiments.distinction_005a.plan import key
from experiments.distinction_005b.execute import compile_expr, run
from experiments.distinction_005b.learner import bounded, reference
from experiments.distinction_005b.semantics import certify, ticket
from .audit import build, verify_coverage
from .investigator import coverage, select
from .verify import PLAN, archive, read


def timed(fn,*args):
    start = process_time_ns()
    result = fn(*args)
    return result,process_time_ns()-start


def check_predictor(t,entry,w):
    p = ticket(entry,"extended")
    cert,local = certify(t,p,w)
    check(cert["all_length_exact"],"timed polynomial check")
    compiled = compile_expr(p)
    for n in range(1,17):
        for word in range(1<<n):
            s = format(word,f"0{n}b")
            ids = windows(s)
            pred = run(compiled,word,n,inherited(key(s)))
            expected = sum(t>>(i&31)&1 for i in ids)*p["divisor"]
            check(pred==expected==sum(local[i] for i in ids),"timed finite check")


def sample(d):
    tables,records = archive(d)
    diag,cal = read(PLAN)["batches"]
    report = read(d/"verification.json")
    geom,registry_ns = timed(build,diag)
    states = [(i,inherited(key(format(i,"015b")))) for i in ((j*73)%32768 for j in range(1024))]
    rows = []
    for t,record,r in zip(tables,records,report["reports"],strict=True):
        terminal = record[-1]
        ys = record[0]["labels"]+record[1]["labels"]
        (ref,_),fit_ns = timed(reference,diag+cal,ys)
        (b,_),base_ns = timed(bounded,"base",diag+cal,ys,ref)
        (e,_),ext_ns = timed(bounded,"extended",diag+cal,ys,ref)
        proof,proof_ns = timed(coverage,diag,record[0]["labels"])
        _,check_ns = timed(verify_coverage,geom,record[0]["labels"],proof)
        a,choose_ns = timed(select,b,e,terminal["base256"],r["witness"],proof)
        check(a==terminal["action"],"timing replay decision")
        valid = {}
        for name in ("extended40","base256"):
            entry = terminal[name]
            if entry and r["outcomes"][name]=="certified_repair":
                valid[name] = entry
        verification = {name:timed(check_predictor,t,entry,r["witness"])[1] for name,entry in valid.items()}
        compiled = [(name,compile_expr(obj["expression"])) for name,obj in valid.items()]
        times = {name:[] for name in valid}
        checksum = None
        for repetition in range(5):
            for name,p in (compiled if repetition%2==0 else reversed(compiled)):
                total,elapsed = timed(lambda:sum(run(p,x,15,k)//p[-1] for x,k in states))
                check(checksum is None or checksum==total,"execution checksum")
                checksum = total
                times[name].append(elapsed)
        row = dict(table=t,shared_reference_fit_ns=fit_ns,shared_base_search_ns=base_ns,
                   additional_operator_search_ns=ext_ns,additional_coverage_ns=proof_ns,
                   coverage_recheck_ns=check_ns,selection_ns=choose_ns,
                   independent_predictor_check_ns=verification,execution_1024_ns=times,checksum=checksum)
        if a=="extended40" and len(valid)==2:
            saved = (median(times["base256"])-median(times["extended40"]))/1024
            extra = (registry_ns+ext_ns+proof_ns+check_ns+choose_ns+
                     verification["extended40"]-verification["base256"])
            row.update(cpu_saved_ns_per_prediction=saved,extra_cold_ns=extra,
                       break_even_predictions=ceil(max(0,extra)/saved) if saved>0 else None)
        rows.append(row)
    return dict(platform=platform.platform(),python=platform.python_version(),clock="process_time_ns",
                cold_independent_registry_audit_ns=registry_ns,rows=rows)


if __name__=="__main__":
    print(json.dumps(sample(Path(sys.argv[1])),indent=2))
