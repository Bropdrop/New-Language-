"""Score the frozen policies. An arm without a forecast has no forecast-error estimand."""
import sys
from pathlib import Path

from ..distinction_012d.kernel import index
from ..distinction_012d.market import Services
from ..distinction_012d.wire import need, read, save
from .allocation import EVID
from .instrument import raw_counts
from .run import lookup, roster, seal


def assess(folder, store):
    need(read(folder,"selection-seal.json")==seal(folder, ["model-seal.json","selections.json"]),
         "unfrozen target decisions")
    cohort = roster(folder)
    results = []
    for row in read(folder,"selections.json"):
        rec = cohort[row["group"]][row["id"]]
        svc = Services(rec["rows"], store)
        _, rules = index(rec["rows"],4)
        gold = raw_counts(svc.least, rec["val"]["goals"])
        truth = [gold[a] for a,b in rules]
        p = row["parent"]["root"]
        goals = rec["test"]["goals"]
        parent = lookup(store, p, goals)
        val_parent = lookup(store, p, rec["val"]["goals"])
        scores = {}
        for arm, entry in row["arms"].items():
            receipt = entry["certificate"] if entry["winner"] else p
            work = lookup(store, receipt, goals)
            acquisition = sum(entry["service"].values())+sum(entry["outer"].values())
            errors = None if arm in ("parent", "fixed") else sum(
                abs(x-100*y) for x,y in zip(entry["forecast"],truth,strict=True))
            scores[arm] = dict(acquisition=acquisition, reserved=work,
                               validation_gain=val_parent-entry["val_work"], reserved_gain=parent-work,
                               captured=sum(gold[a] for a,b in entry["offer"]), absolute_centihits=errors,
                               total={str(h):acquisition+h*work for h in (1,16,256)})
        results.append(dict(group=row["group"], id=row["id"], rules=rules, truth=truth,
                            maximum_mass=sum(sorted(truth, reverse=True)[:6]), scores=scores))
    save(folder,"assessment.json",results)


if __name__ == "__main__":
    assess(EVID, Path(sys.argv[1]))
