"""Public benchmark broker. The two output files separate fitting input from table identities."""
from collections import defaultdict
from pathlib import Path
import json
import sys

from experiments.distinction_004a.collect import population

HERE = Path(__file__).resolve().parent


def panel():
    origins = defaultdict(list)
    prior = json.loads((HERE.parent/"distinction_005b/evidence/allocation.json").read_text())["tables"]
    for t,label in ((prior[0],"005B AND"),(prior[2],"005B sparse parity")):
        origins[t].append(label)
    for cohort in ("evidence","confirmation"):
        old = json.loads((HERE.parent/"distinction_005c"/cohort/"allocation.json").read_text())
        for j,t in enumerate(old["tables"]):
            origins[t].append(f"005C {cohort} {j+1}")
    gates = [1,2,4,7,8,11,13,14]
    for a in gates:
        for b in gates:
            if a==b:
                continue
            table = 0
            for w in range(32):
                z = w>>4
                for j,g in enumerate((a,b,a,b)):
                    z = (g>>(z+2*(w>>(3-j)&1)))&1
                table |= z<<w
            origins[table].append(f"fold {a} {b}")
    return [dict(table=t,origins=names) for t,names in origins.items()]


def generate(d):
    tasks = panel()
    diag = json.loads((HERE.parent/"distinction_004c/evidence/plan.json").read_text())["states"][:12]
    states = diag+["0"*15]+["".join(str((m>>i)&1) for i in range(15)) for m in range(1,256,2)]
    labels = [[population(row["table"],s) for s in states] for row in tasks]
    for name,record in (("panel",tasks),("observations",dict(states=states,labels=labels))):
        (d/(name+".json")).write_text(json.dumps(record,indent=1)+"\n")


if __name__=="__main__":
    generate(Path(sys.argv[1]))
