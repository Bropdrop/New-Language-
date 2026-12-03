# DISTINCTION-002A — offline representation extension

The author supplied the world, the eight-cell development witness and the triple-count repair. Two deterministic implementations verified that the feature separates the witness and that the prediction is exact on all 131,070 states of lengths 1 through 16. The experiment made zero model calls and zero paid inference calls. The blinded, family-held-out model study remains proposed.

## What a certificate proves

Fix a length `n` and a ring `x` of bits. Position zero is the leftmost character of the displayed state. All displacements are cyclic. The target is the population after one synchronous update in the nonlinear control world of DISTINCTION-001.

The starting representation is `Phi = (W, D_1, ..., D_floor(n/2))`, where `W = sum_i x[i]` and `D_d = sum_i (x[i] != x[i+d])`. The predictor knows the fixed domain length and may in principle compute **any** function of this tuple. Its only state measurements are the coordinates of the tuple.

A certificate supplies two states and claimed targets. The checker recomputes both targets and requires equal length, equal Phi, different targets and different values of a separately defined feature `f(x)`. Every function of Phi must give the same answer on the pair, so it must miss at least one target. The different feature values prove that `f` carries information absent from Phi. This defines “new” relative to the starting representation. A supplied implementation language defines all features.

A passing certificate admits the submitted predictor to exhaustive evaluation on the complete domain. Matching both witness targets alone gives no guarantee about the other states. An incorrect formula retains its valid certificate and earns a refutation with a concrete counterexample.

## Development witness and repair

| Initial state | W | (D1, D2, D3, D4) | C1 | C2 | T111 | Next state | Target | Predicted |
| --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| 11100100 | 4 | (4, 6, 4, 4) | 2 | 1 | 1 | 10011111 | 6 | 6 |
| 11011000 | 4 | (4, 6, 4, 4) | 2 | 1 | 0 | 10010101 | 4 | 4 |

Let `l, c, r` be the initial bits at `i-1, i, i+1`. The update is `l XOR (c OR r)`. In ordinary integer arithmetic the OR is `u = c + r - cr` and the XOR is `l + u - 2lu`. Substitution gives

```text
next[i] = l + c + r - cr - 2lc - 2lr + 2lcr
```

Sum over all positions. The three single-bit sums give `3W`. Both adjacent-pair sums give `C1`, and the sum of `lr` gives `C2`, where `C_d = sum_i x[i]x[i+d]`. The final sum gives `T111 = sum_i x[i-1]x[i]x[i+1]`. Thus

```text
W(next(x)) = 3W - 3C1 - 2C2 + 2T111.
```

For any displacement, summing `a XOR b = a + b - 2ab` gives `D_d = 2W - 2C_d`. Hence `C_d = W - D_d/2` uses only the old representation. For a signed displacement reduce modulo `n` to `k` and use `min(k,n-k)`. At distance zero, `D_0 = 0` and `C_0 = W`. Coincident cell references read the same bit each time, and the sum still runs over all `n` positions. This covers rings of lengths one and two. The algebra establishes the identity for every positive length. The executable checks cover the finite domain below.

## Finite results

| Split | Ring lengths | Input states | Prediction errors |
| --- | --- | ---: | ---: |
| Development, including the supplied witness size | 1–8 | 510 | 0 |
| Reserved evaluation | 9–16 | 130,560 | 0 |
| Total | 1–16 | 131,070 | 0 |

Each length contributes exactly `2^n` states. The partitions describe sizes within one known world family. The example and formula were available during development.

At length eight the verifier grouped all 256 equally likely states by their measurement tuple and tallied target frequencies within each group. Any predictor can choose only one output per tuple. Choosing the most frequent target in each group attains the maximum, so the exact ceiling is the sum of those largest frequencies divided by 256.

| Measurement tuple | Classes | Ambiguous classes | Maximum correct | Uniform accuracy |
| --- | ---: | ---: | ---: | ---: |
| Phi | 29 | 1 | 248 / 256 | 96.875% |
| (Phi, T111) | 30 | 0 | 256 / 256 | 100% |

The single ambiguous class has signature `(4,4,6,4,4)` and contains eight states each with targets 4 and 6. The report includes all class histograms for both representations.

## Submit a feature and predictor

See [the full example](proposal.json). The strict JSON object has five fields. `name` is a display label, `origin` records the submitter's stated provenance, `feature` and `prediction` are prefix-expression arrays, and `witness` is an ordered pair of objects with `initial` and integer `target` fields. The label and origin cannot affect evaluation. Extra fields, duplicate keys, noninteger numbers, ill-typed arguments, unrecognized operations and incorrect arities are invalid.

| Type | Forms | Semantics |
| --- | --- | --- |
| Feature | `["count", b]` | Count positions where Boolean expression `b` holds on the initial ring |
| Boolean | `["cell", d]`, `["bit", v]` | Initial bit at `i+d` or literal bit 0 or 1 |
| Boolean | `["not", b]`, `["and", b, b]`, `["or", b, b]`, `["xor", b, b]` | Boolean operations at one position |
| Prediction scalar | `["W"]`, `["D", d]`, `["C", d]`, `["int", z]` | Population, cyclic mismatches, derived pair count or integer constant |
| Prediction scalar | `["feature"]` | The single proposed feature value |
| Prediction scalar | `["add", s, s]`, `["sub", s, s]`, `["scale", z, s]` | Exact integer arithmetic |

Raw cell access belongs to the Boolean feature language. The prediction language consumes measurements and supplies a bounded way to submit an executable repair. The obstruction and histogram ceiling cover even arbitrary functions of the old measurements. Evaluation dispatches on a closed set of operations. A feature has no operation for file access, oracle queries, target values, user-defined calls or code execution.

The parser allows at most 8,192 bytes per submission and 131,072 bytes per evidence report. Each tree can contain up to 64 operation nodes and have depth up to 16, counting the root as depth one. Integer parameters are in `[-32,32]`. Binary states have length 1–16. Before running either witness, admission budgets at most 40,000,000 expression-node visits across the witness and required exhaustive pass. A state of length `n` costs one count node, `n` visits per Boolean node, and one visit per prediction node. The fixed world, sizes and bounded linear integer expressions also bound the remaining per-state work.

The report embeds the whole submission and records node counts and canonical JSON byte lengths (ASCII with escaped non-ASCII, sorted keys, comma/colon separators, no whitespace). Integer operands contribute bytes even though they are parameters of a node. The development feature occupies 59 bytes and six nodes. The prediction occupies 105 bytes and eleven nodes. The complete submission occupies 352 canonical bytes. These sizes assume the documented fixed interpreter.

## Replay and audit

From the repository root with Python 3.10+ and the standard library, run the complete deterministic check.

```bash
bash experiments/distinction_002a/reproduce.sh
```

The following commands also export every exhaustive observation.

```bash
d=experiments/distinction_002a
out=$(mktemp -d)
sha256sum --check "$d/SHA256SUMS.txt"
python -m experiments.distinction_002a.verify "$d/proposal.json" "$d/evidence.json"
python -m experiments.distinction_002a.run "$d/proposal.json" --cases "$out/cases.jsonl" > "$out/evidence.json"
python -m experiments.distinction_002a.verify "$d/proposal.json" "$out/evidence.json" > "$out/verification.json"
python -m experiments.distinction_002a.checks > "$out/controls.json"
cmp "$d/evidence.json" "$out/evidence.json"
cmp "$d/verification.json" "$out/verification.json"
cmp "$d/controls.json" "$out/controls.json"
```

The top-level manifest covers the pilot archive, project documentation, CI workflow and the new experiment manifest. The experiment manifest covers this directory’s source, protocol, submission, evidence and replay records. Run both manifest checks from the repository root.

The optional `--cases` writes each exhaustive observation to a new JSONL file. Each row is `[initial, Phi, feature, prediction, next, target]` in canonical JSON followed by LF. Enumeration visits increasing lengths, then increasing unsigned words with the leftmost cell as bit zero. The report stores a SHA-256 digest of these rows per length. The verifier independently rebuilds every row and digest. The default compact evidence includes full observations for both witnesses and the first prediction failure, when present.

`run.py` uses the pilot's bit-packed world and a Boolean mask interpreter. `verify.py` enumerates cell lists, computes every mismatch by comparing cells, applies the synchronous rule, and evaluates the Boolean expression at each position. It implements its own scalar evaluator, certificate checks, census, histograms and work counts. Both programs share wire-format validation, resource policy and JSON serialization. The checker takes the original submission separately, fixes the domain itself, and compares every reported field. The independent replay receipt is [verification.json](verification.json).

| Exit | Verdict | Meaning |
| ---: | --- | --- |
| 0 | `verified_finite` | Valid certificate and exact repair on the full specified domain |
| 2 | `invalid_input` | Malformed or out-of-contract submission or report |
| 3 | `refuted_claim` | A failed certificate, an incorrect prediction, or a report contradicted by replay |
| 4 | `resource_exhausted` | An input, expression or admission-work limit was exceeded |

A faithful report of a refutation gives `evidence_agrees: true` in the verifier receipt and exit 3. An altered measurement, score, scope or verdict contradicting the replay gives `evidence_agrees: false`. Exhaustion leaves the scientific claim undecided.

## Controls and costs

The false witness target, unequal old signatures, constant feature and renamed population each fail the corresponding certificate check. The predictor `4 + 2*T111` matches both witness outcomes but misses 121,118 of 131,070 cases. Its first counterexample is the length-one state `0`, with prediction 4 and target 0. Oracle access, a raw cell in the predictor, a Boolean offset and an extra self-reported score are invalid. An oversized work estimate exhausts the budget before evaluation. The verifier independently rejects a fabricated success certificate and a perfect-score report missing its length-16 row.

A second authored control counts live centre cells whose neighbours differ. This feature equals `2C1 - 2T111`. A different submitted prediction, `W - C1 + D_2 - feature`, passes all 131,070 cases. It exercises the same interface with a different measurement and negative displacements. All control submissions, outcomes, counterexamples and replay costs are in [controls.json](controls.json).

| Work per implementation, supplied example | Witness | Exhaustive certification |
| --- | ---: | ---: |
| Oracle queries and feature evaluations, each | 2 | 131,070 |
| Oracle cell updates | 16 | 1,966,082 |
| Pair comparisons (proxy) | 64 | 14,563,552 |
| Feature node visits (proxy) | 82 | 9,961,480 |
| Prediction node visits (proxy) | 22 | 1,441,770 |

The runner and verifier each incur the table's costs. Witness replay is additional to the exhaustive pass. The bit-parallel implementation charges the equivalent scalar cell work. These proxies exclude parsing, hashing, histogram maintenance, control flow and memory costs. No search or fitted model selected the fixture. The deterministic records omit wall time and machine metadata. This milestone makes no speed, historical priority or autonomous grammar-invention claim. See the [future study](../../NEXT_EXPERIMENT.json).
