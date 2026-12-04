"""Construct the common-minimum broker permit entirely from public tree descriptions."""
import json
from pathlib import Path
from experiments.distinction_007b.learner import decode

DESIGN = Path(__file__).resolve().parents[1] / "distinction_007b/evidence/design.json"


def build():
    design = json.loads(DESIGN.read_bytes())
    policies = design["policies"]
    trees = [decode(policies[name]["tree"]) for name in (*map(str,range(8)), "mixture")]
    classes = {}
    steps = 0
    for table in design["target"]:
        depths = []
        for root in trees:
            node, depth = root, 0
            while node is not None:
                q, no, yes = node
                node = yes if table & (1 << q) else no
                depth += 1
            depths.append(depth)
            steps += depth
        shortest = min(depths)
        key = tuple(j for j,v in enumerate(depths) if v == shortest)
        classes.setdefault(key, []).append([table,depths])
    key = min(classes, key=lambda k:(-len(classes[k]),k))
    return {"minimum":list(key), "rows":classes[key], "path_steps":steps,
            "candidates":len(design["target"])}


def admit_table(table, allowed):
    if type(table) is not int or (allowed is not None and table not in allowed):
        raise ValueError("target outside broker support")
