"""Score a prefix of one world's exact observations against the committed public schedule."""
import argparse
import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent / "evidence"


def diagnose(plan, populations):
    states = plan["endpoints"]
    if len(populations) > len(states) or any(type(y) is not int or not 0 <= y <= len(s)
                                             for s,y in zip(states,populations)):
        raise ValueError("invalid population transcript")
    observed = dict(zip(states,populations))
    for pair in plan["pairs"]:
        a,b = pair["a"],pair["b"]
        if a in observed and b in observed and observed[a]!=observed[b]:
            return dict(status="witness", endpoints=[a,b], populations=[observed[a],observed[b]])
    if len(populations)==len(states):
        return dict(status="K_sufficient_at_every_positive_length")
    done14 = all(s in observed for p in plan["pairs"] if len(p["a"])==14 for s in (p["a"],p["b"]))
    return dict(status="incomplete", sufficient_at_14=done14, next_state=states[len(populations)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("populations",nargs="*",type=int,help="exact labels in the published endpoint order")
    args = parser.parse_args()
    print(json.dumps(diagnose(json.loads((EVIDENCE/"basis.json").read_text()),args.populations),indent=2))
