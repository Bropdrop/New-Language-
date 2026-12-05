# DISTINCTION-011E · Testing whether a learned relationship still holds

The investigator carried the XOR calibration from 011D into three later epochs and actively tried to falsify it. On **36 changed development schedules and one unchanged control**, active selection with open access detected **30/36** changes with one purchase per epoch and **36/36** with a cap of eight. Under ordered-only access, **12/36** changes were indistinguishable from stable behavior on every permitted fixture. The investigator certified predictions only when every surviving explanation agreed. [Frozen protocol](PROTOCOL.md) · [Proof of the release and refusal conditions](THEOREM.md)

## A violation, two explanations, and an honest forecast

In the first epoch the old calibration predicted 2 on raw word **210**. The monitor bought the reading and got **3**. Six temporal and physical explanations survived, including a pin flip, a context-specific change and a reading offset. A check on **00** returned **0**, leaving the two schedules in which a 1 followed by a 0 flips that contribution. Both source syntaxes also remained live.

Those schedules agreed on every current dispatch decision. One recovered at the next epoch and the other persisted. At address **17**, word **0101**, they forecast readings 2 and 3 respectively, on opposite sides of the dispatch threshold. The monitor withheld the next profile. In the persistent session the next reading on **10** was **2**. In the recovering session it was **1**. Recovery restored the current calibration and retained the earlier violation in the record. In the unchanged session, two matching probes certified the current law in epoch one; 19 schedules remained, including future changes. [Sealed observations and submissions](evidence/submissions.jsonl)

## Complete paired development results

Each arm used the same 37 schedules from scratch, with the same fixture authority, posted prices and purchase cap as its comparator. Current profiles have 111 opportunities per arm, forecasts 74. Each profile covers all 256 four-symbol words. The fixed coverage policy selects probes by the symbols and adjacencies they cover, skips probes that the current evidence makes redundant, and pays for its work.

| Policy | Access | Cap per epoch | Witnessed / 36 | Detectable but missed | Impossible to witness | Current profiles certified / 111 | Forecasts certified / 74 | Purchases | Total tariff ticks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Active | Open | 1 | 30 | 6 | 0 | 39 | 8 | 103 | 1,104,708 |
| Coverage | Open | 1 | 20 | 16 | 0 | 16 | 4 | 107 | 729,175 |
| Active | Open | 8 | 36 | 0 | 0 | 111 | 19 | 156 | 1,242,712 |
| Coverage | Open | 8 | 36 | 0 | 0 | 111 | 19 | 240 | 826,202 |
| Active | Ordered | 1 | 20 | 4 | 12 | 28 | 8 | 103 | 897,593 |
| Coverage | Ordered | 1 | 20 | 4 | 12 | 16 | 4 | 107 | 722,939 |
| Active | Ordered | 8 | 24 | 0 | 12 | 60 | 12 | 148 | 1,003,020 |
| Coverage | Ordered | 8 | 24 | 0 | 12 | 60 | 12 | 156 | 792,762 |

Across 296 counterfactual sessions, **527** full profiles were certified, **953** refused, and **zero** released incorrectly within the contract. No stable control produced an alarm. At the larger open cap both policies classified all 111 current laws correctly, including 48 stable epochs and 63 changed epochs. Unconditionally reusing yesterday's dispatch profile would have been wrong on 63/111 current requests for the same fleet. Six detections by the one-probe open active policy arrived after the first detectable epoch. These denominators describe repeated measurements of 37 supplied trajectories for one calibrated device. [Complete scores](evidence/audit.json) · [Ledger](claim_ledger.json)

## What did detection cost?

At equal open service with the eight-probe cap, the active policy saved 84 purchases and 588 instrument ticks. Its total charge was **416,510 ticks higher**. Choosing the active challenge and independently reproducing that choice required more work. The one-probe open comparison delivered different levels of service. Neither comparison establishes a speed advantage. [Itemized invoices](evidence/invoices.json)

Each standalone 37-session fleet carries 611,593 setup ticks, including model construction, coverage planning, code bytes, inherited archive reads and its original 14-tick calibration, contract and seal storage and public-matrix verification. Variable charges cover candidate screening/partition, actual filter work, status/profile decisions, instrument purchases, receipts, the audit row and independent verification. A tick counts a specified logical unit such as one visited hypothesis, one profile address or one serialized byte. Packed checks of a whole vector are charged for its 256-address scope. Each policy carries the shared implementation and full reference contract. The invoices measure this monitoring implementation. Historical 011D research and training, host scheduling, Python allocation details and archival/Git transport are outside this tariff. [Cost implementation](cost.py) · [Protocol and resource units](PROTOCOL.md)

## Reproduce or stage the independent evaluation

From repository root with Python 3.11 or newer:

```sh
python -m experiments.distinction_011e.replay
python -m experiments.distinction_011e.packet /tmp/011e-public-packet
```

The export requires a new directory. The replay checks inherited bytes, reconstructs the public design, regenerates the sealed observation sessions, compares all evidence byte for byte and runs adversarial controls. The numerical verifier imports only serialization helpers. It separately derives readings from motif counts, reconstructs the full fixture and profile matrices, replays policy choices, checks compatible explanations and audits both releases and counterexamples. A standalone packet smoke test uses one previously public development transcript. The broker and learner communicate through a narrow trusted-code interface; hostile-process isolation requires external enforcement. [Independent checker](verify.py) · [Control results](evidence/controls.json) · [Preservation inventory](preservation.json)

**Independent-family CEI evaluation remains NOT_RUN.** The public handoff freezes an executable monitor and paired scorer. Actual qualification needs independently established family provenance, an externally timestamped signed commitment, isolated execution, an auditable release and independent replay. Zero external families were allocated or accessed. This experiment tests continued validity under a supplied temporal model; an unrestricted device can change outside any finite observation history. [Custodian instructions and remaining gates](CUSTODY.md)
