"""Neutral isolated host. Bind backend and investigation before accepting any program IDs."""
import argparse
import json
import sys
from pathlib import Path
from experiments.distinction_007b.world import catalogue, restricted_session
from experiments.distinction_007c.governor import Governor, compile_prices

OPTIONAL = "experiments.distinction_007d.adaptive"
MONITOR = "experiments.distinction_007e.controller"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=("eager","adaptive","price","proof","investigate"))
    parser.add_argument("n",type=int)
    parser.add_argument("h",type=int)
    parser.add_argument("price",type=int)
    parser.add_argument("--locked",action="store_true")
    parser.add_argument("--receipt")
    parser.add_argument("--pin")
    args = parser.parse_args()
    allowed = None
    if args.locked:
        from .permit import build
        allowed = frozenset(row[0] for row in build()["rows"])
    adaptive = args.mode == "adaptive"
    study = False
    if args.mode in ("price","proof","investigate"):
        from experiments.distinction_007e.price_only import activate
        adaptive = activate(args.price)
    if args.mode in ("proof","investigate"):
        from .bounds import certificate, decide
        cert = certificate(args.n,args.h,args.price,common_minimum=allowed is not None)
        disposition = decide(cert,adaptive,161803)
        adaptive = disposition["adaptive"]
        if (args.mode == "investigate" and disposition["information_verdict"]=="open"
                and not args.locked and (args.n,args.h)==(32,512)):
            from experiments.distinction_007e.controller import admit, gate_cost
            if gate_cost()!=161803 or not args.receipt or not args.pin:
                raise ValueError("historical service unavailable at quoted price")
            study = True
            adaptive = admit(bytes.fromhex(args.receipt),bytes.fromhex(args.pin),args.price,args.n)
    programs = catalogue()
    directory = Path(__file__).resolve().parents[1]
    bank = json.loads((directory/"distinction_007b/evidence/design.json").read_bytes())["policies"]
    trees = [bank[k]["tree"] for k in (*map(str,range(8)), "mixture")]
    lengths = compile_prices(programs,trees)
    if adaptive:
        from experiments.distinction_007d.adaptive import Adaptive, service_sheet
        fees = service_sheet(programs,trees)
    print(json.dumps({"adaptive":adaptive,"study":study,"optional_loaded":OPTIONAL in sys.modules,
                      "monitor_loaded":MONITOR in sys.modules}),flush=True)
    traces = []
    for line in sys.stdin:
        policy = Adaptive(lengths,fees) if adaptive else Governor(lengths,hurdle=1)
        tasks,blocks = [],[]
        for t,table in enumerate(json.loads(line)):
            choice = policy.choose()
            if allowed is not None:
                from .permit import admit_table
                admit_table(table,allowed)
            if adaptive and t%16==0:
                blocks.append(policy.block.copy())
            observations, release = restricted_session(programs[table],trees[choice])
            if release["status"]!="exact_given_monotonicity":
                raise ValueError("incomplete release")
            policy.finish(release)
            tasks.append([choice,release["table"],[2*q+y for q,y in observations]])
        if len(tasks)!=args.h:
            raise ValueError("wrong horizon")
        traces.append({"tasks":tasks,"blocks":blocks})
    if len(traces)!=args.n:
        raise ValueError("wrong number of streams")
    print(json.dumps(traces,separators=(",",":")))


if __name__=="__main__":
    main()
