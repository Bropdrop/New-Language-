"""Adversarial checks exercise actual readers, broker boundaries, imports and tariffs."""
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from . import bounds, verify


def require_error(call, expected):
    try:
        call()
    except ValueError as exc:
        if str(exc)==expected:
            return str(exc)
        raise
    raise AssertionError(f"accepted invalid evidence ({expected})")


def checks(directory, report):
    public = verify.d.public()
    _,pool,weights,paths,lens,fees = public
    outcomes = {}
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for name in ("permit.json","grid.json.gz","plan.json"):
            (stage/name).write_bytes((directory/name).read_bytes())
        def replace(name,content):
            (stage/name).unlink()
            (stage/name).write_bytes(content)

        permit = verify.load(directory,"permit.json")
        permit["rows"][0][1][0] += 1
        replace("permit.json",verify.encode(permit))
        outcomes["false_common_minimum"] = require_error(lambda:verify.check_public(stage,public),
                                                       "invalid common-minimum permit")
        replace("permit.json",(directory/"permit.json").read_bytes())
        rows = verify.read_gzip(directory/"grid.json.gz")
        rows[0][4]["high"] -= 1
        replace("grid.json.gz",verify.gzip.compress(verify.encode(rows)))
        outcomes["false_ceiling"] = require_error(lambda:verify.check_public(stage,public),"false grid value")
        replace("grid.json.gz",(directory/"grid.json.gz").read_bytes())
        plan = verify.load(directory,"plan.json")
        plan[0]["options"][0]["decision"]["information_ceiling"] = 0
        replace("plan.json",verify.encode(plan))
        outcomes["fabricated_no_pay"] = require_error(lambda:verify.check_public(stage,public),"invalid pre-allocation choice")

    def verdict(lo,hi,use,fee):
        return bounds.decide(dict(low=lo,high=hi),use,fee)
    assert [verdict(-20,u,True,1)["backend_verdict"] for u in (-1,0,1)]==["no_buy","weak","open"]
    assert [verdict(-20,1,True,k)["information_verdict"] for k in (19,20,21)]==["open","tie","no_pay"]
    assert verdict(-20,1,False,2)["information_verdict"]=="no_pay"
    outcomes["asymmetric_regret_and_strict_ties"] = True
    outcomes["invalid_price"] = require_error(lambda:bounds.certificate(1,32,129,common_minimum=False),
                                               "unsupported contract")
    outcomes["negative_information_fee"] = require_error(lambda:verdict(-1,1,False,-1),"invalid quote or interval")
    # A shared minimizer need not keep the tie-broken choice optimal in the next block.
    first,second = [1,1,2],[2,1,1]
    assert first[1]==min(first) and second[1]==min(second) and second[first.index(min(first))]>min(second)
    outcomes["shared_tree_insufficient"] = [first,second]

    site = report["sites"][6]
    audited = verify.load(directory,"plan.json")[site["id"]]
    seed = (directory/"seed.txt").read_text().strip()
    truth = next(verify.truths(seed,site["id"],audited,pool,weights))
    s = verify.read_gzip(directory/"site-06-eager.json.gz")[0]
    false = deepcopy(s)
    false["tasks"][0][1] ^= 1
    outcomes["false_release"] = require_error(lambda:verify.stream_invoice(false,truth,False,paths,lens,fees),"incorrect release")
    false = deepcopy(s)
    false["tasks"].pop()
    outcomes["omitted_target"] = require_error(lambda:verify.stream_invoice(false,truth,False,paths,lens,fees),
                                                "incomplete deployment stream")
    # An expensive import is itself an error even if a verdict subsequently claims a cold decline.
    guard = """
import builtins,sys
from experiments.distinction_008a import worker
original=builtins.__import__
def deny(name,*a,**kw):
    if name.startswith(('experiments.distinction_007d','experiments.distinction_007e.controller',
                        'experiments.distinction_007e.receipts')):
        raise AssertionError('optional purchase before permit')
    return original(name,*a,**kw)
builtins.__import__=deny
worker.main()
"""
    for mode in ("proof","investigate"):
        response = subprocess.run([sys.executable,"-c",guard,mode,"1","1","8192"],
                                  input=json.dumps([pool[0]])+"\n",capture_output=True,text=True,check=True)
        launch,tasks = map(json.loads,response.stdout.splitlines())
        assert not any(launch.values()) and tasks[0]["tasks"][0][1]==pool[0]
    outcomes["both_vetoes_with_optional_imports_denied"] = True
    permitted = [r[0] for r in verify.load(directory,"permit.json")["rows"]]
    outside = next(t for t in pool if t not in permitted)
    failed = subprocess.run([sys.executable,"-c",guard,"proof","1","1","8192","--locked"],
                            input=json.dumps([outside])+"\n",capture_output=True,text=True)
    assert failed.returncode and len(failed.stdout.splitlines())==1 and "outside broker support" in failed.stderr
    outcomes["broker_rejected_outside_program_before_release"] = outside
    # Repair a fabricated panel price against its component invoice; a digest alone is insufficient.
    def check_invoice(panel):
        total = 0
        for i,site in enumerate(report["sites"][:6]):
            decision = verify.load(directory,"plan.json")[i]["options"][0]
            base = site["tariffs"][0]["total"]["adaptive" if decision["researched"] else "eager"]
            tariffs = report["tariffs"]
            total += base + tariffs["price_only_ticks"] + tariffs["proof_increment"]
            if decision["study"]:
                total += tariffs["receipt_fee"]
        verify.require(panel["total"]["investigate"]==total,"missing investigation cost")
    check_invoice(report["primary"][0])
    altered = deepcopy(report["primary"][0])
    altered["total"]["investigate"] -= 161803
    outcomes["receipt_fee_omission"] = require_error(lambda:check_invoice(altered),"missing investigation cost")
    return outcomes
