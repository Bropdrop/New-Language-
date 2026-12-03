# Independent operator review of DISTINCTION-003A

Reviewed 2 December 2026 (America/Halifax), against main commit
[`44a603c4ca10214038271704a8141d354377e686`](https://github.com/Bropdrop/New-Language-/commit/44a603c4ca10214038271704a8141d354377e686).
One assistant, deterministic checkers, no other agents and no experimental API
calls. This is an exposed operator/reviewer context, not a blinded investigator.

## Verdict and preserved outcomes

The published numerical results and the zero primary scores survive review.
The archived independent verifier matched its original output. A reviewer-only
in-process adapter regenerated all twelve deterministic transcripts and their
freeze hashes, after which the evaluator, independent verifier and negative
controls reproduced all six deterministic evidence files byte for byte.

| Endpoint on the four fresh draws | Guided | Seeded random |
| --- | ---: | ---: |
| Exact frozen predictors, lengths 1-16 | 4/4 | 4/4 |
| Observed valid R2 obstruction witnesses | 0/4 | 0/4 |
| Certified extensions, the original primary outcome | 0/4 | 0/4 |
| Exact old-only controls | 2/2 | 2/2 |

Each submitted predictor still passes 8,190 development and 122,880 reserved
states. Neither an inconsistent old-only **linear** fit nor a post-freeze
evaluator witness is an investigator proof that no function of R2 suffices.
All earlier claims, negative results and scientific files remain unchanged.

Sources: [original protocol](../../experiments/distinction_003a/PROTOCOL.md),
[frozen records](../../experiments/distinction_003a/evidence/frozen.jsonl),
[evaluation](../../experiments/distinction_003a/evidence/evaluation.json),
[claim ledger](../../experiments/distinction_003a/claim_ledger.json),
[review receipt](evidence/review_receipt.json).

## New diagnosis: the selected pairs could not distinguish this family

Let H4(x)[w] count cyclic occurrences of the four-bit word w in the initial
state, with the leftmost bit at offset zero. For any one-step four-input Boolean
truth table T, its next population satisfies the elementary counting identity

    Y_T(x) = sum over all 16 words w of H4(x)[w] * T[w].

Every position contributes exactly the truth-table entry indexed by its local
word. Therefore equal H4 forces equal target population for **every** member of
this family. This is an obstruction to the usefulness of a query pair; it is not
a newly proved universal identity for the submitted prediction formulas.

The independent review found that **all 16 non-rotational equal-R2 pairs in each
guided transcript also have identical H4**. All four submitted fresh features
are combinations of four-cell motifs, so they too are equal on these pairs.
For example, `111001010000` and `000101001110` have equal R2 and equal H4. Their
targets in draws 0-3 are respectively `(6,6)`, `(4,4)`, `(5,5)` and `(5,5)`.

These are the same sixteen state pairs reused across all six worlds, rather than
six independent collections. Twelve of the sixteen pairs have different
five-cell histograms. Consequently an unrestricted preference for any differing
width-five motif would not itself solve the width-four family's diagnostic
problem. The staged feature vocabulary or actual fitted predictor should guide
the choice, with observed target disagreement still required for credit.

This conclusion is stronger than saying that the guided policy happened to miss
the four chosen tables. Its actual pairs were incapable of witnessing a
population difference for any one-step four-input table. It says nothing about
every possible query pair or about other world families.

## New diagnosis: rotation redundancy used most of the adaptive budget

The published policy requires a partner to lie outside the **anchor's** rotation
orbit. It does not exclude every orbit that has already been observed. The
implementation faithfully follows that policy; this review does not describe a
deviation from its frozen protocol.

| Observed query coverage, per transcript | Guided | Random |
| --- | ---: | ---: |
| Distinct queried strings | 32 | 32 |
| Distinct rotation orbits in the shared first 16 | 15 | 15 |
| Distinct rotation orbits after all 32 | 17 | 30 |
| New rotation orbits added after query 16 | 2 | 15 |
| Non-rotational equal-R2 pairs observed | 16 | 0 |
| Distinct rotation-orbit pairs represented by those pairs | 2 | 0 |

Guided queries 17-28 are all twelve rotations of `000010100111`. Queries 29-32
are four rotations of `001111011111`. Fourteen of the sixteen adaptive queries
therefore repeat an orbit already queried during that phase. The sixteen reported
non-rotational pairs occupy only two R2 classes and two orbit-pair types.

Translation-invariant motif measurements and population targets are unchanged by
rotation. Such repetitions supply identical fitting rows. The lower archived
matrix-update count must not be read as a general discovery speed advantage;
guided selection also spent 128 times as many signature computations. This
review does not convert unlike cost units or infer a wall-time improvement.

## Reachability and concentration of the witnesses

The separate checker [audit_pairs.py](audit_pairs.py) imports no repository
modules. It recomputes R2 by direct cyclic matching, cross-checks motif counts
against a five-cell census, and exhausts lengths 1-13. It agrees exactly with
the original first evaluator witnesses and yields the following new census.
Pair counts below are unordered pairs of distinct displayed states.

| Finite domain | Length 12 | Length 13 |
| --- | ---: | ---: |
| States | 4,096 | 8,192 |
| R2 classes | 299 | 533 |
| R2 classes containing different H4 profiles | 1 | 2 |
| Non-rotational equal-R2 pairs | 7,632 | 16,731 |
| Equal-R2 pairs with different H4 | 144 | 338 |
| Target-disagreeing pairs: draw 0 | 0 | 169 |
| Target-disagreeing pairs: draw 1 | 144 | 169 |
| Target-disagreeing pairs: draw 2 | 144 | 169 |
| Target-disagreeing pairs: draw 3 | 144 | 338 |

Draw 0's first obstruction is at length 13, so its primary certificate was
impossible under the length-12-only contract. Draws 1-3 had reachable length-12
witnesses, concentrated in one R2 class. Both policies missed that class's
target-disagreeing pairs. The fraction 144/7,632 describes a finite pair census;
it is not the success probability of the actual nonuniform query policy.

Length 13 makes witnesses available for these four exposed development cases.
That fact does not guarantee witness availability for every future table, nor
does it establish the best length or prove that 32 observations are sufficient
for a future strategy. New instances must remain unscreened and their
availability categories must be reported after freeze.

Complete evidence, including the actual pairs and query-orbit memberships:
[pair_audit.json](evidence/pair_audit.json). The four exposed draws are now
development cases for any changed strategy; they cannot become fresh evaluation
instances again.

## Local replay boundary

The unmodified command `bash experiments/distinction_003a/reproduce.sh` checked
the archive manifests and independently replayed the committed evidence. It
then failed while creating the Unix socket for deterministic discovery:
`PermissionError: [Errno 1] Operation not permitted`. No scientific file changed.
The [original failed-command log](evidence/original_reproduction.log) and
[review receipt](evidence/review_receipt.json) preserve this limitation.

The explicit [in-process adapter](replay_inprocess.py) calls the unchanged
discovery function through an ordinary population callback into the unchanged
persistent broker. It regenerates original exposed worlds only. It does not
replace a socket implementation, start a private trial, or claim process
isolation. Its output, and the numerical evaluator/verifier/control outputs,
match the archived files byte for byte.

To reproduce the review without sockets, from the repository root:

```bash
bash reviews/distinction_003a_2026-12-02/reproduce_review.sh
```

This verifies mathematical results, query selection, broker decisions, frozen
bytes and the new pair census. It does **not** test Unix-socket transport, the
investigator subprocess's CPU/address-space caps, Docker isolation or a blinded
model. The previously observed
[main CI run](https://github.com/Bropdrop/New-Language-/actions/runs/47015912923)
passed the unmodified reproduction on its compatible host; that is a separate
source of evidence.

## The live model trial remains unrun

The original [guest probe](../../experiments/distinction_003a/runtime/guest_probe.json)
records a Docker cgroup driver of `none`, an actual four-CPU quota, 16 GiB memory
and no PID ceiling. The requested ceilings were one CPU, 256 MiB and 64 PIDs.
Packet, socket, user and network-visibility checks passed, but the resource
preflight correctly blocked investigator connection. This is distinct from the
Unix-socket restriction in the present review workspace.

The [operator runbook](../../experiments/distinction_003a/RUN_MODEL.md) requires a
compatible operator-controlled host with delegated cgroup v2 controllers and a
fresh guest-only model context. The current review session is exposed to the
repository, rules, evidence and this analysis. It cannot be that investigator.
No host changes, preflight bypass, fresh allocation or model execution were
attempted. No experimental API spending is authorized.

## Next concrete milestone

Prepare **DISTINCTION-003B: witness reachability and informative query selection**
as a separate offline experiment. Factor query length (12 versus 13) and compare
random selection, the legacy R2-pair policy, globally rotation-deduplicated R2
pairing, and rotation-deduplicated public-feature contrast selection. Keep the
synthesis language fixed. Freeze exact policies and limits before fresh draws,
retain every draw, freeze all submissions before reserved evaluation, and use
an independent verifier.

The prompt includes a small matched design, attribution limits, workload
accounting, preservation gates and explicit prohibitions on running a live model
or spending API credits. See [NEXT_CODEX_PROMPT.txt](NEXT_CODEX_PROMPT.txt).
This review prepares that work; 003B has not been run.
