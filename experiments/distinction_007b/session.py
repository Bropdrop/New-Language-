"""Run one isolated query policy on a positive program or an untrusted bit oracle."""
import argparse
import json
from .experiment import HERE, read
from .world import PositiveProgram, restricted_session, raw_session


def main():
    p = argparse.ArgumentParser()
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--positive-terms", type=int, nargs="*", metavar="MASK",
                        help="broker-owned positive conjunction masks, 0 through 15")
    source.add_argument("--raw", action="store_true", help="interactive unrestricted bit oracle")
    p.add_argument("--budget", type=int, choices=range(17), default=16)
    p.add_argument("--episode", type=int, choices=range(8), help="use a retained choice from this episode")
    args = p.parse_args()
    if args.raw:
        if args.episode is not None:
            p.error("episode policies require a positive program")
        transcript, result = raw_session(lambda q: int(input(f"input {q:04b}, observed bit? ")), args.budget)
    else:
        d = HERE/"evidence"
        name = "minimax"
        if args.episode is not None:
            name = str(read(d/"selection.json")["episodes"][args.episode]["memory"])
        tree = read(d/"design.json")["policies"][name]["tree"]
        transcript, result = restricted_session(PositiveProgram(tuple(args.positive_terms)),tree,args.budget)
    print(json.dumps({"transcript":transcript,"certificate":result},indent=2))


if __name__ == "__main__":
    main()
