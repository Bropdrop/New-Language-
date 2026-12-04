"""Stream positive programs to the broker. Each line supplies a JSON array of term masks."""
import json
import sys
from experiments.distinction_007b.world import PositiveProgram, restricted_session
from .adaptive import Adaptive
from .collect import resources


def main():
    _, trees, lengths, fees = resources()
    policy = Adaptive(lengths,fees)
    for _ in range(512):
        choice = policy.choose()
        line = sys.stdin.readline()
        if not line:
            break
        terms = json.loads(line)
        if type(terms) is not list:
            raise ValueError("expected a JSON array of positive term masks")
        trace,release = restricted_session(PositiveProgram(tuple(terms)),trees[choice])
        policy.finish(release)
        print(json.dumps({"hurdle":policy.block[0],"proposed":policy.proposal,"policy":choice,
                          "latched":policy.latched,"observed":trace,"release":release}),flush=True)
    else:
        if sys.stdin.readline():
            raise ValueError("512-task deployment limit")


if __name__=="__main__":
    main()
