# DISTINCTION-010B · Can the investigator discover what machinery it needs?

From accept/reject examples alone, a deterministic investigator constructed three different ways of recognizing words. It learned to cancel matched nested pairs, cancel opposite symbols to test balance, and **give a spare symbol the meaning of a completed packet**. No task identifier, matching relation, packet operation or solution template entered its process. The researchers supplied a mutable sequence, literal matching, local replacement, a spare cell value, simple readouts and an exhaustive search. [Frozen protocol](PROTOCOL.md) · [Standalone investigator](learner.py)

| Four assignments per development family | Observed failures of symbol counts | Rule learned, up to renaming | All-length repair |
|---|---:|---|---|
| Typed nesting | 4/4 | Erase ab and cd; accept empty | 4/4 by cancellation |
| Equal counts of a and b, other letters forbidden | 0/4 | Erase ab and ba; accept empty | 4/4 by signed balance |
| Repeated two-letter packets | 4/4 | Replace ab by m and ma by a; accept singleton m | 4/4 by supplementary reachable-prefix proof |

The twelve unscreened assignments gave eleven distinct source languages. The finite check covered all 21,504 words of lengths five through seven per assignment, with zero errors across 258,048 fresh cases. The four controls are separate. Constant true, empty only and literal 0 required no rewrite rules. Length parity exhausted the rewrite grammar with no source-compatible program. A two-state finite automaton solved parity at every length. [All submissions](evidence/submissions.json) · [Finite refutations and coverage](evidence/opening.json)

## What did the learner actually construct?

In one task, `23` and `32` have identical symbol counts and labels 1 and 0. The learner wrote `23 → 4`, `42 → 2` and the readout “accept exactly the residual word 4.” On `2323` its buffer becomes `423`, then `23`, then `4`. The symbol 4 never occurred in any input. This 27-bit program gives it a meaning through two executable rules. All four packet assignments used the spare symbol. A supplementary census excluded **all 23,877** descriptions restricted to the original four symbols, at the same two-rule budget. The complete five-symbol census covered **93,728** descriptions per task by independent truth signatures. Larger programs and other substrates are outside that exclusion. [Census and certificates](evidence/report.json)

Nesting required a different kind of resource. Even six pending openers have 64 distinguishable continuations in the sense that each of the 64 prefixes has a closing suffix that accepts it alone. At general depth m the bound is 2^m states for an exact one-pass finite-state recognizer. The learned rules use a mutable buffer and repeated local scans. For equal counts, the inherited count representation was already sufficient. A correct program on that family earns no missing-information diagnosis.

The predeclared proof discharged **8/12** fresh assignments. For all four packet assignments the primary checker preserved the true counterexample `44` to its “all irreducibles” condition. This buffer would represent two packets to the evaluator but fails the learner's readout. A separately identified post-opening proof established soundness for every irreducible and checked closure on all prefixes of valid inputs. Only three live combinations of buffer and recognizer state were reachable. This certified the original four frozen programs without revising them. [Written proofs and scope](THEOREM.md) · [Independent proof checker](proof.py)

## Did reuse pay for construction?

Each task had to predict all 96 decisions on longer words given as concatenation circuits. The frozen learner received no target observations. This is a change in input structure with deliberately preserved semantics. Each row is scored on the same twelve fresh assignments.

| Arm | Exact complete profiles /12 | Total ticks |
|---|---:|---:|
| Learned rewrite program | 12 | 6,177,492 |
| Same program with permuted inputs | 0 | 6,199,092 |
| Exhaustive two-state DFA fit | 0 (12 abstentions) | 310,815 |
| Raw response cache, false on misses | 0 | 260,882 |
| Source-free whole-profile prior mode | 1 | 1,494,718 |
| Source-assisted reference given the family catalogue | 12 | 363,440 |

Each source-using arm paid for 4,092 fresh observations. The learned arm installed 276 program bits and spent 5,956,659 logical units on construction and execution. The explicit family catalogue was cheaper when available to the reference. The source-free reference maximizes expected whole-profile matches for the published distribution and isolated packet interface. The counts are implementation-specific proxies. A substring call receives a single tick regardless of word length. Whole-profile correction, source fees, installation, executable bytes and target checking are included in the tariff. Research-only census and reserved certification are separate. [Tariff](TARIFF.md) · [Invoices and task-level results](evidence/report.json)

## Boundaries and reproduction

This is evidence for constructing a task-specific mechanism without a menu of named mechanisms. The underlying rewrite engine, readout and bounded search were human-designed. The nesting proof establishes a one-pass memory requirement; it does not identify a unique implementation. The target circuit semantics and all three families have development provenance. General economic advantage, invention of the underlying computational substrate and transfer to independently withheld families remain open. A fresh external evaluation still requires independent custody. [Custody protocol](../distinction_006c/FUTURE_EVALUATION.md)

Run from the repository root on Linux with Python 3.12

```sh
python -m experiments.distinction_010b.replay
```

The replay verifies manifests and independently reconstructs every frozen submission, exclusion, score and certificate. It exercises corrupted observations, fabricated witnesses, truncated censuses, forbidden operations, incomplete coverage and a refuted proof condition. Source workers are staged with only the investigator script and their ordered labels. This is a trusted software interface on a shared host. Zero experimental model calls and zero paid inference calls. Use `--runtime /tmp/010b-runtime.json` for phase wall times, peak parent RSS and maximum child RSS. [Local replay measurements](runtime.json) · [Controls](evidence/controls.json)

Starting main was `2e99eefbf75e9711368c83b79c610f3512b288cb`. The inventory covers 904 of its 906 files, including every scientific archive. The two research entry guides were updated. Protocol, design, allocation commitment and submissions froze at `7185ff9`, `c52b6c6`, `e01c201` and `90a4ed1` respectively. [Preservation inventory](BASELINE.sha256) · [Claim ledger](claim_ledger.json)
