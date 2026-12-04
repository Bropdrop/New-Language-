# DISTINCTION-007D · Can the learner decide when an update is worth buying?

The learner identified some wasteful switches using only completed certificates. It **failed the primary economic test**. On 32 fresh streams of 512 tasks it saved 30,017 operating ticks relative to eager updating. Learning, storing and enforcing the threshold cost 432,186 extra ticks. Its full invoice exceeded eager's by **402,169 ticks**. The predeclared volatile-profile test also failed. All 147,456 target releases across the primary and stress cohorts passed independent certification. [Frozen protocol](PROTOCOL.md) · [Numerical results](evidence/report.json)

## What the learner learned

A challenger is the tree that would have used the fewest queries on the previous block of sixteen certified tasks. The gain is its query advantage over the installed tree. After the following block finishes, the learner can answer a different question: would switching to that challenger have covered the installation price on the following tasks? Each example pairs the original gain with this signed cost difference, even if the learner kept its old tree. No optional source queries are needed.

At the next decision it fits the positive integer threshold with the lowest empirical cost on recent examples. It keeps separate histories for repeated and changing challengers. The window size, grouping, candidate trees and update cadence are supplied. The threshold itself is fitted. On stable stream 2 at index 112, specialist 5 had beaten incumbent 7 by one query. The learner had fitted a threshold of two and kept 7. Its installed state, original gap and learned threshold are recorded before opening the next target. [Decision traces](evidence/sessions.json.gz)

Across the primary cohort the threshold ranged from 1 to 9. It changed 214 times in 26 of 32 streams. The learner kept its incumbent on **70 positive-gap opportunities** where a one-query threshold on that incumbent would have switched. Its proposal differed from a six-query threshold on the same incumbent at 88 decisions. The safeguard overrode zero primary dispatches. Masking the signed feedback to zero yielded the eager action sequence on every task. The independently scored risk minimizer scans every integer through the last distinct decision. [Training and audit](audit.py)

## Which outcomes passed?

| Predeclared question | Observed outcome |
|---|---|
| Does feedback change the threshold and installed action? | **Yes.** Primary thresholds varied, changed dispatches, and the masked control recovered eager. |
| Does it reduce both the count and cost of unprofitable installs on the primary volatile profile? | **No.** Both policies made 24 unprofitable installs. The adaptive deficit was 30,014 ticks versus eager's 29,865. |
| Does it match or beat eager on the full primary invoice at 512? | **No.** Adaptive lost on all 32 primary streams after dividing shared setup equally. It also lost in all 12 predeclared tariff sensitivity settings. |
| Is eager-relative excess cost bounded under the stated assumptions? | **Yes.** The written proof covers every prefix. A separate checker verified all 24,576 adaptive prefixes and every one-step transition case. |
| Does every released table match the assigned rule? | **Yes.** All 147,456 releases across six arms on 24,576 paired draws were certified under the positive-program contract. |

An installation is unprofitable when the new tree saves less than 141 ticks relative to its immediate predecessor on the same tasks until the next switch or the stream ends. This prices each actual residence. It is a local diagnostic, not a global optimal switching schedule.

| Profile | Unprofitable installs, adaptive / eager | Deficit ticks, adaptive / eager |
|---|---:|---:|
| Stable | 8 / 25 | 9,017 / 15,968 |
| Single change | 13 / 33 | 16,952 / 36,624 |
| Returning | 18 / 34 | 20,845 / 21,411 |
| Volatile, alternating every 47 tasks | 24 / 24 | 30,014 / 29,865 |
| Stress only, alternating every 8 tasks | 53 / 95 | 66,975 / 78,496 |
| Stress only, mixed stability | 38 / 55 | 59,971 / 62,805 |

## Cumulative cost at the primary horizon

| Primary policy, 16,384 target draws per arm | Queries | Installs incl. launch | Total ticks |
|---|---:|---:|---:|
| Learned threshold with safeguard | 98,298 | 281 | 15,936,130 |
| Learned threshold without safeguard | 98,298 | 281 | 15,936,130 |
| Masked training deltas, instrumented | 98,414 | 369 | 15,966,047 |
| Eager, unchanged 007C policy | 98,414 | 369 | 15,533,961 |
| Fixed threshold of six | 98,490 | 196 | 15,521,052 |
| Always use the label-free mixture | 108,964 | 32 | 16,860,911 |

The 29,917-tick gain over masked training isolates a benefit of signed feedback with the learning apparatus installed. Standalone eager avoids the cost of that apparatus. Its primary invoice beat the adaptive invoice at every reported prefix (64, 128, 129, 192, 256, 384 and 512). The new learner's extra fixed setup was 96,295 ticks, its added state and log cost 43,008 bits, and its additional online work was 292,883 proxy operations. Even with the fixed setup already paid, the measured operating saving at this horizon did not cover the extra online work. The logical tariff prices observations, trace storage, query execution, broker term tests and policy installations separately. One complete local replay took 8.92 seconds with 78,652 KiB peak resident memory on Linux. This includes the independent audit and is separate from the deterministic tariff.

**Secondary stress panel.** There were 16 additional streams and 8,192 draws. The adaptive arm incurred 91 unprofitable installs with a total deficit of 126,946 ticks; eager incurred 150 with a deficit of 141,301. Adaptive cost 8,644,459 ticks versus eager's 8,389,644, a loss of **254,815 ticks**. The safeguard displaced the proposed action on 362 tasks. Removing it reduced the instrumented invoice by 14,364 ticks on these particular streams. The stress results do not replace the primary volatile outcome. [Per-stream outcomes, sensitivity and cold costs](evidence/report.json)

## The guarantee and its price

The comparator is the actual 007C eager policy with its own prior incumbent on the same task sequence. Let D be adaptive minus eager service and install cost. Add 141 when the incumbents differ, covering the cost of returning to eager. Following eager cannot increase this adjusted difference. A deviating step can increase it by at most 1,654 ticks, and the safeguard permits such a step only when the prior adjusted difference is at most 141 times the ceiling of the square root of the target index.

The public price sheet gives a largest within-rule service spread of 1,372 ticks. For every nonempty prefix of length t in the billed horizon,

```text
operating excess ≤ 1,654 + 141 ceil(sqrt(t))
full invoice excess ≤ operating bound + incremental learning charges
```

The operating bound at 512 is 4,897 ticks per stream. Across the 32 primary streams the full-invoice upper bound was **654,375 ticks before observing labels**, tightening to 588,890 using measured learning work. The actual full excess was 402,169. The operating component grows sublinearly; additional per-task learning work has a linear price. The guarantee assumes a common exogenous task sequence, exact certificates and known tariffs on the canonical broker. It covers no clairvoyant comparator. This is a written proof and finite numerical verification. [Proof](THEOREM.md) · [1,102,248 transition checks and controls](evidence/controls.json)

## Reproduce and use

From the repository root with Python 3.12 on Linux:

```sh
python -m experiments.distinction_007d.replay
python -m experiments.distinction_007d.verify
printf '%s\n' '[3,5,6,9,10,12]' '[1,2]' | python -m experiments.distinction_007d.session
```

The session binds the next action before reading the broker's next positive program. It accepts up to 512 tasks per stream and emits the threshold, proposed and applied policy, queries and conditional certificate. The offline process uses a trusted local code interface. The replay validates manifests, independently audits the archive, regenerates all records from the single committed seed, rejects altered decisions and certificates, and checks regenerated bytes. The verifier reuses independent 007B/007C checker code and implements its own threshold fit and accounting checks. There are 84 independent wire-level invoice cross-checks and zero experimental model or paid inference calls.

The start was main `b8a6b9e`. The preservation inventory binds 527 of its 529 tracked files; the two entry-point documents are the intentional edits. This experiment learns a decision threshold in a supplied vocabulary. Independent-family transfer, operator invention and CEI remain unestablished. [Claim ledger](claim_ledger.json) · [External custody procedure](../distinction_006c/FUTURE_EVALUATION.md)
