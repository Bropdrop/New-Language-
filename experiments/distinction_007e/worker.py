"""Common local deployment host. Decide at launch, then accept broker programs on stdin."""
import argparse
import json
import sys
from pathlib import Path
from experiments.distinction_007b.world import PositiveProgram, catalogue, restricted_session
from experiments.distinction_007c.governor import Governor, compile_prices

OPTIONAL = "experiments.distinction_007d.adaptive"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("eager","adaptive","gate"))
    parser.add_argument("--receipt", default="")
    parser.add_argument("--pin", default="")
    parser.add_argument("--install-price", type=int, default=128)
    args = parser.parse_args()
    if args.mode == "gate":
        from .controller import admit
        try:
            packet, pin = bytes.fromhex(args.receipt), bytes.fromhex(args.pin)
        except ValueError:
            packet, pin = b"", b""
        purchase = admit(packet, pin, args.install_price, 32)
    else:
        purchase = args.mode == "adaptive"
    directory = Path(__file__).resolve().parents[1]
    policies = json.loads((directory/"distinction_007b/evidence/design.json").read_bytes())["policies"]
    trees = [policies[k]["tree"] for k in (*map(str,range(8)), "mixture")]
    programs = catalogue()
    lengths = compile_prices(programs,trees)
    if purchase:
        from experiments.distinction_007d.adaptive import Adaptive, service_sheet
        prices = service_sheet(programs,trees)
    print(json.dumps({"purchased":purchase, "optional_loaded":OPTIONAL in sys.modules,
                      "service_sheets":int(purchase)}),flush=True)

    # The parent opens the target stream only after reading the decision above.
    streams = []
    for line in sys.stdin:
        backend = Adaptive(lengths,prices) if purchase else Governor(lengths,hurdle=1)
        tasks, blocks = [], []
        for i,terms in enumerate(json.loads(line)):
            action = backend.choose()
            if purchase and i % 16 == 0:
                blocks.append(backend.block.copy())
            program = PositiveProgram(tuple(terms))
            trace, release = restricted_session(program, trees[action])
            if release["status"] != "exact_given_monotonicity":
                raise ValueError("unverified release")
            backend.finish(release)
            tasks.append([action,release["table"],[2*q+y for q,y in trace]])
        if len(tasks) != 512:
            raise ValueError("incorrect target horizon")
        streams.append({"tasks":tasks,"blocks":blocks})
    if len(streams) != 32:
        raise ValueError("incorrect deployment volume")
    print(json.dumps(streams,separators=(",",":")))


if __name__ == "__main__":
    main()
