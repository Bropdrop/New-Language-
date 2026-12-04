"""Check leakage rejection, frozen selector replay and live use of each selected memory."""
from copy import deepcopy
import json
import subprocess
import sys

from experiments.distinction_006c.wire import read,require
from ..deployment.checker import Auditor
from .checker import check_allocation
from .experiment import OUT
from .session import assigned


def checks():
    allocated = read(OUT/"allocation.json")
    if allocated["status"]!="allocated":
        return dict(status="insufficient_groups")
    bad = deepcopy(allocated)
    bad["test"][0] = bad["calibration"][0]
    try:
        check_allocation(bad)
    except ValueError as exc:
        leakage = str(exc)
    else:
        raise AssertionError("leaked calibration rule accepted")
    runs = []
    for i in range(8):
        for mode,budget in (("explore",8),("deploy",16)):
            name,lib,_ = assigned(i,"choice")
            truth = 0x6996^(1<<i)  # Public software probes; no performance denominator.
            cmd = [sys.executable,"-m","experiments.distinction_007a.calibration.session",
                   "--checkpoint",str(i),"--mode",mode,"--budget",str(budget)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
                seen = {}
                for _ in range(budget):
                    msg = json.loads(child.stdout.readline())
                    q = msg["ask"]
                    require(q not in seen and 0<=q<16,"invalid combined query")
                    seen[q] = (truth>>q)&1
                    child.stdin.write(str(seen[q])+"\n")
                    child.stdin.flush()
                final = json.loads(child.stdout.readline())
                child.stdin.close()
                require(child.wait(timeout=10)==0,"interface error")
            require(tuple(map(tuple,final["library"]))==lib,"wrong memory installed")
            status = final["result"]["status"]
            if mode=="deploy":
                t,_,_ = Auditor(lib).execute(final["result"]["program"])
                require(t==truth and status=="verified","incorrect combined release")
            else:
                require(status in {"ambiguous","conditional_singleton","excluded"},"false certificate")
            runs.append(dict(checkpoint=i,memory=name,mode=mode,queries=len(seen),status=status))
    return dict(leakage_rejected=leakage,live_sessions=runs)
