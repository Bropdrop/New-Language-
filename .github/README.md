# VCE

When two states look identical to a predictor but produce different outcomes, what extra measurement would let it tell them apart? VCE studies this question on rings of binary cells. A deterministic investigator can observe populations, propose a measurement and submit a predictor. A separate checker tests the contradiction, the repair and the cost of expressing it.

[Research guide · all 14 milestones and the independent review](../RESEARCH.md)

## Latest result · When are two operators necessary?

**Sixteen constructed tasks require two added operators under a 40-bit expression budget.** In DISTINCTION-005D the target is the number of ones after one update by a fixed five-input Boolean rule. The budget charges the whole predictor, including operator definitions and calls. All sixteen tasks have a 39-bit repair certified for every positive initial ring length.

For example, the rings `00010100110111` and `00010011010111` agree on every inherited measurement. After one update they contain **4** and **5** ones. A predictor using only those measurements must give the same answer for both. A program using AND and OR recovers the correct population; exhaustive checking excludes every expression using at most one added operator within 40 bits. [Worked example and proof](../experiments/distinction_005d/README.md)

| Smallest extension that suffices at 40 bits | Distinct target rules |
|---|---:|
| Original grammar | 1 |
| One added operator | 24 |
| Two added operators | 16 |
| Impossible with up to two | 8 |

The census tested 49 distinct rules against 137 sets of available operators: the original grammar, every binary operator individually and every unordered pair. Of **6,713** combinations, **1,160** were certified possible, **5,553** certified impossible and **0** unresolved. Each possible result includes a predictor and a verified minimum bit length. The eight exclusions in the last row were archived uniform draws. The panel also includes deliberately constructed tasks, so these counts describe this benchmark. [Results by rule](../experiments/distinction_005d/evidence/worlds.csv) · [Results by operator set](../experiments/distinction_005d/evidence/registries.csv) · [Completeness proof](../experiments/distinction_005d/THEOREM.md)

## Reproduce the census

From the repository root, on Linux with Python 3.12 and GNU `sha256sum`, run

```sh
python -m experiments.distinction_005d.reproduce
```

The command verifies the archived hashes, regenerates the results in a temporary directory and independently checks the minimum sizes, all-length certificates and failure controls. [Replay code](../experiments/distinction_005d/reproduce.py) · [CI runs](https://github.com/Bropdrop/VCE/actions/workflows/distinction-005d.yml)

## What remains open

The experiments establish operator necessity relative to a supplied language and a stated budget. The cost study measured discovery, verification and execution separately; a shorter predictor can cost more overall on a short run. Autonomous grammar invention, transfer to other world families and a general speed advantage remain open. The proposed blinded single-model study has not run. [Cost comparison](../experiments/distinction_005c/README.md) · [Proposed study](../NEXT_EXPERIMENT.json)
