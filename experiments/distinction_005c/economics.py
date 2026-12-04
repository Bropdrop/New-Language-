"""Measure the implemented policy and the raised-base alternative on identical inputs."""
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
import sys

from experiments.distinction_005a.audit import check
from experiments.distinction_005a.investigator import inherited
from experiments.distinction_005a.plan import key
from experiments.distinction_005b.execute import compile_expr,run
from experiments.distinction_005b.learner import bounded,reference
from .audit import build,verify_coverage
from .confirm_verify import rank_plan
from .costs import check_predictor,timed
from .investigator import coverage,select
from .strategy import decide
from .verify import PLAN,archive,read


def execution(entries,states):
    programs = [(k,compile_expr(v["expression"])) for k,v in entries.items()]
    times = {k:[] for k in entries}
    checksum = None
    for i in range(5):
        for k,p in (reversed(programs) if i%2 else programs):
            total,elapsed = timed(lambda:sum(run(p,x,15,old)//p[-1] for x,old in states))
            check(checksum in (None,total),"timing checksum")
            checksum = total
            times[k].append(elapsed)
    return times,checksum


def economics(d):
    tables,records = archive(d)
    diag,cal = read(PLAN)["batches"]
    reports = read(d/"verification.json")["reports"]
    g,cold = timed(build,diag)
    cold_total = cold
    second = (d/"decision_freeze.json").exists()
    if second:
        ids,rank_ns = timed(rank_plan,diag)
        g2,build_ns = timed(build,[diag[j] for j in ids])
        cold_total += rank_ns+build_ns
    inputs = [(x,inherited(key(f"{x:015b}"))) for x in ((j*73)%32768 for j in range(1024))]
    rows = []
    for t,log,r in zip(tables,records,reports,strict=True):
        term,y = log[2],log[0]["labels"]
        labels = y+log[1]["labels"]
        (ref,_),fit_ns = timed(reference,diag+cal,labels)
        (base,_),base_ns = timed(bounded,"base",diag+cal,labels,ref)
        (ext,_),ext_ns = timed(bounded,"extended",diag+cal,labels,ref)
        proof,cover_ns = timed(coverage,diag,y)
        _,audit_ns = timed(verify_coverage,g,y,json.loads(json.dumps(proof)))
        action,select_ns = timed(select,base,ext,term["base256"],r["witness"],proof)
        check(action==term["action"],"timed decision")
        second_ns = 0
        if second:
            choice,plan_ns = timed(decide,diag,y,term)
            _,confirm_ns = timed(verify_coverage,g2,[y[j] for j in ids],json.loads(json.dumps(choice["coverage"])))
            action = choice["action"]
            check(action==r["confirmation"]["selected"],"timed rank decision")
            second_ns = plan_ns+confirm_ns
        entries = {k:term[k] for k in ("extended40","base256") if r["outcomes"][k]=="certified_repair"}
        checks = {k:timed(check_predictor,t,e,r["witness"])[1] for k,e in entries.items()}
        times,checksum = execution(entries,inputs)
        row = dict(table=t,selected=action,common_reference_fit_ns=fit_ns,common_base_unit_search_ns=base_ns,
                   additional_operator_search_ns=ext_ns,initial_coverage_ns=cover_ns,proof_check_ns=audit_ns,
                   initial_selection_ns=select_ns,confirmation_work_ns=second_ns,predictor_check_ns=checks,
                   execution_1024_ns=times,checksum=checksum)
        if len(entries)==2:
            saved = (median(times["base256"])-median(times["extended40"]))/1024
            extra = (cold_total+ext_ns+cover_ns+audit_ns+select_ns+second_ns+
                     checks["extended40"]-checks["base256"])
            row.update(saved_cpu_ns_per_prediction=saved,extra_cold_cpu_ns=extra,
                       break_even_predictions=ceil(max(0,extra)/saved) if saved>0 else None)
        rows.append(row)
    return dict(platform=platform.platform(),python=platform.python_version(),clock="process_time_ns",
                cold_first_registry_ns=cold,cold_total_ns=cold_total,rows=rows)


if __name__=="__main__":
    print(json.dumps(economics(Path(sys.argv[1])),indent=2))
