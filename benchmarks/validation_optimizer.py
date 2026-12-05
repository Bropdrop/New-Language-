"""Version 1 public reference. Delegate decisions, metering and certification to frozen 012D."""
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.distinction_012d.experiment import discover
from experiments.distinction_012d.market import Services, TARGET_CAP, prepare
from experiments.distinction_012d.wire import EVID, need, read


def fixed_validation_optimizer(device, store):
    """Run a four-goal validation workload. Return the inherited parent and full decision receipt."""
    goals = device["val"]["goals"]
    need(len(goals) == 4, "v1 requires four validation goals")
    service = Services(device["rows"], store)
    parent = prepare(device, service, TARGET_CAP)
    receipt = discover("fixed_opt", parent, 0, (), service, store, goals)
    return parent, receipt


def regression():
    targets = read(EVID, "cohort.json")["target"]
    expected = read(EVID, "selections.json")
    parents = read(EVID, "parents.json")
    with TemporaryDirectory() as cache:
        for device, parent, arms in zip(targets, parents, expected, strict=True):
            p, observed = fixed_validation_optimizer(device, Path(cache))
            need(p == parent and observed == arms["fixed_opt"], "archived reference drift")
    return len(targets)


if __name__ == "__main__":
    print(f"Fixed validation optimizer v1 matched all {regression()} archived 012D receipts.")
