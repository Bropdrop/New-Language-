# New Language

**Research into finding what a representation cannot distinguish, and developing a more useful language of explanation.**

**Status:** the exact deterministic pilot, DISTINCTION-001, is complete. Autonomous invention of a new grammar has **not** yet been demonstrated.

## The research question

Can a single investigator prove that its current concepts are insufficient, then introduce a compact concept that repairs the failure?

Here, a *grammar* means the allowed building blocks of a representation: counts, relationships, logical operators, and composition rules. Finding an expression within a supplied grammar and introducing an operator absent from that grammar are different achievements.

## First result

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

## Reproduce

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

## Next milestone: grammar expansion

The next target is a single model in hidden nonlinear worlds, able to propose an operator or composition rule absent from its starting feature language. Compare certificate-driven exploration against equal-budget controls, hold out whole world families, and charge all interpreter changes, failed proposals and certification work.

See [the roadmap](ROADMAP.md) and [the proposed experiment](NEXT_EXPERIMENT.json). This next study has not been run.

## Attribution and limits

Counterexample-guided abstraction refinement, counterexample-guided synthesis and compression-progress motivation are existing research traditions. The seed pair is a known homometric pair, explicitly given in Jedrzejewski and Johnson's [The Structure of Z-Related Sets](https://arxiv.org/pdf/1304.6608), Example 2. Preservation of homometry by repetition is also known. See [sources](sources.json).

No historical novelty claim is made for these ingredients. The current pilot does not show that an LLM invented its grammar or establish anything about subjective curiosity. No conversations between agents or paid inference were used.
