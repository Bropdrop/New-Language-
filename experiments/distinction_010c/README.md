# DISTINCTION-010C · Which resource does a task need?

The investigator had to explain three different difficulties: too few observations to identify a prediction, missing information in its inputs, and too little computational expressiveness even when the inputs contain enough information. It started with affine prediction on two visible bits of a four-bit object. It could construct a new parity measurement of hidden inputs, implement a binary operation by defining its four truth bits, or do both. No task identifier or assignment catalogue entered its process. [Protocol](PROTOCOL.md) · [Observation-only learner](learner.py)

| Fresh assignments | Observed equal-input contradiction | Observed exclusion of all raw affine predictors | Resources in released program |
|---|---:|---:|---|
| Base, 4 | 0 | 0 | Neither |
| Measurement, 4 | 4 | 0 | One additional measurement |
| Operation, 4 | 0 | 4 | One synthesized binary operation |
| Both, 4 | 4 | 4 | Measurement and operation |

At a budget of four answers, **all 16 fresh tasks still admitted 22 functions each**. The learner supplied two executable alternatives and a row separating them. After eight or nine observations per task, it had a unique conditional predictor plus the required exclusion certificates. All 16 passed the independent sixteen-row release gate. The assignments were stratified, unscreened draws with replacement and contained 15 distinct tables. Constant and projection controls kept the starting language. [Observation histories and frozen definitions](evidence/submissions.json) · [Per-task gate outcomes](evidence/report.json)

## How a resource diagnosis develops

On fresh task 6 the first four answers allowed an inherited linear rule. The fifth answer, at row 4, differed from row 0 despite the same visible bits. The sixth answer completed the set of rows 0,1,4,5, whose augmented input vectors XOR to zero and whose labels XOR to one. That excluded every affine formula even over all four raw inputs. At this point the learner already knew it needed both kinds of resource, while **four distinct predictions** still fit. Two further observations identified the function.

It constructed m = c XOR d and the predictor b XOR H(a,1 XOR m), where its submitted four-bit definition of H returns one only when both arguments are zero. The complete census excluded all 8 base descriptions, all 48 measurement-only descriptions and all 8,192 operation-only descriptions. There were 192 equivalent combined descriptions on the final transcript. The checker separately evaluated the learner's selected expression. [Certificate derivations](THEOREM.md) · [Independent verifier](verify.py)

## Where the investigator was wrong

Both out-of-class controls produced plausible conditional proposals after nine observations. The release gate refuted c AND d at row 10 and the cubic a*b*c at row 6. It activated neither. For the first target every allowed extra measurement still loses information. For the second, measuring c suffices to preserve the target information, but one operation on affine arguments cannot express a cubic. The auditor established those full-domain exclusions after opening. The investigator earned no early whole-grammar exclusion on either control.

A supplementary exact decision-tree census found a broader limitation. **Every one of the 65,536 possible tables reaches a conditional proposal after eight or nine observations.** Only the 352 representable functions pass the complete gate. The acquisition policy distinguishes candidates inside its assumed class and has no path that diagnoses nonmembership before the gate. Keep its 140 fresh investigator observations separate from the 256 independent source checks used to certify those 16 releases. [Scope and proof](THEOREM.md#supplementary-decision-tree-audit) · [Refutation records](evidence/controls.json)

## Reuse across different decision problems

The same frozen predicate was used in constraint satisfaction and synchronous network dynamics. Each panel required six exact integer counts. No target answers were given. The same forecast was scored under a preserved predicate and under an independent redraw. Counts below are exact whole panels out of 16 per column.

| Arm | Constraint shared | Dynamics shared | Constraint redrawn | Dynamics redrawn | Source queries | Total ticks |
|---|---:|---:|---:|---:|---:|---:|
| Resource learner | 16 | 16 | 1 | 0 | 140 | 4,810,085 |
| Same code, permuted inputs | 0 | 0 | 0 | 0 | 140 | 4,819,685 |
| Synthesis given the generation catalogue | 16 | 16 | 1 | 0 | 120 | 1,140,085 |
| Complete raw cache | 16 | 16 | 1 | 0 | 256 | 1,081,645 |
| Raw cache on learner's observations | 1 | 1 | 0 | 0 | 140 | 4,816,001 |
| Optimal source-free whole-panel mode | 3 | 1 | 2 | 1 | 0 | 2,484,131 |

The learned descriptions supported reuse when the local semantics carried over. They had no demonstrated advantage on independent redraws. The complete raw cache achieved identical scores at lower total cost, despite purchasing 116 more investigator observations. The largest learner charge was 3,277,696 ticks for independently checking the bounded grammar census, amortized across the fleet. A supplementary cheap source-free control that always returned six zeros cost 938,222 ticks including all corrections, with 0/64 provisional successes. The source-free prior mode is optimal for expected accuracy under the published distribution. The tariff does not establish economically optimal implementations. [Cost contract](TARIFF.md) · [Itemized invoices](evidence/report.json)

## Reproduction and scope

From the repository root on Linux with Python 3.12, run

```sh
python -m experiments.distinction_010c.replay
```

The replay checks manifests, regenerates all staged observations and submissions in a temporary directory, and recomputes the complete census, resource proofs, adaptive decisions, withheld targets, charges and negative controls before comparing deterministic records byte for byte. Use `--runtime /tmp/010c-runtime.json` for phase wall time and peak process RSS. [Measured replay](runtime.json) · [Claim ledger](claim_ledger.json)

The researchers supplied the finite resource interface, the probe policy, permitted operation implementations and both structural bridges. The learner chose when to install and synthesized the actual definitions. Both reuse tasks have development provenance. Invention of a computational substrate, general economic advantage and transfer to independently withheld families remain open. No experimental model or paid inference calls were made. The source workers had separate staging directories and received only the appropriate public library and their own answers. The shared trusted host is outside the isolation claim. [Independent custody requirements](../distinction_006c/FUTURE_EVALUATION.md)

Starting main was `a73244c05a05cde780098e04077905dc52b6d1e5`. The inventory preserves 929 of 931 pre-existing files, including all prior scientific archives. Only the two entry guides changed. The protocol, design, allocation commitment and submissions froze at `28094fd`, `84e103a`, `8419f62` and `f2e1168`. [Preservation inventory](BASELINE.sha256)
