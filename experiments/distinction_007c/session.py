"""Run governed memory on a stream of broker-owned positive programs, one JSON array per line."""
import argparse
import json
import sys
from experiments.distinction_007b.world import PositiveProgram, catalogue, restricted_session
from .collect import DESIGN
from .governor import Governor, compile_prices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eager", action="store_true", help="use the one-query switching margin")
    args = parser.parse_args()
    bank = json.loads(DESIGN.read_text())["policies"]
    trees = [bank[k]["tree"] for k in (*map(str, range(8)), "mixture")]
    learner = Governor(compile_prices(catalogue(), trees), hurdle=1 if args.eager else 6)
    while True:
        policy = learner.choose()
        line = sys.stdin.readline()
        if not line:
            break
        terms = json.loads(line)
        if type(terms) is not list:
            raise ValueError("expected a JSON array of conjunction masks")
        trace, release = restricted_session(PositiveProgram(tuple(terms)), trees[policy])
        learner.finish(release)
        print(json.dumps({"policy":policy,"observed":trace,"release":release}), flush=True)


if __name__ == "__main__":
    main()
