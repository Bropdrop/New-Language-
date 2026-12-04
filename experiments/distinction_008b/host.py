"""Trusted workload broker and separate receiving process for one deployment."""
import json
import sys
from pathlib import Path
from experiments.distinction_007b.world import catalogue, restricted_session
from experiments.distinction_007c.governor import Governor, compile_prices
from experiments.distinction_007e.price_only import activate
from .wire import PROOF, parse


def main():
    channel = sys.stdin.buffer
    live = channel.read(int.from_bytes(channel.read(2),"big"))
    _,_,h,price,locked,_,support = parse(live)
    allowed = frozenset(support)
    if sys.argv[1]=="price":
        adaptive, valid = activate(price),False
    elif sys.argv[1]=="shared":
        from .edge import dispatch
        reply = channel.read(64)
        packet = channel.read(PROOF.size+(9*len(support) if locked else 0))
        adaptive,valid = dispatch(live,packet,reply)
    else:
        raise ValueError("unknown arm")
    programs = catalogue()
    directory = Path(__file__).resolve().parents[1]
    bank = json.loads((directory/"distinction_007b/evidence/design.json").read_bytes())["policies"]
    trees = [bank[k]["tree"] for k in (*map(str,range(8)),"mixture")]
    lengths = compile_prices(programs,trees)
    if adaptive:
        from experiments.distinction_007d.adaptive import Adaptive, service_sheet
        policy = Adaptive(lengths,service_sheet(programs,trees))
    else:
        policy = Governor(lengths,hurdle=1)
    print(json.dumps({"adaptive":adaptive,"accepted":valid,
                      "derivation_loaded":any(__package__+"."+s in sys.modules for s in ("issuer","authority","registry")),
                      "optional_loaded":"experiments.distinction_007d.adaptive" in sys.modules}),flush=True)
    tasks,blocks = [],[]
    targets = json.loads(channel.readline())
    if len(targets)!=h:
        raise ValueError("deployment length")
    for i,table in enumerate(targets):
        if type(table) is not int or table not in allowed or table not in programs:
            raise ValueError("broker scope violation")
        key = policy.choose()
        if adaptive and i%16==0:
            blocks.append(policy.block.copy())
        obs,release = restricted_session(programs[table],trees[key])
        if release["status"]!="exact_given_monotonicity":
            raise ValueError("uncertified task")
        policy.finish(release)
        tasks.append([key,release["table"],[2*q+y for q,y in obs]])
    print(json.dumps({"tasks":tasks,"blocks":blocks},separators=(",",":")))


if __name__=="__main__":
    main()
