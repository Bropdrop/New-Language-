# DISTINCTION-003B · witness reachability and informative query selection

**All four query policies found exact predictors for all eight fresh worlds. Only two policies diagnosed an information loss from their own observations.** At length 12, globally excluding previously queried rotation orbits sufficed to find all five available obstructions under either priority seed. At length 13, that policy missed all seven available obstructions. Preferring a nonzero contrast in the public motif vocabulary found all seven under each seed.

The experimental unit is a fresh four-input Boolean table. Each unit appears in 16 matched conditions. Every run used the same 32-query budget and the same fitting procedure. The first 16 queries and responses were identical across policies within a world, length and seed. The independent verifier reconstructed every query from its priority order, full R2, observed labels and policy. Its cell-list outcomes and fraction-free fits agreed with the operator scorer and rational solver. [Protocol](PROTOCOL.md) · [All 160 conditions and costs (CSV)](evidence/conditions.csv) · [Claim ledger](claim_ledger.json)

## Fresh-world results

Each entry counts **investigator-certified extensions out of eight fresh worlds**. The numerator also equals the number of observed true witnesses here. Every submitted feature on such a pair separated it, and every corresponding predictor passed both exhaustive splits. Exact prediction alone was 8/8 in every cell.

| Query policy | 12 · cedar | 12 · quartz | 13 · cedar | 13 · quartz |
| --- | ---: | ---: | ---: | ---: |
| Seeded random continuation | 0/8 | 0/8 | 0/8 | 0/8 |
| Legacy equal-R2 pairing | 0/8 | 0/8 | 0/8 | 0/8 |
| Global orbit exclusion | 5/8 | 5/8 | 0/8 | 0/8 |
| Global exclusion with public contrasts | 5/8 | 5/8 | 7/8 | 7/8 |

Global exclusion reached 32 distinct rotation orbits in every run. Legacy pairing reached 18. At length 12 the global policy's first witnesses arrived at query 28 (cedar) or 19 (quartz). Public contrasts reached those same worlds at query 18 or 17, respectively. At length 13 both seeds in the contrast arm found draw 3 at query 20 and the other six reachable worlds at query 18. Every policy still spent all 32 disclosures. Across fresh and control contrast runs, 38 span-four selections requested **two** new endpoints and ten used an observed anchor. The logs include the vector, tried-span rank and independence decision for each selection. Wider-vocabulary contrasts sometimes repeated directions or yielded equal labels. [Raw requests, responses, fit attempts and contrast traces](evidence/frozen.jsonl)

The post-freeze census below counts unordered pairs of displayed states with identical full R2 and different true populations. Each count is independent of the investigator's query order.

| Fresh draw | Table (decimal) | First length with a witness | Pairs at 12 | Pairs at 13 |
| --- | ---: | ---: | ---: | ---: |
| 0 | 5605 | 12 | 144 | 338 |
| 1 | 55503 | 12 | 144 | 338 |
| 2 | 60901 | 13 | 0 | 169 |
| 3 | 64616 | 12 | 144 | 169 |
| 4 | 58027 | 12 | 144 | 338 |
| 5 | 2563 | 13 | 0 | 169 |
| 6 | 21096 | 12 | 144 | 338 |
| 7 | 62195 | 14 | 0 | 0 |

Of the 64 fresh submissions at each length, the length-12 counts were 20 observed, 20 reachable but missed, and 24 unavailable at that length. At length 13 the counts were 14, 42 and 8. Every fresh world had an obstruction somewhere through length 16. The two old-only controls had none through 16 and all 32 control submissions were exact using R2 alone. Every fresh draw remains in each primary denominator, including draw 7. [Per-length census, first evaluator pairs, measured certificates and formula definitions](evidence/evaluation.json)

For example, the length-12 global policy on draw 0 with seed cedar observed `101111001011 → 3` and `101111100110 → 5`. Both have R2 = (8,6,6,6,6,6,4,3,1). The synthesized g = −2N(1?11)+2N(1111) takes values −4 and −2. The frozen predictor n−2W+2C1+2C2−3T111+g gave zero errors on 16,382 development states at lengths 1–13 and 114,688 reserved states at lengths 14–16. The same split applies to every submission. No general all-length identity was tested.

## Work, failures and controls

There were 5,120 population disclosures and 160 terminal messages. There were zero rejected requests, invalid submissions, retries, failed terminal fits, resource stops, experimental model calls or paid inference calls. All 128 fresh fits rejected the old-only linear stage and fit at span four. Only 34 of these matched submissions had the required observed certificate. The other 94 had exact predictions without a certificate. The failed linear stage alone says nothing about an arbitrary function of R2.

| Discovery work over 40 conditions per policy | Random | Legacy | Global | Contrast |
| --- | ---: | ---: | ---: | ---: |
| Priority SHA-256 evaluations | 245,760 | 245,760 | 245,760 | 245,760 |
| Rotation candidates examined | 16,000 | 3,112,960 | 3,112,960 | 3,112,960 |
| R2 signatures computed after caching | 1,240 | 19,680 | 19,680 | 19,680 |
| Partner tests | 0 | 33,950 | 229,960 | 178 |
| Public planning motif literal visits (proxy) | 0 | 0 | 0 | 2,769,120 |
| Contrast coordinates formed | 0 | 0 | 0 | 30,400 |
| Edge visits charged | 0 | 0 | 0 | 45,356 |
| Rank cells charged | 0 | 0 | 0 | 46,077 |
| Final fit matrix cells charged | 317,498 | 228,850 | 308,188 | 316,432 |

Discovery disclosures correspond to 70,400 direct synchronous cell updates. Each certification implementation covered 20,971,200 submission/state predictions, sharing 1,310,700 evaluations of the ten distinct formulas. Each pass computed 1,310,700 world populations, equivalent to 21,626,902 simulator cell updates. Independent policy replay additionally checked all 5,120 disclosures. The work ledger records term visits, cached signature work, individual fit failures, observation work and canonical description sizes. Features occupied 2–36 bytes and predictors 9–65 bytes in compact JSON. A fresh direct-rule payload is 16 bits plus its fixed simulator. Each submitted expression used the existing interpreter with zero added interpreter bytes. These proxies have different units and omit Python overhead. [Detailed accounts](evidence/verification.json)

On the original Linux collection, summed elapsed time for the 160 child runs was 20.29 seconds and the largest reported child peak RSS was 16,384 KiB. Operator scoring took 13.32 seconds and independent replay took 17.99 seconds on that host. Timing covers those process scopes and is outside deterministic byte comparison. [Discovery timings](runtime/discovery_runtime.json) · [Scoring](runtime/evaluation.json) · [Verifier](runtime/verification.json)

Controls rejected a false target, an omitted f2 component, a renamed T111, forged success, omission of a reserved size, altered allocation and submission commitments, a repeated orbit and forbidden prediction access. A nonzero feature contrast with equal true labels earned no obstruction credit. One witness-fitting predictor failed every one of 16,384 tested length-14 states. Separate controls exercised all eleven computational caps, the 32-observation and 40-request limits, and a truly unreachable length-12 witness on an exposed fixture. [Control outcomes](evidence/controls.json)

## Freeze chronology and reproduction

| Checkpoint | Contents |
| --- | --- |
| [Protocol and executable freeze](https://github.com/Bropdrop/New-Language-/commit/7afd7c20c528ebd8d0d3b5c10150f616f8b209ce) | Design, investigator, both numerical implementations, controls and budgets, before allocation |
| [Allocation commitment](https://github.com/Bropdrop/New-Language-/commit/867fb3f903862b72289180765f01f093586a9c63) | Salted commitment before any investigator observation. After release, replay recovered all eight first accepted candidates, with zero skipped candidates or abandoned draws |
| [Joint submission freeze](https://github.com/Bropdrop/New-Language-/commit/528029075fe58a30440fe47e90f3aa32c79650b7) | All 160 transcripts, terminal decisions and digests before reserved scoring |
| [Unsealing and independent evaluation](https://github.com/Bropdrop/New-Language-/commit/a860f1419b1aba0ee8bf4b84c24672d9634c4bf7) | Allocation, full census, two-split results, verification accounts and controls |

From the repository root on Linux with Python 3.10+ and GNU sha256sum, run

```bash
bash experiments/distinction_003b/reproduce.sh
python -m experiments.distinction_003b.report | cmp - experiments/distinction_003b/evidence/conditions.csv
```

The script hashes all 108 files tracked at the reviewed baseline, checks the four older scientific manifests, replays the released allocation through fresh capped pipe processes, and compares the commitments, transcripts, independently verified evaluation, accounting and controls byte for byte. It uses a temporary directory and never allocates replacement worlds. [Baseline inventory](baseline.sha256) · [New manifest](SHA256SUMS.txt)

## Limits and next experiment

The 003A result remains 4/4 exact predictors and **0/4 investigator-certified extensions per arm**. Its independent review regenerated six evidence files using an explicitly in-process adapter. The review host blocked the original Unix-socket reproduction after its committed verifier passed, and original main CI passed on a compatible host. Here the offline trial actually used anonymous pipes and child CPU/address-space caps. The original Docker guest failed its cgroup preflight. A model trial remains unrun. [003A review and environmental boundaries](../../reviews/distinction_003a_2026-12-02/README.md)

The evidence supports finite witness diagnosis from observations by a deterministic investigator in this deliberately well-matched local-rule vocabulary. Eight worlds and two priority seeds limit the comparison. Global minimality, compression against direct simulation, speed advantage, family-level transfer and autonomous grammar invention remain unestablished. A useful next offline comparison would freeze a matched length-14 arm on **new unscreened tables** and test whether the added reach justifies its additional planning work. Draw 7 and every other released table now belong to the exposed registry.
