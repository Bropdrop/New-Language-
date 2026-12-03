# DISTINCTION-004C · complete diagnosis to repair

**Seventeen exact population observations suffice for any fixed five-input Boolean table.** Twelve observations diagnose whether the inherited measurements lose information at any positive ring length. Five more identify the complete one-step population predictor. On an observed obstruction the investigator constructs a separating initial-state measurement. On a null diagnosis it emits a predictor using K alone. [Proof, grammar bounds and query lower bounds](THEOREM.md) · [Claim ledger](claim_ledger.json)

## Public design

Use the twelve mixed 004B endpoints first, in the following order (left then right in each row). The target is population after one synchronous update of the same rule at all sizes. Position zero is the leftmost cell. All observations are exact integers.

| Pair | First state | Second state |
|---:|---|---|
| 1 | `00000000011001` | `00000000010011` |
| 2 | `00001100101111` | `00001011001111` |
| 3 | `00010100110111` | `00010011010111` |
| 4 | `000001011001101` | `000001010011011` |
| 5 | `000011000011101` | `000001110001101` |
| 6 | `000111001011111` | `000101111001111` |

The investigator compares the **full** length-tagged K keys, including every pair mismatch count and f2. The first differing pair, its labels and its seven-component contrast, or a null decision after all six pairs, is recorded before any further label is disclosed.

Next query `00000000000000`, `00000000000001`, `00000000000011`, `00000000000101`, `00000000000111`. The mandatory twelve rows have rank 12. These are the first five rank-increasing rows of the specified public scan. Together the rows have determinant 14. The learned 17-vector represents ten inherited grouped terms and seven cyclic motifs. The linearly dependent f2 re-enters only when emitting a K-only expression. Exact division by two, when required, is part of the versioned predictor contract. [Public matrix and scaled inverse](evidence/plan.json) · [Observation contract](PROTOCOL.md)

## Fresh-world experiment

The investigator ran once per table in a newly staged process. It received the public states and its own population responses. A separate operator retained the tables and independently opened the allocation after all thirteen submissions were frozen. These were trusted local programs using ordinary host permissions. There was no live investigator model or inference spending.

| Outcome | Eight fresh unscreened worlds | Five fixed controls |
|---|---:|---:|
| Directly observed full-K obstruction | 8 | 1 |
| Separating feature and verified repair | 8 | 1 |
| K-only sufficiency and verified K-only predictor | 0 | 4 |
| Unique 17-vector matched independent table interpolation | 8 | 5 |
| All-length certificate for the emitted expression | 8 | 5 |
| Failed terminal submissions, retries or resource exhaustions | 0 | 0 |

On fresh draw 1 (table 674154405), the first two states in the schedule share K=(14,3,4,6,4,4,6,6,6,0,2,0,0,0). The investigator observed populations **8 and 7**. Its constructed measurement was

    g = −M(11??1) − 2M(1?1?1) − 2M(1??11) + 3M(11?11) + 3M(1?111) − 3M(11111).

It takes values −1 and −2. The inherited part contributes 9 at both endpoints. The certified predictor is n−3W+3C2+2C3+T111−2M(11?1)−3M(1?11)+M(1111)+2C4+g. Each M counts all cyclic forward matches, including overlaps. [All disclosed populations, diagnoses and submitted formulas](evidence/transcripts.jsonl)

The controls exercise four-cell parity, distance-four XOR, the inherited nonlinear f2 fixture, an odd multiple of the f2 contrast direction, and five-input AND. The fourth emitted an exact common denominator of two and used no new feature. AND supplied its first unequal pair at length 15. The negative controls reject a false label, missing query, false rank, dependent columns, truncated key, wrong sign, forbidden operation, inexact fit, missing evaluation size and altered submission hash. A deliberately wrong predictor preserves the AND witness difference and fits both labels but predicts −3 on the empty one-cell ring. [Control outcomes](evidence/controls.json)

## What was certified

The universal result follows from the rank certificate, the fixed-table expansion, the complete diagnostic and the grammar bounds. For each allocated table the independent checker also reconstructed its grouped polynomial, expanded the actual frozen predictor and compared coefficients. This proves prediction for every positive **initial ring size** after one synchronous update. In a separate executable check, all thirteen predictors passed every state of lengths 1–16.

| Finite domain | Cases per world | Predictions | Errors |
|---|---:|---:|---:|
| Query lengths 14–15 (includes 17 disclosed states per world) | 49,152 | 638,976 | 0 |
| Reserved lengths 1–13 and 16 | 81,918 | 1,064,934 | 0 |
| Total | 131,070 | 1,703,910 | 0 |

Eight fresh tables are the experimental denominator. The other five tables are controls. The 32 indicator tables checked in the universal proof are algebraic basis cases. No exhaustive observation-only experiment over 2³² tables was run. [Independent numerical and algebraic results](evidence/verification.json)

## Costs and alternative query models

- **Public planning.** Twenty states examined and rank-tested, including the twelve mandatory endpoints. Three dependent augmentation candidates were rejected. The planner used zero population observations and 2,873 elimination-cell updates, plus one factorization. The earlier 004B diagnostic design cost is archived separately.
- **Observation and fitting.** Seventeen exact populations per world, 221 total, equivalent to 3,172 single-cell updates. Thirteen systems fitted, no pilot rejection. Per world the row selection used 2,159 elimination-cell updates. Factoring the public square matrix used 578 row-normalization divisions and 5,678 elimination products and subtractions each. Applying its scaled inverse used 289 products and 17 exact quotient checks. The consistency pass used another 289 products. These are operation counts for named stages, excluding Python overhead and integer bit complexity.
- **Description and execution.** Fresh features used 4–7 nonzero signed motifs (51–89 compact JSON bytes). Full fresh feature/predictor/divisor records occupied 164–236 bytes under the published vocabulary and interpreter. Across all thirteen submissions there are 142 feature and predictor terms, giving 18,611,940 term evaluations in the forecast run. Exhaustive scoring used 25,559,066 evaluator table-bit reads. Independent reporting includes separate checks of every population disclosure and every normalized polynomial.
- **Time and memory.** On one Linux replay, collecting all thirteen submissions took 0.86 seconds (11,008 KiB peak RSS), executing the forecasts took 6.83 seconds (10,368 KiB), and independent verification took 9.59 seconds (21,400 KiB). The sample also records user and system CPU by phase. Collection includes the staged children. High-water RSS is a process-family measurement as reported by wait4, and summing peaks across stages would not describe peak concurrent memory. [Volatile runtime sample](runtime/local.json)
- **Fewer observations.** Seventeen is necessary for this particular prefix. Tables 2284324994 and 75637260 give identical first sixteen labels and distinct last labels. If long rings are allowed, a single 759,374-cell observation can encode all five completion labels after the original twelve direct queries. For function identification alone an enormous symbolic ring can encode all seventeen labels in one exact population. Neither alternative was used for fresh observations. Optimality for arbitrary schedules restricted to the short lengths remains open. [Certificates and input sizes](evidence/alternatives.json)

## Reproduce

Run from repository root with Python 3.12 and GNU sha256sum:

```sh
python -m experiments.distinction_004c.reproduce
```

For a separate timing and memory sample on Linux:

```sh
python -m experiments.distinction_004c.reproduce --runtime /tmp/004c-runtime.json
```

The replay verifies the preservation, source and evidence manifests, rebuilds the matrix and alternative-query certificates, reopens the committed allocation, replays all staged submissions, executes the predictors and independently certifies the results. It compares deterministic records byte for byte. The protocol was committed at `d4462f2`, scientific sources and schedule at `ca3e67f`, salted allocation commitment at `d6c2adc`, and submissions at `a351369` before unsealing and reserved scoring. All 215 files from starting main are in the preservation inventory. The Docker model-preflight limitation belongs to the separate model-study work. This milestone makes no claim of autonomous grammar invention, cross-family transfer, a speed advantage or blinded model discovery.
