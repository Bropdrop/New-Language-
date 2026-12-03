"""Publish raw states and the inherited K only. No candidate expressions or private tables."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from experiments.distinction_003c.basis import measure


def key(s):
    k,old = measure(int(s,2),len(s))
    return (len(s),*k,*old)


def plan():
    fibres = defaultdict(list)
    for i in range(1<<15):
        s = f"{i:015b}"
        if s==min(s[j:]+s[:j] for j in range(15)):
            fibres[key(s)].append(s)
    diagnostic = [[s,k] for k,group in fibres.items() if len(group)>1 for s in group]
    others = sorted((f"{i:012b}" for i in range(1,(1<<12)-1)),key=lambda s:(sha256(s.encode()).digest(),s))
    calibration = [[s,key(s)] for s in ["0"*12,"1"*12,*others[:96]]]
    if len(diagnostic)+len(calibration)>900:
        raise ValueError("public schedule exceeds query budget")
    return dict(batches=[diagnostic,calibration],geometry=dict(strings_considered=(1<<15)+(1<<12),
                rotation_representatives=sum(map(len,fibres.values())),full_key_classes=len(fibres),
                nontrivial_classes=sum(len(g)>1 for g in fibres.values()),diagnostic=len(diagnostic),
                calibration=len(calibration),planning_target_queries=0))


if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(plan(),separators=(",",":"))+"\n")
