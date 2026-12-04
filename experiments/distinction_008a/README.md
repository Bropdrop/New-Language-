# DISTINCTION-008A · Value-of-Information Governance

**A site can sometimes prove, before asking for experience or initializing a learner, that neither purchase can pay.** In this experiment an unchanged eager policy and an optional adaptive policy must certify the same four-input monotone rules. Each site chooses one policy for its entire deployment. Better information could change which policy it buys. Its economic value comes from the difference between those two invoices.

The proof ruled out buying the adaptive policy on 3,345 of 6,144 public contracts. It also ruled out paying the historical monitoring fee on **98 contracts where some benefit from information remained possible**. The proof itself cost 14,760 ticks per site before any workload qualification. On the six primary development sites it changed zero price-only decisions and increased cost by **88,560 ticks per tariff**. [Frozen protocol](PROTOCOL.md) · [Written proofs](THEOREM.md) · [Independent audit](evidence/report.json)

## The decision before the first task

Let D be the fully priced eager invoice minus the fully priced adaptive invoice on the same future. The prover computes an interval [l,u] containing D for **every** admissible future. If u is negative, the worker starts eager with the optional learner still cold. Otherwise a positive ceiling leaves the choice open and the worker uses the published price-only decision. A zero ceiling rules out strict profit. Price-only chooses eager at installation price 128 and adaptive at 8192.

The most a signal could save relative to eager is at most max(0,u). Relative to adaptive its ceiling is max(0,−l). These are different questions when the fallback changes. A strictly larger signal price rules out buying even perfect information for this decision. The proof also gives a prior-dependent bound on expected value for a decision maker already taking the optimal action in expectation. The implementation uses the distribution-free bounds. [Decision code](bounds.py) · [Theorem and assumptions](THEOREM.md)

For example, on one general stream of 96 tasks at installation price 128, possible savings are bounded above by **51,708 ticks**. The optional adaptive policy remains an open question. Even a signal that picks the cheaper policy every time could recover at most 51,708 against the eager fallback. That is **110,095 below** the 161,803-tick service fee. On the paired deployment the adaptive invoice actually exceeded eager by 99,000. The no-pay conclusion was fixed before that outcome. Only the six large general sites were eligible to buy the actual historical service. [Public decisions](evidence/plan.json) · [Realized costs](evidence/report.json)

## Breadth of the certificates

The grid spans 1, 8 and 32 streams, horizons 1 through 512, two tariffs and two broker contracts. On general streams the first 32 choices of the two policies coincide. After that the proof bounds possible service and installation savings and subtracts mandatory learning costs. An additional broker contract enforces the same **entire set** of minimum-depth query trees on each task. Seven different rules qualify in the chosen public class. Both policies then incur exactly the same service and installation costs at any allowed horizon. The more expensive policy still pays for its initialization, state and fits. [Published permit](evidence/permit.json) · [Independent derivation](verify.py)

| Streams | General contract, last horizon with strict no-buy at 128 | At 8192 |
|---:|---:|---:|
| 1 | 73 | 64 |
| 8 | 37 | 34 |
| 32 | 33 | 32 |

All 3,072 common-minimum contracts and 273 general contracts gave a strict no-buy. The other 2,799 remained open. For the information purchase, 3,345 contracts rejected a one-tick quote, 3,443 rejected 161,803 and all 6,144 rejected 48,504,194. None landed exactly on a boundary. Counts describe a published grid of contracts, with no probability weighting. [Complete grid](evidence/grid.json.gz)

## What happened on fresh workloads

One fresh allocation supplied all futures after the decisions were frozen. Each of the six primary profiles had 32 streams of 512 tasks. Both prices and all arms used the same assignments within a site. The investigation arm was permitted to buy 007E's existing historical receipt on all six sites at each price. No fresh target outcome was available at the purchase decision. The table gives ticks for a six-site panel with the existing public query bank available. All five columns include the common host.

| Install price | Eager | Always adaptive | Price-only | Proof with price fallback | Proof with historical investigation |
|---:|---:|---:|---:|---:|---:|
| 128 | 95,603,418 | 98,122,753 | 95,608,848 | 95,697,408 | 96,668,226 |
| 8192 | 115,795,674 | 113,549,185 | 113,554,615 | 113,643,175 | 114,981,247 |

At 128 the historical service chose eager six times and added its entire fee. At 8192 its change to eager helped the volatile site by 126,008 ticks after its fee, hurt the mixed site by 816,868 and left four backend choices unchanged. Across the panel, investigation cost **1,059,378** and **1,426,632** more than price-only, respectively. Pricing original history acquisition from scratch raises the investigation totals to 145,172,420 and 163,485,441. At the high price adaptive achieved real savings over eager on five primary sites and a real loss on one. The bounds had left the sign of the backend savings undecided on all twelve primary comparisons. [Site invoices and decisions](evidence/report.json)

The ten prespecified secondary sites exercise the short and restricted workloads where the proof can change a purchase. At 128 each proof decision cost extra relative to price-only. At 8192 the proof cost less on seven sites. Positive differences below mean that the proof arm cost more. These individually chosen cases have no pooled deployment-frequency interpretation.

| Broker | Streams × tasks | Proof minus price-only at 128 | At 8192 |
|---|---:|---:|---:|
| General | 1 × 16 | +14,760 | −82,825 |
| General | 1 × 32 | +14,760 | −83,108 |
| General | 1 × 48 | +14,760 | −83,394 |
| General | 1 × 64 | +14,760 | −83,674 |
| General | 1 × 96 | +14,760 | +14,760 |
| General | 8 × 64 | +14,760 | +14,760 |
| General | 32 × 128 | +14,760 | +14,760 |
| Common minimum | 1 × 32 | +96,530 | −1,338 |
| Common minimum | 1 × 96 | +96,594 | −2,406 |
| Common minimum | 32 × 512 | +112,882 | −305,429 |

## Costs, evidence and reliability

- **Deciding.** All arms pay 29,400 bits for the same worker. Price-only costs 905 more ticks. Proof pays that charge plus 13,736 bits for its entire decision module, 512 working bits, 256 decision bits and 256 operation proxies. The common-minimum proof also pays 81,738 ticks to establish its permit, plus one lookup per task. These charges include the full compiler, encoded public design, permit, parsing, depth calculations and comparisons. The tariff assigns the qualification charge entirely to the proof arms when comparing on the restricted workload. A sensitivity giving price-only its host for free shifts each difference against it upward by 29,400 per site. Under that convention five of the seven high-price secondary gains survive.
- **Purchasing.** Adaptive incurs 96,295 extra startup ticks per site, then pays for state, logs, computation and any installations. A purchased historical decision costs 161,803 per site including allocated qualification, code and use. Creating the original two-backend experience cost 48,504,194 ticks and 302,587 observations. The full original six-arm study cost 146,874,422 ticks. Rebuilding the public trees adds 1,395,468 proxies per site to all five arms. [Detailed invoices](evidence/report.json)
- **Verification.** There were 119,680 paired task assignments. The independent checker reconstructed 239,360 eager/adaptive anchor releases using 1,449,867 target observations. It checked chronology, individual query answers, monotone lower and upper completions, choices and costs. Price-only and proof each physically executed 239,360 releases. Investigation executed 196,608 on the primary sites. Every dispatch matched the independently certified anchor for its selected backend. The verifier's counterfactual computation and replay costs are evaluator work. None of the deployment arms purchased dedicated new source observations. [Frozen choices](evidence/plan.json) · [Dispatch digests](evidence/dispatch.json)
- **Controls.** The checker rejected a forged ceiling, fabricated no-pay, altered permit, corrupted release, omitted task and missing investigation fee. Both veto paths completed a real release while imports of adaptive learning and historical evidence were denied. The locked broker rejected a program outside its permit before release. Ties, asymmetric fallbacks, unsupported prices and a counterexample to an insufficient common-minimum assumption were checked separately. [Control outcomes](evidence/controls.json)
- **Scope.** Ticks combine description bits, posted charges and operation proxies under a fixed tariff. The bounds cover a single terminal choice between the two published policies for a common exogenous future. A mechanism able to redesign a backend, change the workload or learn new actions would need its own bound. This experiment measures economic governance on a public development family. Independent-family CEI evaluation remains unrun. No new operator, experimental model calls, paid inference or general speed advantage enters the result. [CEI custody protocol](../distinction_006c/FUTURE_EVALUATION.md)

## Reproduce

From the repository root, using Python 3.12 on Linux:

```sh
python -m experiments.distinction_008a.replay
```

The replay checks the manifests, independently audits the archived deployments, rebuilds all public decisions before supplying the allocation seed to the generator, executes the arms in isolated processes, and compares every regenerated evidence byte. The protocol and theorem were committed at `89e1bf3`, the code and public decisions at `5828865`, and the single allocation at `ce72827`. There were no outcome-based revisions. The preservation inventory covers all 582 earlier files outside the two navigation pages intentionally updated from main `9567086`. [Source manifest](SOURCE.sha256) · [Evidence manifest](EVIDENCE.sha256) · [Claim ledger](claim_ledger.json)

One local full replay under CPython 3.12.14 took 41.8 seconds. Linux reported 87,592 KiB peak RSS for the largest child process. This machine-specific observation includes certification and regeneration and does not sum concurrent process memory.
