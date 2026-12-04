"""Run the normal interactive entry point at three budgets and exercise release failures."""
import json
import subprocess
import sys

from experiments.distinction_006c.wire import encoded, require
from ..audit import dictionaries
from ..design import artifact,hypotheses
from .checker import Auditor
from .machine import Machine


def checks():
    lib = dictionaries(0)["learned"]
    auditor = Auditor(lib)
    plan = artifact(lib,"joint")["policy"]
    table = 0x6996
    reports = []
    for budget in (8,12,16):
        command = [sys.executable,"-m","experiments.distinction_007a.deployment.session","--budget",str(budget)]
        with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
            facts = []
            for _ in range(budget):
                msg = json.loads(child.stdout.readline())
                q = msg["ask"]
                require(q not in [p for p,_ in facts],"duplicate live observation")
                if len(facts)>=8:
                    require(msg["provisional"]["status"]=="provisional","false pre-label release")
                y = (table>>q)&1
                facts.append((q,y))
                child.stdin.write(str(y)+"\n")
                child.stdin.flush()
            final = json.loads(child.stdout.readline())["result"]
            child.stdin.close()
            require(child.wait(timeout=10)==0,"normal entry point failed")
        predicted,_,_ = auditor.execute(final["program"])
        if budget==16:
            require(final["status"]=="verified" and predicted==table,"wrong unconditional release")
        else:
            alt = final["unrestricted_alternative"]
            require(final["status"]=="provisional" and alt!=predicted and all(((alt>>q)&1)==y for q,y in facts),
                    "missing indistinguishable alternative")
        reports.append(dict(queries=budget,status=final["status"],exact=predicted==table))
    machine = Machine(hypotheses(lib),plan,lib,8)
    def reject(fn):
        try:
            fn()
        except ValueError as exc:
            return str(exc)
        raise AssertionError("invalid operation succeeded")
    failed = dict(unsolicited_answer=reject(lambda:machine.observe(0,1)))
    q = machine.ask()
    failed["lookahead"] = reject(machine.ask)
    failed["foreign_query"] = reject(lambda:machine.observe((q+1)%16,0))
    failed["nonbinary"] = reject(lambda:machine.observe(q,2))
    machine.observe(q,(table>>q)&1)
    for _ in range(7):
        q = machine.ask()
        machine.observe(q,(table>>q)&1)
    failed["budget_overrun"] = reject(machine.ask)
    failed["early_unconditional_release"] = reject(machine.certified_program)
    return dict(public_demo=reports,rejections=failed)
