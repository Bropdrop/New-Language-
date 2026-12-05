# Verified Concept Evolution (VCE) — Foundational New Language pilot

> **Start with the current VCE project overview:** [.github/README.md](.github/README.md) · [Full verified research index](RESEARCH.md) · [Independent reviewer guide](REVIEWER_GUIDE.md).
>
> This document preserves the original research pilot and its evidence. For recent concept construction, semantic transfer and bounded self-improvement results, use the current overview and research index above.

## Original New Language research

**Research into finding what a representation cannot distinguish, and developing a more useful language of explanation.**

**DISTINCTION-001** completed the supplied-grammar pilot. **DISTINCTION-002A** independently verified an author-supplied representation extension on 131,070 states of one nonlinear world. **DISTINCTION-002B** found and independently verified a second extension beyond the improved representation for the two-step target. **DISTINCTION-003A** ran the rule-withheld deterministic pilot. Both strategies found exact predictors, and neither supplied a fresh-instance witness under the observation budget. The blinded model study remains proposed.

## The research question

Can a single investigator prove that its current concepts are insufficient, then introduce a compact concept that repairs the failure?

Here, a *grammar* means the allowed building blocks of a representation: counts, relationships, logical operators, and composition rules. Finding an expression within a supplied grammar and introducing an operator absent from that grammar are different achievements.

## DISTINCTION-001 — supplied-grammar pilot

The binary rings `110010100000` and `110100010000` have equal population and equal aggregated pair statistics at every cyclic separation. Under `next[i] = current[i] XOR current[i+1]`, their populations after three ticks are **4** and **8**.

No predictor restricted to those initial summaries can predict both correctly. A four-cell parity count repairs the prediction. The solver recovers that count inside an author-supplied grammar.

![Verified trajectories](figures/verified_collision.png)

| Measurement | Verified result |
| --- | --- |
| Exact census | 131,070 states across ring sizes 1-16 |
| First obstruction for this target | Size 12; all smaller positive sizes exhausted |
| Accuracy ceiling for the old representation at size 12 | 3,976 / 4,096 = 97.0703125%, under uniform inputs |
| Recovered expressions | Seven horizons, within the supplied grammar |
| Transfer checks | 863,744 predictions on sizes withheld from synthesis, zero mismatches |
| Independent verification | Separate cell-list implementation replayed the census and every transfer check |
| Ledger versus restart | 140 paired comparisons; about 0.008589% aggregate cell-work saving, effectively a tie |
| Nonlinear control | Every one of the 128 supplied single-parity templates refuted |
| General result | Written proofs extend the obstruction to arbitrarily large rings and dyadic-scaled horizons |

The work proxy includes final certification but excludes Python control overhead and memory costs. This pilot does not support a meaningful efficiency advantage from retaining counterexamples.

## Reproduce DISTINCTION-001

Python 3.10+; standard library only for the experiment and verifier:

```bash
python run_experiment.py
python verify.py
```

The independent verifier imports none of `world.py`, `synthesis.py`, or `run_experiment.py`. The GitHub verification workflow checks the committed manifest and evidence, reruns the experiment, and checks the new evidence.

To regenerate the optional PDF and figure, install `matplotlib` and `reportlab`, then run `python make_report.py`.

## Evidence

- [Research note](Missing_Distinction_Research_Note.pdf)
- [Definitions and complete written proofs](THEORY.txt)
- [Summary](results/summary.json) and [independent replay](results/verification.json)
- [Exact witnesses and census](results/certificates.json)
- [Collision-triggered repair](results/triggered_repair.json)
- [Raw benchmark](results/benchmark.csv)
- [Claim ledger](results/claim_ledger.json) and [research log](RESEARCH_LOG.txt)

Written general proofs, exhaustive finite verification and sampled checks are distinguished explicitly. No proof-assistant compilation is claimed.

## DISTINCTION-002A — offline representation extension

Two eight-cell rings have the same population and every cyclic pair mismatch count, yet their populations after one nonlinear step are 6 and 4. The supplied triple count `T111` is 1 and 0 on these inputs. At length eight it raises the optimal uniform exact-match accuracy from 248/256 (96.875%) to 256/256. A separate cell-list verifier checked the submitted repair on all 510 development states of lengths 1–8 and all 130,560 reserved states of lengths 9–16, with zero errors.

The framework accepts bounded JSON feature definitions and prediction expressions. It checks the separation certificate and the predictive repair separately. A control predictor fit both witness targets and still failed on 121,118 states. Run the manifest check, regeneration, independent replay and controls from the repository root.

```bash
bash experiments/distinction_002a/reproduce.sh
```

The experiment used an author-supplied example in one known world family and made zero model or paid inference calls. See the [contract, derivation, work counts and reproduction commands](experiments/distinction_002a/README.md).

## DISTINCTION-002B — a second information-bearing measurement

The two six-cell states `110100` and `101100` share every cyclic pair mismatch count and the 002A triple count. After two nonlinear updates their populations are 3 and 2. A signed count of five initial-state motifs is 0 and −1 on this pair. Adding it raises the six-cell uniform accuracy ceiling from 58/64 to 64/64 and gives an exact predictor on all 131,070 states at lengths 1–16.

The development investigation derived the feature by local Boolean expansion after checking all 256 three-cell rules on every eight-cell state. The proposal was frozen before evaluating lengths 13–16. The independent replay also checked the general cyclic identity on all 32 five-cell neighbourhoods. See the [derivation, costs, controls and claim ledger](experiments/distinction_002b/README.md).

```bash
bash experiments/distinction_002b/reproduce.sh
```

## DISTINCTION-003A — rule-withheld deterministic pilot

Two deterministic investigators used the same bounded synthesis procedure on four matched fresh local-rule instances and two controls. Each received only 32 twelve-cell population observations. Both strategies found predictors that passed every state at lengths 1–16 on every instance. Neither submitted an observed equal-R2 pair with different targets, so both scored **0/4 certified fresh extensions**. After freeze, the independent evaluator verified actual R2 information loss in all four fresh instances.

The study records its failed certificate searches, direct-simulation reference, costs, and an operator packet for a future single-model trial. Experimental model calls and paid inference calls were zero. [Pilot evidence and reproduction](experiments/distinction_003a/README.md) · [Fresh-session instructions](experiments/distinction_003a/RUN_MODEL.md)

## Proposed blinded model study

The next target is a single model in hidden nonlinear worlds, able to propose an operator or composition rule absent from its starting feature language. Compare certificate-driven exploration against equal-budget controls, hold out whole world families, and charge all interpreter changes, failed proposals and certification work.

See [the roadmap](ROADMAP.md) and [the proposed experiment](NEXT_EXPERIMENT.json). This next study has not been run.

## Attribution and limits

Counterexample-guided abstraction refinement, counterexample-guided synthesis and compression-progress motivation are existing research traditions. The seed pair is a known homometric pair, explicitly given in Jedrzejewski and Johnson's [The Structure of Z-Related Sets](https://arxiv.org/pdf/1304.6608), Example 2. Preservation of homometry by repetition is also known. See [sources](sources.json).

No historical novelty claim is made for these ingredients. The current pilot does not show that an LLM invented its grammar or establish anything about subjective curiosity. No conversations between agents or paid inference were used.
