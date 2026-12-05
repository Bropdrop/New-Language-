# DISTINCTION-012C · Does improving discovery compound?

**The preregistered second-generation test succeeded in 0 of 12 paired development trajectories.** Nine first-generation mutable solvers improved on their inherited solver. Six found a further improvement in generation two. In all six, restoring the original generator while keeping the same inherited solver found the same task policy and obtained the same independently verified gain. The other six trajectories also tied their generator-reset controls. [Predeclared endpoint](PROTOCOL.md) · [Paired counterfactuals](evidence/comparison.json)

## What the first generation actually passed down

Three trajectories, all on device 3, inherited a changed generator that prioritized shorter equation proofs. In G1 they beat the fixed archive by 77, 70 and 56 reserved search units. In G2 their new solvers saved 1,120, 980 and 854 units beyond the inherited solver. Resetting only the generator found the identical new solver at exactly the same validation spend in each pair. Keeping the ranking saved **4,662 ticks per trajectory**, or **13,986** altogether, by avoiding later exploration. There was a real, narrower economic benefit after discovery. Nine trajectories inherited the empty generator; they are in the denominator and provide no evidence for a nontrivial edit.

At G3 the carried and reset generators again tied on all twelve reserved gains. Six continuations inherited a changed ranking. Three spent less, three spent more and six tied, with a net saving of 20,940 ticks. The supplemental time-to-winner accounting also went in both directions at G3. All arm histories remain available, including full resets, solver-only resets, early frontier exhaustion and budget stops. [Stage selections](evidence/selections.json) · [Complete held-back scores](evidence/assessments.json)

## Equal complete budgets

Each method had **118,585,202 tariff ticks** across the 36 device/stream/generation stages. Budgets matched exactly within each stage. Every validation included real cold searches, full-state proof/compilation, a separately implemented numerical check, comparisons and certificate storage. The validation column below includes the common public-bound validation and is a component of total spending. The remaining invoice covers source acquisition and verification, code and data, workload allocation, proposals, archive/cache access, held-back execution and certification. Unspent funds expired. All arms independently returned 216 correct least programs and 72 correct bounded exclusions on the 288 reserved development requests.

| Method | Candidate sets validated, including roots | Validation certificate ticks | Total spent | Reserved solver work |
|---|---:|---:|---:|---:|
| Unchanged generator, sequential additions | 235 | 14,573,554 | 37,351,608 | 1,967,314 |
| Fixed-generator evolutionary archive | 180 | 11,780,874 | **34,517,246** | 1,953,727 |
| Mutable-generator evolutionary archive | 207 | 13,100,006 | 36,454,178 | **1,953,321** |

The mutable archive saved 406 reserved search units relative to the fixed archive across the three generations and cost **1,936,932 more ticks** overall. On G2 the mutable lineage gained 7,049 units beyond its own inherited solver; its learning bill alone was 3,825,374 ticks. The single reserved batch did not repay that discovery cost. These are logical work and storage prices. Wall time and memory are reported separately. [Tariff and escrow](TARIFF.md) · [Full invoices and stopping counts](claim_ledger.json) · [Host measurement](runtime.json)

| Reserved gain over the arm's own parent | G1 | G2 | G3 |
|---|---:|---:|---:|
| Unchanged generator | 13,471 | 5,922 | 8,267 |
| Fixed archive | 16,446 | 7,049 | 10,080 |
| Mutable archive | 16,649 | 7,049 | 9,821 |
| Mutable, same task and reset generator | — | 7,049 | 9,821 |

The unchanged generator still searches and can improve its solver. Fixed and mutable archives branch within each generation and pass only their validation-selected champion across boundaries. Each stage admits up to two additional equations under a six-equation cap. Device 0 used its entire two-equation vocabulary in G1; device 2 selected the empty policy throughout. These limits and the small number of devices matter when interpreting the null result. [Mechanisms and assumptions](THEOREM.md)

## When were the future workloads fixed?

The project committed the actual 144 validation and 288 reserved vectors in all 36 batches, with no within-device overlap, before evaluating a modification. The workload digest is `0a7f3bdbd08fec2bea0850a7152d54914de2ea0e0f3db03180ab5468cd43e1ae`. The original [protocol bytes](preregistered-protocol.json) remain hashed in the frozen design; the displayed Markdown moves one trailing space into a line break. Then the implementation and tariffs were frozen. All 180 primary and counterfactual session selections were committed before opening reserved scoring. Repeating selection with every reserved vector and reserved digest removed gave byte-identical decisions. [Workload freeze](https://github.com/Bropdrop/VCE/commit/6b55760) · [Method freeze](https://github.com/Bropdrop/VCE/commit/36d08f9) · [Selection freeze](https://github.com/Bropdrop/VCE/commit/94a12a0)

## Reproduce

```sh
python -m experiments.distinction_012c.replay
```

The replay verifies preservation and evidence manifests, reconstructs the workload and selection seals in order, regenerates every invoice, and runs negative controls. The audit reconstructs allocation, the raw shortlex census, archive ancestry, paid validations, escrow stops and every reserved comparison independently of the selection code. The paired ledger contains complete ancestry costs even for forks discarded after scoring. No earlier scientific archive was modified. [Independent checker](verify.py) · [Controls](evidence/controls.json) · [Preservation](preservation.json)

These are three streams on each of **four known development devices**. Different requests or generations do not constitute independently held-out families. Independent-family CEI evaluation and independently governed deployment remain **NOT_RUN**. Custodian and auditor appointment, a signed timestamped commitment and an auditable release remain external prerequisites. The study authorized offline benchmark computation only and performed no deployment or protected dispatch. [Independent custody requirements](../distinction_011e/CUSTODY.md) · [Authority boundary](../distinction_012b/GOVERNANCE.md)
