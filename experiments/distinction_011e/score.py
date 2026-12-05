"""Family-macro scores on matched, independently audited block summaries (JSON on stdin)."""
from collections import defaultdict
from fractions import Fraction
import json
import sys

METRICS = ("witnessed", "false_alarm", "correct", "wrong", "refused", "ticks", "ineligible")


def scores(records):
    blocks = defaultdict(dict)
    for item in records:
        family, block, arm, values = item
        if arm not in ("active", "coverage") or arm in blocks[family,block]:
            raise ValueError("unmatched arm or duplicate")
        if set(values) != set(METRICS) or any(type(x) is not int or x < 0 for x in values.values()):
            raise ValueError("invalid audited counts")
        blocks[family,block][arm] = values
    families = defaultdict(list)
    for (family,_), pair in blocks.items():
        if len(pair) != 2:
            raise ValueError("missing matched control")
        families[family].append(pair)
    if not families:
        raise ValueError("empty evaluation")
    per_family = {f: {k: str(Fraction(sum(p["active"][k]-p["coverage"][k] for p in pairs),len(pairs)))
                      for k in METRICS} for f,pairs in families.items()}
    return {"per_family_mean_paired_difference": per_family, "macro_difference": {
        k: str(sum(Fraction(v[k]) for v in per_family.values())/len(per_family)) for k in METRICS}}


if __name__ == "__main__":
    print(json.dumps(scores(json.load(sys.stdin)), sort_keys=True))
