"""Post-allocation structural diagnostics and sensitivity to repeated requests."""
from itertools import permutations
from ..distinction_012d.reference import inspect_table
from .allocation import read


def product_structure(rows):
    # Enumerate all 2 x 3 coordinate systems. For a product map the first output
    # depends only on the input row and the second only on the input column.
    for order in permutations(range(6)):
        cells = [[order.index(action[x]) for x in order] for action in rows]
        if all(all(v[j]//3==v[3*(j//3)]//3 and v[j]%3==v[j%3]%3 for j in range(6))
               for v in cells):
            return True
    return False


def diagnose(folder, store):
    cohort = read(folder,"roster.json")
    structures = {group:[dict(id=d["id"],constant_action=any(len(set(a))==1 for a in d["rows"]),
                              product=product_structure(d["rows"])) for d in devices]
                  for group,devices in cohort.items()}
    removed = []
    excluded_work = {}
    for row in read(folder,"selections.json"):
        d = cohort[row["group"]][row["id"]]
        seen = {tuple(goal) for split in ("cal","val") for goal in d[split]["goals"]}
        for slot,goal in enumerate(d["test"]["goals"]):
            if tuple(goal) in seen:
                removed.append([row["group"],row["id"],slot])
                for arm,entry in row["arms"].items():
                    receipt = entry["certificate"] if entry["winner"] else row["parent"]["root"]
                    index,miss = inspect_table((store/receipt["table"]).read_bytes())
                    work = index.get(tuple(goal),(None,miss))[1]
                    excluded_work[arm] = excluded_work.get(arm,0)+work
            seen.add(tuple(goal))
    return dict(structures=structures,repeated_reserved_slots=removed,execution_ticks_on_repeats=excluded_work)
