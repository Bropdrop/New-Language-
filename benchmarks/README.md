# Fixed validation optimizer

Use `fixed_validation_optimizer` from `benchmarks.validation_optimizer` as the reference for finite-device solver-search experiments. Version 1 is the published DISTINCTION-012D `fixed_opt` arm. Its archive, tariff, budget and null results for the learned generator remain available. [Scientific rationale and scope](../experiments/distinction_012d/THEOREM.md) · [Paired negative results](../experiments/distinction_012d/README.md)

```sh
python -m benchmarks.validation_optimizer
```

The regression recreates every parent and decision receipt on the twelve original devices. The following example runs the same service on one device. Run from the repository root with Python 3.12.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from benchmarks.validation_optimizer import fixed_validation_optimizer
from experiments.distinction_012d.wire import EVID, read

device = read(EVID, "cohort.json")["target"][0]
with TemporaryDirectory() as directory:
    parent, receipt = fixed_validation_optimizer(device, Path(directory))
    print(receipt["winner"], receipt["val_work"], receipt["spent"], receipt["stop"])
```

A device follows the archived target schema with four six-state transition rows, four calibration and four validation goals, and an eight-goal reserved panel. The workload record includes draw counts for pricing. Supply an existing writable catalogue directory. Preparation returns the certified inherited solver. The decision receipt gives the selected additional equations, validation work, paid proposals, complete service invoice, remaining credit and stop reason. The directory holds content-addressed solver tables.

The optimizer counts how often each eligible suffix occurs before the validation searches stop. It proposes up to six safe equations and keeps the inherited solver on a tie or loss. This minimizes validation execution work in the declared class if the services fit the wallet. New experiments should also compare complete cost against the inherited solver and a strong inexpensive control. The first such experiment purchases one validation profile per target. [012E outcomes](../experiments/distinction_012e/README.md)
