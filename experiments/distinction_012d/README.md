# DISTINCTION-012D · Can a learned generator find the next useful proposal sooner?

**The generator learned to propose several equations at once. Carrying that edit gave no discovery advantage over resetting it on this fresh development cohort.** Both found the same twelve material policies on the same three of twelve target devices. Carry was slower on all three and spent 140,418 more acquisition ticks. A fixed generator that optimized validation work found a material policy on five devices and cost less than every other arm. [Paired evidence](evidence/comparison.json)

## What was frozen

Before training, the project published the [protocol](https://github.com/Bropdrop/VCE/commit/ba8c9694075d9b604f60a24efc5b4f16e81565f4), all [twenty devices and 288 goals](https://github.com/Bropdrop/VCE/commit/414ba775564a96eceda4c0160fca4361e99ea2f1), and the [investigator, service tariff and verification semantics](https://github.com/Bropdrop/VCE/commit/344174d4442af8b66b3ab1223232316c7c2dc486). Eight source devices and twelve new target devices alternate between random permutations and arbitrary maps. The allocation used the preceding main commit and public hash addresses, with no performance screening or replacements. No duplicate goal required retention at the retry cap. These are fresh devices within two existing development distributions.

Experience produced four parameterized instructions. Each binds variables to local actions, checks the equation from all six initial states and proposes up to six distinct verified equations together. The variable-binding interpreter was supplied. The [generator and target parents](https://github.com/Bropdrop/VCE/commit/c75c4a9e9529d81f3b1be273045295c846dd30ac) were sealed before target discovery. Carry, reset and ordering-only forks have identical solver rules, complete solver table hash, ancestry cost, source charge, goals, credit and trial cap. The reset drops only the learned generator instructions. Each arm selects by validation and freezes its [entire paid proposal stream](https://github.com/Bropdrop/VCE/commit/f573931e89b643471d4c1f7a07b9efc9ab028655) before reserved scoring. The replay reproduces those selections with the reserved fields removed. Public commitments and function-level separation provide no hostile-process blinding.

## Discovery and acquisition

A material proposal saves at least 1% of the inherited solver's execution work on **both** the four validation and eight reserved goals for its target. Its time is the completed validation purchase timestamp, including all earlier work. Qualification on reserved goals is retrospective. An unsuccessful search contributes its full 2,000,000-tick horizon to the time sum, even when it spent less. The acquisition column is the amount actually spent, including failed attempts, certification and each applicable share of source learning. Execution savings describe a single pass over the reserved goals.

| Generator | Devices with material discovery / 12 | Sum of censored discovery times | Distinct material policies across devices | Paid proposals | Complete acquisition ticks | Reserved ticks saved by validation winner |
|---|---:|---:|---:|---:|---:|---:|
| Carry learned constructor | 3 | 21,496,779 | 12 | 154 | 21,658,111 | 3,108 |
| Reset to literal | 3 | 21,432,651 | 12 | 156 | 21,517,693 | 3,108 |
| Learned order, literal edits | 3 | 21,493,707 | 12 | 154 | 21,645,029 | 3,108 |
| Source-free literal | 3 | 19,857,588 | 12 | 203 | 18,925,084 | 3,108 |
| Fixed pattern batches | 3 | 19,729,352 | 10 | 199 | 18,746,392 | 2,737 |
| Fixed validation optimizer | **5** | **16,821,229** | 5 | 12 | **8,295,758** | **4,685** |

The twelve material policies for carry and reset were identical when matched by device and set of left sides. On devices 7, 8 and 10, carry took 1,013,384, 1,201,870 and 1,281,525 ticks to first discovery. Reset took 988,424, 1,183,822 and 1,260,405. The paired difference was 64,128 ticks across the three discoveries. Both arms missed on devices 0–6, 9 and 11. The first-strict-gain criterion identified the same three devices. The record also includes post-parent times, best attainable reserved gain in each purchased stream, actual unspent balances and every failure. [Per-device outcomes and invoices](evidence/comparison.json) · [All purchases and refusals](evidence/selections.json)

Carry and reset each paid the full 6,300,251-tick source bill across the fleet. Binding the learned patterns added 235,008 ticks, proposal handling added 11,264, and carry spent 105,854 fewer ticks on certificates. Those three differences account for the entire 140,418-tick acquisition premium. The fixed optimizer paid 1,538,724 ticks to profile validation and bought just one candidate certificate per target. All amounts use the frozen offline tariff. [Itemized invoices](evidence/comparison.json)

## Why the edit fell short

The source phase bought 47 of 48 planned candidate certificates for 6,300,251 ticks. Device 5 exhausted certificate credit. Of 44 scored patterns, the four retained each reduced execution work on one evaluated source device and none reached the source one-percent threshold. The protocol admitted positive aggregate gain. Of 1,152 target bindings, 923 failed the equation, 225 were ineligible and four were proven. Only two learned instructions produced nonempty target proposals. On device 4, pattern `abcb/cbba` simultaneously certified `2303 → 0332`, `3002 → 2030` and `3212 → 1223`. This target proposal is outside the reset generator's single-step capability. It **increased** validation work by 788 ticks and reserved work by 1,585. The other proposal also cost more to execute. Every material carry discovery came from literal fallback. [Source support and failed purchases](evidence/source.json) · [Reserved results](evidence/assessment.json)

The fixed validation optimizer counts how often each admissible four-letter suffix occurs before the validation search stops. It buys the full index and histogram before choosing up to six suffixes. Their savings add exactly under this cold-search tariff. Five of its single-step compound proposals qualified, including on devices 1 and 9 where the trained arms had no material discovery. All twelve optimizer purchases fit in credit. Carry, reset and ordering-only each stopped eight times for certificate credit, once at the 32-purchase cap and three times at the end of the candidate stream. The fixed literal and fixed batch arms each had seven credit stops, two trial caps and three completions. This comparison treats device as the experimental unit. It establishes neither a general impossibility of learning a useful generator nor a wall-clock speed ranking. [Proof and comparator scope](THEOREM.md) · [Frozen tariff](TARIFF.md)

## Reproduce and audit

```sh
python -m experiments.distinction_012d.replay
```

Run from the repository root with Python 3.12. The replay checks preservation and manifests, regenerates the workload and freeze chain in a temporary directory, independently checks every purchased solver against all 5,461 raw words per device and compares every deterministic record byte for byte. The negative controls change solver ancestry, fees, streams, stop evidence and scores. Runtime measurements cover one local replay on an uncontrolled host. Source construction, target search and scientific certification used zero experimental model and paid inference calls. [Controls](evidence/controls.json) · [Claim ledger](claim_ledger.json)

Independent administration and independently withheld-family CEI evaluation are both **NOT_RUN**. Two separately exportable public handoffs are available. The governance run requires independently owned authority and auditor credentials. The family run requires a custodian, precommitted provenance and an independently audited opening. [Operator instructions](HANDOFF.md)
