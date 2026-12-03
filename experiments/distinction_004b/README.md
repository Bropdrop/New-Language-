# DISTINCTION-004B · When a null diagnostic is conclusive

**Yes, a five-input table can pass every length-14 comparison and fail at length 15. Twelve public population queries suffice to decide whether the full inherited representation ever fails for that table, at any positive initial ring length.** The target throughout is population after one synchronous update of one fixed deterministic translation-invariant five-input Boolean table. [Theorem, proof and explicit counterexample](THEOREM.md)

The simplest counterexample is five-input AND. Its one-step population counts cyclic occurrences of `11111`. All six 004A diagnostic labels are zero. Every equal-key pair at length 14 agrees on that count. At length 15, `000111001011111` and `000101111001111` have identical full inherited measurements and produce **1 and 0**. The everywhere-zero rule gives the same six original labels and has no failure at any length.

## Public queries

Query the two states in each row from the **same world**. A difference is a directly observed witness. After three equal pairs the representation suffices at length 14. After all six equal pairs it suffices at every positive ring length. Previously recorded labels can be reused for that same table. No observations from a new larger-world pilot are needed to establish this theorem.

| Pair | Length | First initial state | Second initial state |
|---:|---:|---|---|
| 1 | 14 | `00000000011001` | `00000000010011` |
| 2 | 14 | `00001100101111` | `00001011001111` |
| 3 | 14 | `00010100110111` | `00010011010111` |
| 4 | 15 | `000001011001101` | `000001010011011` |
| 5 | 15 | `000011000011101` | `000001110001101` |
| 6 | 15 | `000111001011111` | `000101111001111` |

Lengths 14 and 15 have contrast ranks three and six respectively. The expanded inherited f2 imposes one nonzero linear constraint on the seven motif contrasts at **every** length. Six independent actual contrasts attain the resulting upper bound. The certificate contains a second complete twelve-query schedule using length 15 alone. Neither schedule claims optimality. [Rank certificates and both schedules](evidence/basis.json)

## Family-wide result

| Class of local Boolean tables | Exact count |
|---|---:|
| A failure already exists at length 14 | 4,195,762,176 |
| Sufficient at 14, with a failure at 15 | 95,365,620 |
| Sufficient at every positive initial length | 3,839,500 |
| Total | 4,294,967,296 |

These counts follow from the theorem and two independent counts of truth-table assignments. A completed null diagnostic establishes existence of a predictor using K alone. Identifying its coefficients or constructing a repair after a positive diagnostic requires additional information. The conclusions depend on exact population observations, a single table across lengths and a single update. [Family counts](evidence/family.json) · [Claim ledger](claim_ledger.json)

## Planning, certification and reproduction

The public planner examined 1,182 rotation classes at length 14 and 2,192 at length 15, representing 49,152 strings in total. It used 604 within-fibre reference differences and zero target queries. Its local and cumulative rank reductions used 364 scalar elimination-cell updates in total, a partial work proxy. The independent verifier recomputed measurements on all 49,152 strings and the exact nonzero minors. The evaluator counted the table family from two sets of 65,536 half assignments. A separate checker recovered the counts through local polynomial coefficients and integer dynamic programming. It checked all 32 inputs for each of the 32 single-bit tables and directly recomputed their 384 endpoint populations. These are certification costs separate from the at-most-twelve investigator observations. Experimental model calls and paid inference calls were zero.

From the repository root with Python 3.12 and GNU sha256sum, run

```sh
python -m experiments.distinction_004b.reproduce
```

The replay checks all 198 starting files and the new manifest, regenerates the geometry and table classification, independently verifies their claims, runs the controls and compares all four JSON records byte for byte. To use the diagnostic with real exact observations, run the command below with the population integers collected so far in the published order. With no arguments it returns the first state to query.

```sh
python -m experiments.distinction_004b.diagnose
```

The protocol and original experiments remain archived. 004A retains its eight fresh-world repairs and three inherited-only controls. 004B is a written theorem with machine-checked finite certificates. There was no proof-assistant compilation, new investigator trial, learned grammar, or speed comparison. [Protocol](PROTOCOL.md) · [Independent verification](evidence/verification.json) · [Negative controls](evidence/controls.json) · [004A pilot](../distinction_004a/README.md)
