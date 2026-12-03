# DISTINCTION-003D · identifying the complete population predictor

**Nine exact population observations at length 14 suffice to learn a predictor valid at every positive ring length for a fixed four-input Boolean table.** The first six observations use the published 003C pairs. They diagnose information loss under full R2 and determine three contrast coefficients. Three additional observations identify the remaining six coefficients because the first six labels also contain three independent equations in the old measurements.

| Outcome | Independently checked result |
| --- | --- |
| Diagnosis from six observations | 63,726 tables supplied an observed equal-R2 pair with unequal populations. The other 1,810 have θ=0 and factor through (n,R2) at all lengths. |
| Coefficient identification | The learner recovered the three contrast coefficients and all nine grouped coefficients for 65,536/65,536 tables. There are 20,080 distinct population predictors. |
| Prediction certification | 8,388,608 held-out predictions, zero errors. Equality to the independently derived nine coefficients supplies the all-length certificate. |
| Public planning | Six inherited states and four candidate states rank-tested, three candidates retained, zero population disclosures. The design is shared across worlds. |

[Full verification counts](evidence/verification.json) · [Observation contract](PROTOCOL.md) · [Claim ledger](claim_ledger.json)

## The queries and the bound

Write B=(n,W,C₁,C₂,C₃,T111), F=(M(11?1),M(1?11),M(1111)), and Z=(B,F). State strings display position zero at the left. All counts use overlapping cyclic offsets, including coincidences on small rings. In particular C_d=W−D_d/2 after reducing d modulo n and using symmetry. At fixed n, B is determined by full R2; the diagnosis compares n, W, every D through floor(n/2), T111 and f2. For one fixed table the one-step population has the form Y(x)=B(x)·a+F(x)·θ, with the same nine coefficients at every length. This stronger family assumption specifies the old part of the predictor and permits its recovery on previously unseen fibres. [003C cyclic expansion](../distinction_003c/THEOREM.md)

Query each state below once for its true population. Each consecutive pair in the first six rows shares the full R2 key. Both endpoints belong to the same world.

| Query | Initial state | Role |
| ---: | --- | --- |
| 1 | `00010001101001` | Pair 1, a |
| 2 | `00001001100101` | Pair 1, b |
| 3 | `00011010011101` | Pair 2, a |
| 4 | `00010111001011` | Pair 2, b |
| 5 | `00011010111111` | Pair 3, a |
| 6 | `00010111101111` | Pair 3, b |
| 7 | `00000000000000` | First accepted augmentation |
| 8 | `00000000000001` | Second accepted augmentation |
| 9 | `00000000000011` | Third accepted augmentation |

The planner takes the three publicly certified length-14 pairs in publication order, a then b, then scans other length-14 strings in lexicographic order. It retains a state exactly when its Z row increases rational rank. The candidate ending in `10` has the same row as the single one ending in `01` and consumes no observation. The actual public rows, rejected candidate and signed determinants are archived. [Design certificate](evidence/plan.json)

**Proof of identification.** Let d=(y₁−y₂,y₃−y₄,y₅−y₆). The old terms cancel within each pair. In the published feature order, d=(θ₁,2θ₁−2θ₂,θ₁+θ₃), with contrast determinant −2. Thus θ=(d₁,d₁−d₂/2,d₃−d₁). The first unequal pair is a direct witness. If d=0, θ=0 and the 003C identity gives a predictor using old measurements alone on every positive ring length.

For queries 2,4,6,7,8,9 subtract F·θ from each observed label. The resulting values solve a six-by-six system in a with public rows

```text
14  5  1  1  2  0
14  7  3  3  3  1
14  9  6  6  5  4
14  0  0  0  0  0
14  1  0  0  0  0
14  2  1  0  0  0
```

Its determinant is 70. These residuals determine a uniquely. Equivalently, the full nine-by-nine design in query order has determinant 140. The true coefficients satisfy the observed equations, so the unique solution equals the true coefficients. Substitution into the established identity proves correctness for all initial states at all positive lengths, including lengths different from the query length. The proof uses exact labels from one deterministic world and the known finite-dimensional old component. An arbitrary h(R) on unobserved fibres would remain undetermined.

More generally a public linear predictor with p columns can be identified with p observations if queryable rows span ℚᵖ. With previously labelled rows of rank s, at most p−s further independent rows suffice. For an unrestricted rational vector, a rank deficit leaves a nonzero null vector and therefore leaves coefficients ambiguous. For this design p=9 and s=6 after diagnosis. Tables 12 and 48 actually agree on the first **eight** populations (3,3,2,2,1,1,0,1), then return 1 and 0 on query nine. This demonstrates necessity of the last query for this prefix. The minimum over other designs in the restricted Boolean family is open. Distinct local tables can induce identical population functions; for example, projecting input cell zero or cell one gives W on every ring. No hidden-table identification is claimed.

## Observation-only learner and evaluator access

The public states, algorithm and interface were [committed before collection](https://github.com/Bropdrop/New-Language-/commit/7ac48aab717e49b0d7f539ee9cd841d1d2e80ff2). The operator staged only the standard-library learner in a separate process with a temporary working directory. The child announced one fixed query schedule, reused independently on each world. Each fitting call received just nine population integers. The parent kept the table identifier, truth bits, processing permutation and simulator. The child retained the public matrix factors between calls and used no cross-world labels or state in its fit. This trusted offline interface was exercised through pipes. Ordinary host filesystem permissions and an informed operator preclude a blinding claim. [Learner and executable predictor](learner.py) · [Operator collection](collect.py)

Every world produced a terminal witness index and nine signed weights. All 589,824 disclosures and 65,536 submissions were [frozen before certification](https://github.com/Bropdrop/New-Language-/commit/8498b0694114088606e0c8d7b69eab9490c2a9be). The 19-byte record at offset 19×table stores the nine populations, the first unequal pair (1–3, or 0), then the nine signed int8 coefficients. This ordering is evaluator-side only. [Binary submissions](evidence/submissions.bin) · [Commitment and format](evidence/freeze.json)

The independent verifier reconstructs the public design and its ranks with different numerical code, recomputes every disclosed population, and derives the nine canonical coefficients from each table by subset interpolation and grouping translated supports. It checks the three θ components and the six old components separately. Another pass applies the actual public predictor to withheld raw states using frozen weights only. The verifier compares every returned population with direct cyclic truth-table lookup. The 128 held-out states per table are all strings at lengths 1–6 plus the predeclared strings at lengths 15 and 16. None was queried. The finite checks and written all-length implication have distinct scopes. [Independent verifier](verify.py) · [Prediction pass](forecast.py)

## Costs and controls

- **Planning.** Reusing the published six endpoints required ten rank tests on public candidate states, with resulting ranks 6, 7, 8 and 9 as the design grew. The six original ranks increased one per state. Construction factors matrices of orders 3 and 6 and also factors the order-9 design to record its determinant. Recomputing the inherited length-14 basis from scratch costs an additional census of 16,384 states, 972 R2 fibres and 15,412 reference differences. Planning discloses zero targets. One separate Linux reproduction of the public plan took 0.047 seconds including interpreter startup, with peak child RSS of 9,856 KiB. [Work counts](evidence/plan.json) · [Timing measurement](runtime/planning.json)
- **Learning.** The child recomputed the two public factors once. Each world used nine observations, three pair differences, 18 scalar multiplications to remove the new terms on six rows, and 45 scalar multiplications for the two scaled inverse applications. These counts include zero coefficients and exclude Python overhead. The 589,824 disclosures represent 8,257,536 direct cell updates across the full table family. No world was skipped, replaced or retried.
- **Certification.** The evaluator independently replayed 589,824 disclosures, derived 65,536 grouped truth-table expansions, and checked 8,388,608 held-out forecasts, equivalent to 44,105,728 held-out cell updates. Those accesses were excluded from the investigator budget. The first observed failing pair was pair 1 on 47,616 tables, pair 2 on 12,384 and pair 3 on 3,726.
- **Controls.** Checks reject a distinct state that duplicates a design row, an unequal-R2 diagnostic pair, incomplete disclosures, a fabricated diagnosis, a false label, and a predictor that retains a correct separating feature but learns the wrong old term. Two different tables with identical W predictions exercise the boundary between identifying coefficients and identifying local dynamics. [Control outcomes](evidence/controls.json)

## Reproduce and use

From the repository root on Linux with Python 3.10+ and GNU sha256sum:

```bash
python -m experiments.distinction_003d.reproduce
```

The command verifies archived bytes, regenerates the public plan and all observation-only submissions in a temporary directory, independently certifies the predictors, runs the controls and compares deterministic outputs byte for byte.

For one world, pass its nine observed populations in the listed order. For example, this is a runnable identity-world fixture.

```python
import json
from pathlib import Path
from experiments.distinction_003d.learner import Learner, predict

plan = json.loads(Path("experiments/distinction_003d/evidence/plan.json").read_text())
states = plan["states"]
populations = [s.count("1") for s in states]
first_witness, coefficients = Learner(states).learn(populations)
assert first_witness == 0 and predict(coefficients, "10101") == 3
```

This milestone covers one-step populations in the established four-input family. The prior archives retain their original scores. Experimental model calls and paid inference calls were zero.
