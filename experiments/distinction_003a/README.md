# DISTINCTION-003A — rule-withheld deterministic pilot

Both query strategies synthesized the same four exact population predictors from observations. Neither strategy submitted a witness on any fresh instance. The primary outcome, an investigator-certified extension that predicts exactly, was **0/4 for guided selection and 0/4 for seeded random selection**. The correct predictors and the missing certificates are separate results.

## Design and chronology

The starting representation is the entire 002B tuple R2. Investigators know W, all cyclic mismatch counts D, the consecutive triple count T111 and the signed five-motif count f2. The published language admits one additional integer-weighted motif count g and an integer-linear predictor. Only an observed equal-R2 pair with different true targets and different g values earns certificate credit. The bounded discovery procedure fits nested designs by exact elimination. Its vocabulary of four- and five-cell products overlaps the local family chosen for this benchmark. This is a deliberate design advantage, and synthesis stays within the published feature language.

The protocol was committed at `8a8e6ef` before any pilot run. Four deterministic fresh draws used one-step four-input Boolean tables. Two fixed regression worlds tested whether R2 was already sufficient. Every instance ran once under each strategy. Each investigator queried 32 distinct twelve-cell rings and received one population per query. Both arms used the same first 16 states and the same length throughout. The guided arm then sought non-rotational partners with equal R2. Both arms used the same synthesis and stopping rules. No trial was replaced.

Each investigator ran as a child process with a minimal environment, its strategy name, the public measurement code and a socket client. The endpoint held the private world and query journal. The child received no rule identifier, truth table, trajectories or reserved labels. This staged pilot used reviewed deterministic code on a shared host. It provides a testable observation channel but does not establish adversarial filesystem isolation or model blinding.

All twelve terminal submissions, observation transcripts and SHA-256 commitments were committed and pushed at `8398b9b` before the first reserved evaluation. There were no retries. A separate cell-list checker recomputed the worlds, disclosures, query policy, integer-linear fits, work charges, witnesses, predictions and every per-length result digest. It uses string matching for motifs and integer row elimination to audit the solver's rational arithmetic. Shared code handles wire validation and serialization. [Protocol](PROTOCOL.md) · [Frozen records](evidence/frozen.jsonl) · [Freeze hashes](evidence/freeze.json)

## Unsealed results

Here M(s) is the overlapping cyclic count of s in the initial ring, and ? is a wildcard. Each row gives the common frozen submission from the two arms. The hexadecimal tables are evaluator-side unsealed data. Exactness refers to **8,190 development states and 122,880 reserved states per submission**, all binary states at lengths 1–16. The development census includes queried inputs. No general identity is claimed.

| Instance | Discovered g | Frozen prediction | Feature + predictor bytes | First obstruction found by evaluator |
| --- | --- | --- | ---: | --- |
| Draw 0, d486 | M(11?1) − M(1111) | 2W − 2C1 − C2 − C3 + 3T111 + g | 24 + 58 | length 13, targets 6 and 4 |
| Draw 1, 4281 | −2M(11?1) − 2M(1?11) | n − 4W + 3C1 + 2C2 + 2C3 + g | 25 + 53 | length 12, targets 5 and 3 |
| Draw 2, 3017 | M(11?1) + M(1?11) − 2M(1111) | n − W − C1 − C2 + 2T111 + g | 35 + 57 | length 12, targets 3 and 2 |
| Draw 3, f118 | 2M(1?11) − M(1111) | 2W − C1 − 2C2 − C3 + 2T111 + g | 24 + 58 | length 12, targets 7 and 6 |
| Identity control | empty | W | 2 + 9 | none through 16 |
| Two-step regression | empty | 2C1 + C2 − 3T111 + f2 | 2 + 40 | none through 16 |

All twelve predictors had zero errors in both splits. Both controls were correctly certified as old-only. All eight fresh runs reached the query cap without finding an observed witness. Each rejected its old-only linear fit as inconsistent and selected its span-four fit. An inconsistent linear fit alone does not rule out an arbitrary function of R2. No run exceeded its computation budget, requested a 33rd observation, submitted a malformed definition or stopped without a fit.

After freeze, the evaluator found actual R2 obstructions in all four fresh worlds. For draws 1–3, the twelve-cell pair was `101110111100` and `110101111100`, both with R2=(8,6,6,6,6,6,4,3,1). For draw 0 the first pair was `1110100110100` and `1011100101100`, both with R2=(7,8,8,6,8,8,4,1,0). Exhaustion of the smaller lengths establishes that the first draw had no possible witness under the twelve-cell query policy. Since each frozen predictor uses only R2 and g and gives different correct targets on its evaluator pair, its g must separate that pair. This retrospective evidence earns no investigator certificate credit. [Independent evaluation](evidence/evaluation.json)

## Cost and comparison

| All six matched worlds per arm | Guided | Random |
| --- | ---: | ---: |
| Successful population queries | 192 | 192 |
| Computed R2 signatures during discovery | 24,576 | 192 |
| Partner tests | 6,882 | 0 |
| Candidate motif literal visits, proxy | 15,360 | 15,360 |
| Exact matrix cell updates | 30,036 | 42,616 |
| Fresh witnessed repairs | 0 / 4 | 0 / 4 |
| Fresh exact predictors | 4 / 4 | 4 / 4 |

In each guided transcript, 16 non-rotational equal-R2 pairs were observed, all with equal targets. The random transcripts contained no such pair. Guidance found more states of the requested structural kind and used fewer elimination updates, but gave no observed improvement in either scientific endpoint. Signature computation was substantially more expensive. Four matched draws and one query permutation support a descriptive comparison only.

The 384 disclosures, 20 fitting attempts, eight rejected fits and twelve terminal decisions are all accounted for. One exhaustive certification pass checked 1,572,840 predictions and computed 786,420 world targets, sharing each world's targets across both arms. The independent pass repeated these checks. Counting observations, disclosure validation and both scientific passes gives **1,573,992 target values** and **3,145,680 exhaustive prediction checks**. The negative-control suite reports its additional full checker pass and fixture calls separately. The verification record itemizes discovery work, literal and term visits, interpreter source bytes, complete canonical definition sizes and per-world direct references. Counts with different units are reported separately. Timing measurements and peak RSS live outside deterministic evidence. On the first discovery run the twelve child lifecycles totalled about 3.24 seconds, with at most 20 MiB child peak RSS. Timing depends on the host, scheduling and process boundaries. No speed claim follows.

Each fresh direct simulator can store its complete local truth table in **16 bits** with shared indexing code, then do four cell reads and one lookup per position. The synthesized motif and predictor byte counts use the public JSON language and existing R2 measurements. They establish finite exactness using short explicit terms, without establishing description compression against that direct reference. The fixed implementation inventory charges entire files containing the new interpreters and audits; no submission added interpreter code. Historical novelty, grammar invention, cross-family transfer and a blinded model result remain untested. Experimental model calls and paid inference calls were zero. [Work receipt](evidence/verification.json) · [Claim ledger](claim_ledger.json)

## Controls, reproduction and the next investigator

Post-unsealing controls reject false observed or claimed targets, unequal R2, a T111 rename, altered submission bytes, an omitted reserved size, a fabricated success and forbidden feature/predictor operations. The single motif 0010 separates a control witness yet loses the target on an independently checked fourteen-cell pair. A deliberately witness-fitted predictor misses another input. The actual broker enforces the query, total request and submission limits across connections. The actual solver enforces the matrix budget before an overrun. [Control evidence](evidence/controls.json)

From the repository root, with Linux, Python 3.10+ and standard shell utilities, run

```bash
bash experiments/distinction_003a/reproduce.sh
```

The command checks all archive manifests, independently verifies committed evidence, regenerates the transcripts and freezes in a temporary directory, scores them, independently checks the new results, runs controls and compares deterministic records byte for byte. The earlier research archives retain their original bytes. No network, Docker, inference or third-party Python packages are needed for reproduction.

The operator runbook exports an allowlisted packet, freezes the model setup, allocates a fresh private instance and provides separate operator-only evaluation. The kernel resource probe blocked the current rootless Docker host. The first live model trial remains unrun. [Single-model setup and commands](RUN_MODEL.md) · [Copy-ready investigator prompt](packet/PROMPT.md) · [Public contract](packet/CONTRACT.md)
