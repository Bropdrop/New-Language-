# DISTINCTION-008B · Amortized proof-carrying deployment

**Sharing the proof paid for itself on the preregistered 256-deployment fleet.** Price-only cost **70,254,235 ticks**. The shared-certificate service cost **67,308,821**, saving **2,945,414 ticks (4.19%)** after generation, verification, distribution, storage and invalidation. Regenerating and verifying the same proof at each deployment cost **73,049,998**, a loss of **2,795,763** against price-only. Sharing first took the lead at site 26, briefly lost it, and stayed ahead from site 30 through 256. [Protocol](PROTOCOL.md) · [All prefix invoices](evidence/report.json)

![Cumulative cost against price-only for reuse and reissuance over 256 sites. Reuse finishes 2.95 million ticks cheaper and reissuance 2.80 million more expensive.](costs.svg)

## What the certificate buys

A site chooses between the existing eager and adaptive query policies for 96 tasks. Both must certify the complete four-input monotone rule. Each version binds the allowed programs, volume, horizon, posted price, broker mode and measured runtime image. On restricted support, the proof carries the nine tree depths for every allowed program. The issuing authority checks these depths against the public trees and verifies that all programs have exactly the same minimizing trees. The two policies then make the same query and installation choices. Adaptive incurs exactly **99,000 extra ticks** on every allowed future. On general support the 008A bound leaves the purchase open at both tested prices. [Proof and validity conditions](THEOREM.md) · [Executable admission check](authority.py)

A registry publishes a digest of the checked proof and the live contract. The receiver checks both bindings before choosing a backend or receiving its tasks. The broker enforces support on every task. Four contracts cross general and restricted workloads with ordinary and high installation prices. Each occurs 64 times. At the halfway point the registry retires its four entries and the broker changes generation, removing one of the seven restricted programs. The service issues four replacement proofs and retires them at shutdown. There were **8 issuances, 248 cache hits and 256 client checks**. Every proof was used on 32 deployments. [Frozen packets and order](evidence/schedule.json) · [Receiver](edge.py)

The restricted, high-price contract accounts for all 6,336,000 ticks of gross savings. On its 64 sites, price-only would start adaptive and a valid certificate permits eager. On the other 192 sites the two choices agree. For this roster and fixed tariff, the gross difference follows for every admitted future. The fresh tasks test the executable broker, economics and release guarantees. They do not estimate how often such contracts occur in another fleet.

## Where the money went

| Charge in ticks across the fleet | Shared | Reissue at every site |
|---|---:|---:|
| Selected backends, common host, broker and price rule | 63,918,235 | 63,918,235 |
| Fleet software, evidence, measured image and initial storage | 289,523 | 289,523 |
| Generation, semantic verification and publication | 168,938 | 5,406,016 |
| Version changes, registry storage, retention and invalidation | 270,429 | 774,528 |
| Distribution of proofs and current contract/digest replies | 272,896 | 272,896 |
| Client code, lookup, buffers, verification and decisions | 2,388,800 | 2,388,800 |
| **Total** | **67,308,821** | **73,049,998** |

The shared arm spent **3,390,586 ticks** on the certificate lifecycle. Returning clients still paid for the entire receiver, two hashes, service lookup, temporary storage and delivery. The registry sent 34,112 bytes of proof and binding data over local binary pipes. Revocation cleared the live registry and every deployment fetched a current binding. The tariff additionally charged a 576-tick notification allowance and byte retirement work on all eight invalidations, including terminal retirement. Prefix invoices also include the cost of closing the registry at that prefix. Cold reconstruction of the common tree bank adds 1,395,468 ticks per site to each arm. [Tariff implementation](accounts.py) · [Disaggregated invoices](evidence/report.json)

Price-only and shared physically executed 24,576 releases each on identical assignments. Each used 146,910 target observations. An independent checker reconstructed the program assignments, completion bounds, chronological backend decisions, installations and both invoices. The uncached control physically issued, checked, delivered to its decision function and retired all 256 proofs. Its selected backend matched the shared arm on every site, so it uses those certified execution invoices. There were zero new source observations, experimental model calls or paid inference calls. [Paired traces](evidence/sessions.json.gz) · [Independent verifier](verify.py)

## When sharing loses

| Deployments per version | Certificates issued | Shared minus price-only in ticks |
|---:|---:|---:|
| 1 | 256 | +2,860,787 |
| 4 | 256 | +2,905,619 |
| 16 | 64 | −1,624,213 |
| 64 | 16 | −2,756,671 |
| 128 (primary) | 8 | −2,945,414 |

The first four rows are counterfactual lifecycle prices on the same roster. A four-site version sees each contract just once and pays to retain the entries until rotation. Requiring full image remeasurement on every site also reverses the primary result, to **22,467,121 ticks more than price-only**. Holding the other tariffs fixed, distribution breaks even at 94.35 ticks per byte, versus the posted eight. An ordinary-price-only fleet has zero gross benefit from this decision and positive proof costs. [Sensitivity records](evidence/report.json)

The trusted broker and registry supply the current descriptor and digest over local control-plane IPC. The deployment assumes an immutable measured image and an atomic contract for each site. A digest by itself cannot establish authority or freshness. Production authentication, a compromised registry, network outages and mid-deployment changes fall outside the economic claim. The frozen client falls back to price-only for an invalid binding in a complete frame. Its byte-stream host assumes delivery of the announced width. The independent controls rejected stale versions, changed prices, support or image, false economic bounds, genuine depths with conflicting minimizers, omitted invalidation fees, forged releases and an out-of-scope program. A real receiver completed 96 tasks with derivation and optional learner imports disabled. [Adversarial results](evidence/controls.json)

### Physical fallback on incomplete deliveries

Final review found that the original pipe receiver can wait for missing bytes or consume excess bytes as part of the target message. Its primary measurements used complete frames. A separate sender now converts an explicit registry miss or a wrong-length datagram into a complete invalid frame. An unresponsive registry still requires an external deadline. The broker and current reply must remain trusted.

The post-freeze audit used this sender for all 256 deployments on the same allocation and reproduced every primary backend transcript. Five fault injections exercised an empty delivery, a truncated proof, a short reply, the larger previous-version certificate, and a foreign same-width reply. Each worker fell back to price-only and certified all 96 tasks. Charging the full 418-byte sender at every deployment, separate code registration, parsing, checks and a worst-case replacement buffer adds **1,309,794 ticks**. The resulting invoice is **68,618,615**, still **1,635,620 below price-only**. The primary evidence and denominator retain their original values. [Transport adapter](transport.py) · [Post-freeze evidence](evidence/transport.json)

## Reproduce

Run from the repository root on Linux with Python 3.12.

```sh
python -m experiments.distinction_008b.replay
```

The replay verifies the manifests, rebuilds the public proofs before reading the allocation seed, executes both primary arms, checks the uncached service, replays the independent audit and compares deterministic evidence bytes. The protocol was committed at `d0eba02`, the implementation, verifier, certificates and schedule at `a52920c`, and the allocation at `5d87b0d`. The 638-file inventory preserves all prior files outside the two updated navigation pages. [Preservation inventory](baseline.sha256) · [Claim ledger](claim_ledger.json)

One local primary replay on CPython 3.12.14 took 38.02 seconds before the additional transport audit. Linux reported 43,924 KiB peak RSS for the largest child process. This includes evidence regeneration and auditing. Concurrent process memory was measured separately by the kernel for each process.

This result concerns economic governance on one public development family and a deliberately balanced workload. Independent CEI transfer still requires families excluded from vocabulary, policy and evaluation design, a frozen investigator and an independently auditable custody record. Zero such families were tested here. [Independent evaluation protocol](../distinction_006c/FUTURE_EVALUATION.md)
