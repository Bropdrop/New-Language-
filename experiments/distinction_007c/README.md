# DISTINCTION-007C · When should the learner switch its query policy?

A learner can sometimes pay for learning with feedback it already had to acquire. Here it finished each target with a certified truth table, then used that table to calculate how many questions nine public query policies would have needed. On 32 paired streams it used **98,329 observations** and spent **15,495,673 ticks** under the frozen cost model. Buying source experience once per stream cost 17,666,405 ticks. Using the label-free mixture throughout cost 16,832,299. A more eager online learner cost 15,489,045. [Protocol](PROTOCOL.md) · [Complete results](evidence/report.json)

## How a stale memory was detected

The governor begins each stream on the 007B label-free mixture. Its only feedback is the final certificate from its own just-completed target. Every sixteen completions, it compares the number of questions its current policy took with the number each alternative would have taken on those same rules. A proposal to switch must save at least six questions across that block. The next task then uses the chosen policy. No context identity, change flag or current-task answer reaches the governor.

For example, single-change stream 0 began on policy 8 (the mixture). In its first block the mixture took 126 observations and specialist 2 would have used 107, so it installed specialist 2. The evaluator changed the hidden context at target index 177. At index 192 the governor saw that specialist 2 had cost 138 observations across the preceding block, versus 97 for specialist 5. It switched. The evaluator independently confirmed that specialist 5 had lower expected query cost in the new context. The actual new context was 6. The learner improved its policy without identifying the context exactly. [Decisions and block scores](evidence/report.json)

| Workload | Actual changes | Installed specialist stale | Switched to lower expected cost before next change | Median delay on stale cases |
|---|---:|---:|---:|---:|
| Stable | 0 | 0 | — | — |
| Single change | 8 | 8 | 8 | 15 tasks |
| Return to original context | 16 | 16 | 16 | 15 tasks |
| Change every 47 tasks | 80 | 73 | 73 | 18 tasks |

Staleness was assessed by exact expectation over the new context's full 60-rule target distribution. Across the 97 eligible changes the median delay was 15 tasks and the maximum was 26. At the other seven changes the governor was using the mixture. Across the eight stable streams it made nine changes after initial installation, including the first move away from the mixture in each stream. A switch alone is insufficient evidence of environmental change. The checker records the complete change-by-change outcomes.

## Paired cumulative cost

The 007B query-only break-even projection concerned buying sixteen source certificates under a fixed context. Here the new feedback policy purchases zero optional source labels. The predeclared horizons are nested prefixes of the same streams. Each column includes source acquisition, installation, storage and the declared computation charges.

| Targets per stream | Governed | Learn once at launch | Never learn (mixture) | Eager online updates |
|---:|---:|---:|---:|---:|
| 64 | 2,045,995 | 2,510,304 | 2,150,505 | 2,050,874 |
| 128 | 3,920,029 | 4,399,584 | 4,235,060 | 3,918,750 |
| 129 | 3,949,943 | 4,428,792 | 4,267,139 | 3,949,369 |
| 192 | 5,954,438 | 6,503,722 | 6,356,829 | 5,947,791 |
| 256 | 7,896,053 | 8,810,981 | 8,444,979 | 7,877,840 |
| 384 | 11,722,118 | 13,437,583 | 12,623,723 | 11,711,918 |
| **512 (primary)** | **15,495,673** | **17,666,405** | **16,832,299** | **15,489,045** |

| Policy at 512 | Source queries | Target queries | Installs incl. launch | Stored bits | Total ticks |
|---|---:|---:|---:|---:|---:|
| Governed, six-query hurdle | 0 | 98,329 | 186 | 836,314 | 15,495,673 |
| Eager, one-query hurdle | 0 | 98,108 | 377 | 837,692 | 15,489,045 |
| Never, label-free mixture | 0 | 108,774 | 32 | 852,177 | 16,832,299 |
| Always, launch memory | 3,809 | 110,198 | 32 | 911,326 | 17,666,405 |
| Matched, rotated launch memory | 3,809 | 126,019 | 32 | 990,431 | 20,060,438 |
| Refresh, always reacquire every 128 | 15,328 | 102,093 | 75 | 953,819 | 18,233,274 |
| Relabelled online memory | 0 | 117,664 | 186 | 932,989 | 18,419,602 |
| Privileged context oracle | 0 | 92,815 | 136 | 780,755 | 14,439,219 |

The governor beat launch learning on **32/32 streams**, the mixture on **26/32**, and eager updating on **16/32** with shared setup allocated equally. At 512 it beat the mixture by 1,336,626 ticks and launch learning by 2,170,732. Within the volatile profile the mixture was cheaper by **42,412 ticks** under that shared allocation. The report also gives the full price for deploying each profile in isolation.

Eager updating made 191 more installations and used 221 fewer target observations. It finished **6,628 ticks cheaper** on aggregate. When the install price rises from 128 to the predeclared 1,024 ticks and other prices stay fixed, the governor becomes 164,508 ticks cheaper than eager. When observations are free and the install price stays at 128, the mixture costs 334 ticks less than the governor. These are reratings of frozen actions. They establish the dependence on prices and leave optimal switching open.

## What was charged

The primary tariff is 128 ticks per source or target query, one per logical stored bit, 128 per install including launch, and one per counted operation. The bank is installed once for a deployment with 32 streams. Each arm pays for its public trees, side data, common learner and world source, arm-specific controller, working state, complete observations, final tables, bought source choices and timestamped changes. The governor's additional controller is 1,860 source bytes. Its public depth table takes 8,736 bits and 15,092 tree steps and writes to build. A feedback update costs one row read and nine additions per target. Decision comparisons, source likelihood scoring, broker conjunction tests and certificate work are all metered. The governed deployment used **2,049,439 work units** including preparation. [Meter definitions](prices.py) · [Invoices by arm, profile and horizon](evidence/report.json)

Cold sensitivity charges the 007B dynamic-program planning operations for every available tree. At the primary horizon cold totals were 16,891,141 ticks for governed and 16,987,351 for the mixture. These are explicit accounting proxies. Common interpreter machinery, allocation administration, audit compute and physical Python object layout have distinct costs. Logical archive size assumes the published framing. The compressed transcript archive is 170,239 bytes. One complete local replay took 9.90 seconds and peaked at 115,944 KiB of resident memory on Linux. This machine-specific measurement includes independent auditing and stays outside the deterministic tariff. The setup and release program, broker, and independent checker are inventoried separately in the manifests.

## Certification and limits

The workload contains 16,384 paired target draws, eight arms and **131,072 verified target releases**. The broker realized 2,048 source releases for possible purchases across the deployment. Each buyer bears its own source cost, including the matched arm's donor acquisition. As a separate numerical check, the verifier reconstructs 007B's monotone hypothesis census and optimal trees, redraws each assigned rule, checks every labelled path and derives both extremal monotone completions. A release requires equality of those completions and the assigned sixteen-bit rule. All source and target checks passed. The verifier reconstructed every decision from independently replayed observations of earlier tasks. It separately computed expected costs over the target distribution for every scored change. Thirteen controls or cross-checks include an unearned early specialist, a fabricated release, a missing horizon, unbilled source or switch work, rejection of provisional feedback and a second pass over all 56 primary-cohort arm/prefix invoices. [Controls](evidence/controls.json) · [Independent verifier](verify.py)

Changing query order preserves 007B's proof because every available tree terminates only after the broker's monotone contract and local evidence determine the complete rule. The unrestricted point-label interface still needs all sixteen observations. Governor feedback concerns the next task's query cost. The acquired state is a policy index and block scores over supplied alternatives. There are zero new operators, zero experimental model calls and zero paid calls. Only the deployment contexts of one public development family changed. Independent-family transfer and CEI remain unmeasured. [007B theorem](../distinction_007b/THEOREM.md) · [Independent custody procedure](../distinction_006c/FUTURE_EVALUATION.md)

## Reproduction and use

From the repository root on Linux with Python 3.12:

```sh
python -m experiments.distinction_007c.replay
python -m experiments.distinction_007c.verify
printf '%s\n' '[3,5,6,9,10,12]' '[1,2]' | python -m experiments.distinction_007c.session
```

The session reads one positive program per line, chooses its policy before reading that line, and prints its queries and certificate. The replay verifies manifests, recreates the single seed allocation and all eight arms, checks the results, runs the controls and compares regenerated evidence byte for byte. The investigator has programmatic access only to allowed feedback. The repo is a public offline simulation running under a trusted local runtime. The preservation inventory binds 508 of 510 pre-existing files at starting main `d5d6c99`. The other two are the updated navigation pages. [Protocol](PROTOCOL.md) · [Claim ledger](claim_ledger.json)
