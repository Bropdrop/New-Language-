# DISTINCTION-007E · Is additional learning worth buying?

At the original installation price, the controller declined the optional learner at all six sites. **Every decline selected the cheaper backend.** Direct eager deployment still cost **970,818 ticks less** across those sites because it had no admission decision to finance. At a higher price for switching query policies, the controller bought extra learning at four sites and beat eager by **1,353,990 ticks**. Always buying the learner was cheaper on that panel. [Frozen protocol](PROTOCOL.md) · [Verified invoices](evidence/report.json)

## A decision before the first target

The default backend is the unchanged 007C eager governor. The purchase is the unchanged 007D adaptive learner, including its service-price table, threshold fitting and safeguard. A site commits to one backend for 32 streams of 512 targets. The gate runs once. It has no per-target training loop.

The gate receives two historical four-stream comparisons for its site, packed into 32 bytes. Each records eager minus adaptive recurring cost at the original price and the number of policy installations avoided by adaptive. The historical streams, decisions, labels and releases can all be replayed. The gate receives the verified summary, its integrity pin, the posted price and the known deployment volume. Site assignment is a trusted provisioning input. Profiles and upcoming targets stay with the evaluator. The twelve choices and their controls were committed before drawing the target seed. [Admission code](controller.py) · [Committed choices](evidence/decisions.json)

For each half of the history the gate projects the savings over 32 streams:

```text
projected savings = 8 × [four-stream recurring savings + (new install price − 128) × avoided installs]
```

Both estimates must exceed **258,098 ticks**: 96,295 for the optional backend's startup and 161,803 for the gate. These estimates assume the site's past is informative about future recurring costs. The minimum of two panels supplies no statistical confidence guarantee. Missing evidence, a changed receipt, conflicting evidence about clearing the hurdle or an exact tie yields eager.

For example, under the high price the two mixed-site estimates were **1,272,888** and **−72,592**. The controller abstained. On the fresh tasks, the optional backend would have saved **537,532 ticks** relative to eager after its own startup. This was a missed purchase. At the returning site, activating saved 158,928 backend ticks, **2,875 short** of paying for the admission decision as well.

## Results by site

Positive savings in the last two columns favour the optional backend. They include its startup and all recurring work. The gate fee is charged separately.

| Site | Decision at 128 | Decision at 8,192 | Realized backend savings at 128 | Realized backend savings at 8,192 |
|---|---|---|---:|---:|
| Stable | Abstain | Activate | −395,897 | 378,247 |
| Single change | Abstain | Activate | −404,912 | 167,632 |
| Returning | Abstain | Activate | −405,552 | 158,928 |
| Volatile | Abstain | Abstain | −465,777 | −296,433 |
| Flicker | Abstain | Activate | −347,615 | 1,620,001 |
| Mixed | Abstain | Abstain | −430,148 | 537,532 |

Each panel contains the **same 98,304 paired fresh tasks** at six sites. There are 192 streams. Prices alter the economics of deployment; the comparison never supplies future labels to the gate. The original price is the primary endpoint. The high price is a deliberately designed stress test. [Source panels, forecasts and observed costs](evidence/report.json)

| Full deployment cost, ticks | Original price (128) | Expensive installs (8,192) |
|---|---:|---:|
| Unchanged eager | **95,553,452** | 115,834,412 |
| Always activate 007D | 98,003,353 | **113,268,505** |
| Experience gate | 96,524,270 | 114,480,422 |
| Gate with another site's receipts | 96,524,270 | 116,018,252 |
| Label-free price-only rule | 95,558,882 | 113,273,935 |
| Evaluator chooses cheaper backend per site | 95,553,452 | 112,972,072 |

**Primary result.** Abstention avoided 1,479,083 ticks compared with always activating, including gate costs. Against eager it lost exactly the cost of checking six sites. Memory from the wrong site also produced six declines.

**Stress result.** The correctly assigned receipts beat rotated receipts by 1,537,830 ticks. The gate lost to always activating by 1,211,917 ticks and to the label-free price-only dispatch by 1,206,487. The gate made no purchases at sites where the adaptive backend itself was more expensive, and missed one profitable purchase. Five correct backend choices out of six did not make it the cheapest policy.

## What abstention costs

- The entire gate module is **1,347 source bytes**, charged at eight bits per byte. A decision reserves 256 receipt bits, 256 integrity-pin bits, 256 working bits, one retained answer bit, 128 operation proxies and 64 hash rounds. Local gate cost is 11,737 ticks per site. There are zero per-target gate operations and zero new dedicated source queries.
- Historical provisioning cost **900,396 ticks per six-site panel**, including the entire 1,985-byte receipt builder, the source report, parsing, hashing, extraction and receipt creation. The 150,066-tick share brings the total to **161,803 per site**, even when it abstains. Each backend also pays 21,824 bits for the common deployment host. In the stricter comparison charging that host only to the new deployment, the gate loses to bare legacy eager by 1,101,762 ticks at the original tariff and saves 1,223,046 under stress.
- On abstention the optional Python module stayed unloaded in its fresh process and the service sheet was never built. Active sites loaded the module and built the sheet once, before receiving their first target. An independent runtime probe blocked the optional import on a declined launch and observed zero versus one actual initializer calls. Code and preparation for the optional backend are charged only on purchase. The original 007D bound is specific to its own tariff.
- The main ledger starts from an existing, independently verified artifact. If the decision service first has to acquire both source deployments, add **48,504,194 ticks** and account for their **302,587 historical queries**. Then it costs 49,475,012 ticks more than eager on the primary panel, and 47,150,204 more under stress. The original six-arm 007D experiment cost 146,874,422 ticks altogether. These are alternative standalone ledgers. Buying the same historical artifact twice would double-count it in a joint deployment. [Detailed prices and cold rebuilds](evidence/report.json)

Let E and A be the fully priced eager and adaptive backends at one site and G the gate cost. The gate pays E + G on abstention or A + G on purchase. Its excess above the cheaper backend equals G plus the absolute backend price difference if it chooses incorrectly. This identity explains the high-price gap to hindsight: 970,818 admission ticks plus the 537,532 missed saving. The frozen rule can require evidence of expected payback. Realized payback still depends on the workload.

## Reproduce and inspect

From the repository root on Linux with Python 3.12:

```sh
python -m experiments.distinction_007e.replay
python -m experiments.distinction_007e.verify
```

One local full replay took 26.71 seconds and peaked at 82,248 KiB of resident memory on Linux, including the evaluator. These machine-specific measurements are separate from deterministic deployment charges.

The replay checks manifests, reconstructs the qualification, compares the pre-allocation decisions, reruns both anchors and both priced gates in fresh interpreters, independently audits the records, runs negative controls and compares regenerated bytes. The numerical verifier reconstructs source receipts from 007D query traces, draws the prospective tasks independently, and reconstructs eager and adaptive decisions using only previous completed tasks. It recomputes each release and invoice. Every one of **196,608 anchor releases** was checked. The **196,608 physically executed gated releases** matched the selected anchors over their entire action and response transcripts. The rotated-history and price-only controls are counterfactual dispatches on those exact anchors. [Independent verifier](verify.py) · [Adversarial controls](evidence/controls.json)

This tests one purchase before deployment, persistent workload profiles, two posted prices and two supplied certified backends. A receipt digest provides integrity inside the trusted development setup. Independent world-family transfer remains unmeasured. There were zero experimental model calls, paid inference calls or new operators. The 548-file preservation inventory covers every previously tracked file at main `01a0d00` except the two intentionally updated navigation pages. [Claim ledger](claim_ledger.json) · [Independent-family protocol](../distinction_006c/FUTURE_EVALUATION.md)
