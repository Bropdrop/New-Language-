# DISTINCTION-005A · discover a measurement with the motif basis withheld

**In all eight fresh worlds, the investigator found a contradiction under its inherited measurements and composed a new measurement that repaired prediction. All eight repairs used existing operators.** The investigator received no five-input motif dictionary, public contrast basis, solved coefficients or archived query schedule. The evaluator certified each frozen predictor for one synchronous update at every positive initial ring length. [Protocol](PROTOCOL.md) · [Claim ledger](claim_ledger.json) · [Per-world certificates](evidence/verification.json)

## A fresh-world example

For the first fresh table (1368271253), the investigator observed populations **9 and 10** on `000000000010011` and `000000000011001`. Both states have n=15, W=3, D₁…D₇=(4,6,4,4,6,6,6), T111=0, f2=2, and all three inherited four-input motif counts zero. Every predictor restricted to that K must return one value for both states.

Start a binary field at the initial cells. Read each program left to right. S takes the value at the next cyclic position. X takes the pointwise XOR of the current field with the initial cells. Write P(program) for the sum of the resulting field. For example, `SSSXSX` measures the number of starting positions at which x[i], x[i+1] and x[i+4] have odd parity. Neither this program nor those offsets were supplied as a candidate.

The investigator's actual new measurement for this world was

    g = −P(SSSXSX) − 2P(SSXSSX) − 2P(SSXSXSX) − 5P(SXSSSX) − P(SXSSXSX).

Its frozen predictor was

    Y = (8n + 8W − 16C1 − 14C2 + 2C4 + 24T111 + 4f2
         + 12M(11?1) − 16M(1111) + g) / 8.

On the witness the inherited numerator is 138 on both states. The synthesized measurement gives **−66 and −58**, so the two predictions are exactly 9 and 10. This proves that g carries information absent from K. Its correctness away from the pair follows separately from evaluation. [Frozen observations, expressions and rejected candidates](evidence/transcripts.jsonl)

## What was supplied and what was searched

K contains length, population, the complete cyclic mismatch spectrum, T111, opaque f2 and the three inherited four-input counts. The broker supplies K values with the raw initial states. The original signed definition of f2 is preserved. No decomposition of f2 into the withheld basis enters the investigator. C_d is computed from W−D_d/2 after reducing the displacement modulo n.

The query planner uses raw states, rotation equivalence and K alone. All 799 least-rotation representatives in the 399 nontrivial length-15 fibres were queried in deterministic order. The investigator reported its earliest observed collision before receiving 98 calibration labels at length 12. The queries make same-key comparisons readily available. This pilot measures expression construction with that assistance. It does not measure optimal query selection. [Complete public query states and K values](evidence/plan.json)

The investigator first tried a K-only rational linear fit. It then generated programs by operator count, through ten steps and up to six shifts, eliminating duplicate local functions. At each layer it tested single counts with inherited terms, then combinations of independent counts, stopping at the first admissible exact fit to all observations. Every generated candidate, its disposition, and the complete feature and predictor definitions are in the transcript. The order, interpreter, linear fitting policy, limits and possible four-bit binary declarations were authored for this milestone. The actual programs and their weights were selected by this procedure. The candidate programs operate on fields of arbitrary ring length and may access a seven-cell window; the investigator has no target rule, width-five selector, support-mask list or expected rank. [Investigator source](investigator.py)

Each world ran in a new process from a temporary directory containing precisely the frozen investigator source. The process used Python isolated mode with standard-library imports. The broker provided the two public batches and population replies over standard I/O. The verifier checks the stage inventory, source hash, audited import list and exact messages. This is an auditable boundary for trusted deterministic code running with host user permissions. The implementation author knew the earlier science. No adversarial isolation, blinded model behaviour or autonomous choice of the starting language was tested. [Broker](collect.py) · [Independent verifier](verify.py)

## Results

| Outcome | Eight fresh unscreened tables | Four fixed controls |
|---|---:|---:|
| Observed full-K contradiction | 8 | 2 |
| Separating measurement and certified repair | 8 | 2 |
| Certified inherited-only predictor | 0 | 2 |
| Certified at every positive initial ring length | 8 | 4 |
| New operators in a submission | 0 | 0 |
| Terminal failures, budget exhaustion or retries | 0 | 0 |

Four-cell parity and the inherited f2 fixture both fit the inherited columns on the first attempt. The sparse parity control recovered `P(SSSXSX)` as its entire predictor. Five-input AND required a combined expression in the chosen search. The eight fresh features had 4–6 nonzero programs, costing 56–86 compact JSON bytes per feature and 222–293 bytes for complete submissions under the published interpreter. Similar subexpressions recur across worlds because they share a deterministic search order. This does not establish description or operator minimality.

**Operator provenance is evaluated separately from information gain.** An original-language submission uses only initial cells, shift, XOR, sums and bounded scalar arithmetic. A fallback can declare one explicit binary map on the current field and original cell. The evaluator classifies that four-bit map by its semantics. On independent binary inputs the original homogeneous linear field operations can express exactly zero, the two projections and XOR. A shift of linear inputs and an XOR of linear inputs remain linear and zero at zero. The other twelve binary truth tables therefore extend the site-operator set. For a submitted program the evaluator also checks its *effective* local truth function on all 128 bit patterns. A declaration can be a real operator addition while a particular use, such as AND of a field with itself, computes an old function. This classification applies at the local-field type. Scalar observation sums cannot be fed back into fields. It provides no claim that a new scalar feature requires a new primitive. In the pilot there were **zero operator declarations**. The evaluator's examples of genuine additions were authored interface controls. [Control records](evidence/controls.json)

## Why the prediction certificates extend beyond the finite tests

The evaluator interprets each frozen program recursively on individual cell bits, independently of the investigator's word-parallel interpreter. The local numerator, including inherited terms and f2, depends on at most eight consecutive bits (the last permits C7). Let L(u) be its integer value on each of the 256 local patterns. For each support m, Boolean subset inversion gives its monomial coefficient. Summing monomials over all ring positions makes translates of the same support equivalent. The verifier subtracts the smallest offset from each nonempty support and adds its coefficients. It performs the same expansion for the private table value times the submitted denominator. Equality on all grouped coefficients proves identical cyclic sums for every positive ring length. On rings shorter than the window, repeated offsets simply substitute the same cell for multiple inputs; the Boolean identity still holds.

Separately, the actual public interpreter ran on all 131,070 binary strings of lengths 1–16 per table. A cell-window checker replayed every output numerator and compared it with the denominator times the true next population. It found **zero errors across 1,572,840 predictions**, including **1,130,472** on reserved lengths other than 12 and 15. This gives per-table all-length certificates and finite execution results. It supplies no family-wide guarantee for the bounded search. Eight fresh worlds are eight experimental units.

Counting parities can express nonlinear population functions: products of local bits admit rational expansions using parity indicators on subsets. This helps explain why a parity-based composition language can repair these worlds without a new local primitive. It also limits the interpretation of success: the search had access to a deliberately expressive language.

## Cost and reproduction

Planning examined 36,864 strings, including 2,192 rotation classes at length 15, with zero target queries. Collection made **897 population observations per world**, 10,764 in total. This is a differently budgeted investigation from 004C. Across all twelve worlds the search considered 2,355 program strings and evaluated 512 distinct local functions counted separately per world and pass. It performed 459,264 candidate–state evaluations, 2,459,574 field steps during those evaluations and 5,252,832 elimination-cell updates. These are partial work proxies. The archive retains 117 failed single-count and 79 failed joint consistency checks in addition to duplicate and dependent programs. The ten certified extensions and two inherited-only fits required no fallback pass. Experimental model calls and paid inference calls were zero. [Search costs](evidence/verification.json) · [Separate Linux timing and peak RSS sample](runtime/local.json)

Run from the repository root with Python 3.12 and GNU sha256sum:

```sh
python -m experiments.distinction_005a.reproduce
```

The replay checks the 242-file starting inventory and new manifests, regenerates the label-free schedule, reopens the precommitted allocation, reruns each staged investigator and compares the full search transcripts and submissions byte for byte. It executes every public predictor and independently verifies the regenerated results and adversarial controls. To collect a new volatile timing sample, append `--runtime /tmp/005a-runtime.json`.

The protocol was frozen at `b04dad5`, source and schedule at `4901de9`, salted allocation commitment at `6a9f36e`, and the joint proposal freeze at `681f118`. Reserved evaluation and unsealing followed that last checkpoint.
