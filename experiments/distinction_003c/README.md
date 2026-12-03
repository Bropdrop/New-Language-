# DISTINCTION-003C · contrast-basis completeness

**Six specific length-14 observations suffice to decide whether a fixed four-input Boolean table ever has a one-step population failure under full R2 and known ring length.** Compare the two true populations in each of three certified pairs. An unequal pair is an observed obstruction. If all three pairs agree, the shared three-component coefficient θ is zero, and an explicit old-measurement expression applies at every positive ring length.

The general result assumes Y(x)=h(R(x))+θ·F(x) with one shared θ. A spanning set of actual within-fibre contrasts tests every possible target difference. With contrast rank r this costs at most 2r observations, or at most 2(r−r₀) additional observations when all already observed contrasts have rank r₀. The family assumption follows from a four-input multilinear expansion, independently of any fitted predictor. [Theorem, converse, derivation and all-length proof](THEOREM.md)

| Query length | Public states | Full R2 fibres | Contrast rank | Distinct basis endpoints | Tables with a witness here, out of 65,536 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 4,096 | 299 | 1 | 2 | 47,616 |
| 13 | 8,192 | 533 | 2 | 4 | 60,000 |
| 14 | 16,384 | 972 | 3 | 6 | 63,726 |

The length-14 pairs below use position zero at the left. Each row has two states with identical W, all seven cyclic mismatch counts, T111 and f2. The feature vector order is M(11?1), M(1?11), M(1111).

| State a | State b | F(a)−F(b) |
| --- | --- | --- |
| `00010001101001` | `00001001100101` | (1, 0, 0) |
| `00011010011101` | `00010111001011` | (2, −2, 0) |
| `00011010111111` | `00010111101111` | (1, 0, 1) |

Their signed determinant is −2. Of all tables, 1,810 have θ=0 and therefore factor through (n,R2) at every length. The other 63,726 each give unequal populations on at least one row here. The smaller domains have strictly weaker diagnostic power. For example, table 40960 has no length-12 obstruction and gives a difference of −2 on the first length-13 basis pair. These are exhaustive table classifications by an informed evaluator. [All endpoints, measurements, reference differences and minors](evidence/bases.json) · [Family counts and direct populations](evidence/family.json)

## Verification and costs

The generator scanned 28,672 raw strings in lexicographic order using bit rotations and population counts. It computed 26,868 within-fibre reference differences and tested each distinct nonzero difference for independence using exact rational elimination. Each certificate records the operation counts. No target value entered basis selection. Planning elapsed times for the three domains were approximately 0.035, 0.065 and 0.131 seconds on the recorded Linux host. The process peak RSS through the last domain was 10,368 KiB. RSS is cumulative over the three plans in one process. Machine timings are separate from deterministic records. [Planning work](evidence/bases.json) · [Measured resources](runtime/planning.json)

The independent checker imports only the standard library. It recomputes cyclic string measurements, reconstructs the first independent pairs, and tests both independence and coverage using integer minors. It also enumerates all pairs of distinct four-cell histograms inside each fibre. For a specific table, summing its bits against a histogram difference directly tests whether those two profiles have different populations. This verifies domain reachability independently of the feature expansion.

The two implementations checked all **1,048,576 local table/input cases**. Each also checked 1,703,936 direct populations across the twelve basis endpoints and every state of lengths 1–3. They agree on the grouped coefficients, every checked endpoint population, and the detection counts at each length. The proof supplies the extension to all lengths. This is a written proof and finite executable certification. No proof assistant was used. [Independent verification](verify.py) · [Verification receipt](evidence/verification.json)

Controls reject incomplete or dependent bases, altered features, target labels and minors, and a collision that omits f2. Counterexamples cover a missing feature direction, nonlinear dependence, fibre-specific coefficients, incidental contrasts, a missing length key, an unreachable witness, a pre-coverage resource stop, and a witness-separating feature with a predictor that fails outside the witness length. [Controls and counterexamples](evidence/controls.json)

## Verdict on the implemented policy

The frozen 003B contrast arm prefers a genuinely rank-increasing width-four edge whenever rank is missing and its endpoints fit. Its common prefix leaves enough room for the theorem on the declared domains, conditional on successful execution. The archived no-witness paths covered the full span by query 18 or 17 at length 12, and query 20 for both seeds at length 13. The implementation continues to 32 observations. Its original schedule excludes length 14, and an unchanged constructor probe there stopped after 8,192 hashes with zero disclosures. Initialization would also require 229,376 rotation candidates against a cap of 110,000. The audit examines every other meter and process limit. [Source-level audit and bounds](POLICY_AUDIT.md)

003A retains **4/4 exact fresh predictors and 0/4 investigator-certified extensions per arm**. For 003B, public contrasts retain **5/8 at length 12 and 7/8 at length 13 per seed**, with exact prediction on all 160 submissions. The 003C classifications confer no new investigator credit. This work used one assistant, deterministic programs, zero experimental model calls and zero paid inference calls. The theorem gives no overall speed advantage, optimal query count for Boolean tables, discovery outside the supplied language, cross-family transfer or blinded model result. [Claim ledger](claim_ledger.json)

## Reproduce

From the repository root on Linux with Python 3.10+ and GNU sha256sum, run

```bash
bash experiments/distinction_003c/reproduce.sh
```

The command verifies all 137 files tracked at starting main c0374da and the 003C manifest, independently checks committed records, regenerates the certificates, expansion checks and frozen-policy audit in a temporary directory, then rechecks and byte-compares the deterministic evidence. It preserves the archived experiments. [Starting inventory](baseline.sha256)
