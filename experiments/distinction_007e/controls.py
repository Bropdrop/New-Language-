"""Fail-closed admission, isolated importer and adversarial invoice checks."""
import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from unittest.mock import patch
from experiments.distinction_007d import audit as d
from . import controller, verify


def checks(directory, report):
    plan = json.loads((directory/"decisions.json").read_bytes())
    site = plan["sites"][0]
    blob, pin = bytes.fromhex(site["receipt"]), bytes.fromhex(site["pin"])
    def accepts(b,p):
        return controller.admit(b,p,8192,32)

    forged = bytes([blob[0]^64])+blob[1:]
    rejected = {
        "missing_evidence":accepts(None,pin), "truncated_evidence":accepts(blob[:-1],pin),
        "changed_packet":accepts(forged,pin),
        "attacker_supplied_digest":accepts(forged,hashlib.sha256(forged).digest()),
        "another_site_pin":accepts(blob,bytes.fromhex(plan["sites"][1]["pin"])),
        "unsupported_price":controller.admit(blob,pin,1,32),
        "wrong_volume":controller.admit(blob,pin,8192,1),
    }
    d.require(not any(rejected.values()),"fail-open admission")
    exact_fee = min(report["sites"][0]["forecasts"][1])-96_295
    with patch.object(controller,"gate_cost",return_value=exact_fee):
        tie = accepts(blob,pin)
    with patch.object(controller,"gate_cost",return_value=exact_fee-1):
        profit = accepts(blob,pin)
    d.require(not tie and profit,"strict admission boundary")

    old = d.public()
    def reject(name, callback, message):
        try:
            callback()
        except ValueError as error:
            if str(error)!=message:
                raise
            rejected[name] = str(error)
            return
        raise AssertionError(name + " accepted")

    underpriced = deepcopy(plan)
    underpriced["gate_cost"] -= 1
    reject("unpriced_gate",lambda:verify.qualify(underpriced,old),"underpriced gate")
    fabricated = deepcopy(plan)
    fabricated["sites"][2]["choices"][0] = True
    reject("fabricated_purchase",lambda:verify.qualify(fabricated,old),"unearned admission")
    _,pool,weights,paths,lengths,fees = old
    seed = (directory/"seed.txt").read_text().strip()
    child = hashlib.sha256(f"{seed}/0".encode()).hexdigest()
    _, truth = d.allocation(child,"stable",0,pool,weights)
    s = verify.read_gzip(directory/"stable-eager.json.gz")[0]
    s["tasks"][0][1] ^= 1
    reject("false_release",lambda:verify.stream_invoice(s,truth,False,paths,lengths,fees),"incorrect release")

    # Outside the metered deployment, observe actual calls. Deny the optional import on
    # a decline. An empty synthetic input stops the neutral host just after initialization.
    instrumentation = """
import builtins,json,sys
from experiments.distinction_007e import worker
real_import = builtins.__import__
counts = []
def monitor(frame,event,args):
    if event=="call" and frame.f_code.co_name=="service_sheet" and frame.f_globals.get("__name__")==worker.OPTIONAL:
        counts.append(1)
def deny(name,*args,**kwargs):
    if name==worker.OPTIONAL:
        raise AssertionError("decline attempted optional import")
    return real_import(name,*args,**kwargs)
if sys.argv[-1]=="128":
    builtins.__import__ = deny
sys.setprofile(monitor)
try:
    worker.main()
except ValueError as e:
    if str(e)!="incorrect deployment volume":
        raise
finally:
    sys.setprofile(None)
print(json.dumps({"actual_calls":len(counts)}))
"""
    observed = []
    for price in (128,8192):
        output = subprocess.check_output([sys.executable,"-c",instrumentation,"gate","--receipt",
                    blob.hex(),"--pin",pin.hex(),"--install-price",str(price)],input="",text=True)
        launch,actual = map(json.loads,output.splitlines())
        d.require(actual["actual_calls"]==int(price==8192)==launch["service_sheets"],"lazy dispatch")
        observed.append(actual["actual_calls"])
    return {"admission_and_integrity":rejected,"projection_equals_hurdle":tie,
            "one_tick_more_projected_saving":profit,"instrumented_optional_initializations":observed}
