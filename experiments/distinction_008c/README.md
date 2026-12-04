# DISTINCTION-008C · Signed issuance, revocation and interrupted deployment

**The protected decisions passed. The economic advantage did not survive.** On the exact 008B fleet, the signed gate committed 256 dispatches and 256 matching result receipts. It reproduced all **24,576 task results** with 146,910 observations. A valid economic certificate changed the price-only backend choice on 64 sites. Across 36 adverse event orderings, no new protected dispatch occurred after the invalidating event, and no still-pending release was published. Fully charging the additional service raised the invoice to **172,487,610 ticks**, or **102,233,375 more than price-only**. [Frozen protocol](PROTOCOL.md) · [Numerical report](evidence/report.json)

## What a recipient can verify

The economic issuer checks the original 008B proof, then signs the exact contract and proof digests, runtime measurement, generation and validity interval. A separately pinned administrator can revoke a single signed grant, retire the issuer, advance time or generation, or fence a runtime update. A transactional gate checks the certificate and the current authority journal before admitting private work. It repeats those checks before publishing a result commitment. A third key signs receipts binding the job, phase, decision, grant and result. Eight certificates served the two generations. All 786 archived signatures were independently checked with the OpenSSL command-line verifier, using public keys and reconstructed statement bodies. The signer and checker both implement standard Ed25519. The private keys are held in process memory during the offline run; the experiment makes no HSM custody claim. [Gate](gate.py) · [Independent verifier](verify.py) · [Public signed evidence](evidence/authenticated.json)

The paper claim concerns the **instant a protected transaction commits**. A delivery path may cause a refusal or delay. It cannot substitute a backend, publish an unfinished job or reverse an applied revocation under the stated trust assumptions. A valid earlier dispatch may therefore have no release. [Proof, linearization points and assumptions](THEOREM.md)

| Event position in the 36-case panel | Cases | Durable effects for the original job |
|---|---:|---|
| Before dispatch | 12 | No dispatch or release |
| Between dispatch and publication | 12 | One dispatch, no release |
| After publication | 12 | An already committed dispatch and release remain auditable |

Each position crossed six events and two journal conditions (same connection or reopened). The events were individual revocation, issuer retirement, lease expiry, epoch change, measured file drift and a managed image change followed by restoration. Every case also attempted a new job after the event. Tests checked the inclusive start and exclusive expiry, altered signatures and proof bytes, false economic arithmetic, foreign keys and roles, changed scope, replayed commands, receipt substitution and corrupted output. Selective revocation left a distinct unrevoked grant usable. [Full fault ledger](evidence/faults.json)

Four child processes terminated immediately before or after the SQLite commits for dispatch and publication. Reopening showed respectively 0, 1, 1 and 2 durable effects; valid recovery finished each test job with one dispatch and one release. Simultaneous duplicate attempts yielded one winner at each boundary. In a separate real-worker test the backend died after launch and before receiving its targets. The pending job produced no published release and no second dispatch. In another, the worker completed 96 private tasks and the authority revoked the grant before publication. None of those results was released. These 96 staged tasks and all injected faults are evaluator work outside the clean fleet invoice. [Crash tests](controls.py) · [Broker-level checks](boundaries.py)

## Price of enforcement

| Same 256 deployments | Fully charged ticks | Difference from price-only |
|---|---:|---:|
| Unchanged price-only | 70,254,235 | 0 |
| Original 008B shared proof | 67,308,821 | −2,945,414 |
| Shared proof with signed transactional enforcement | 172,487,610 | +102,233,375 |

The security overlay cost **105,178,789 ticks** against a break-even allowance of **2,945,414**. It paid for 513 scans of the preregistered image, including commissioning, at 135,027 ticks each. That charge alone was 69,268,851. The live service produced 786 signatures and verified 1,290; the posted primitive tariff added 8,503,296 ticks. The rest includes new source code, enrollment and key retirement, database reservation and journal I/O, live log retention, repeated semantic issuance, digest work, distribution, receipt handling and buffers. The model reserved a 256 KiB store and charged one journal page read and write plus transaction work at each of 779 transactions. SQLite used 110,592 bytes on the original machine. The I/O, crypto and storage tariffs are operation proxies. They are not measured market prices.

Even assigning zero ticks to signing and verification and charging just two runtime scans leaves **24,731,282 ticks of excess cost**. That sensitivity would need a stronger immutable-runtime premise. The primary tariff assumes an existing Python, SQLite and crypto platform. Shipping the measured local crypto packages once from scratch adds another **126,954,392 ticks**, increasing the total to **299,442,002**. The local package footprint is machine-specific. Run `python -m experiments.distinction_008c.cold` to price the installed provider on another machine. These results preserve the original 008B comparison and leave cheaper secure architectures open. [Itemized accounting](evidence/report.json) · [Local provider census](evidence/platform.json)

## Dependency qualification after the freeze

A clean-process import audit found four project helpers outside the inherited manifest, including the helper that launches the worker. The primary result trusts those helpers. A separately commissioned gate measures all four and its own qualification module under the write lock. A signed administrative profile binds these measurements to the three public roles and approved base image; the journal also pins the profile identity. Each of four benign helper edits left the primary measurement unchanged and caused the qualified gate to refuse dispatch. A real qualified deployment completed 96 independently checked tasks. OpenSSL verified its profile and both receipts. [Supplementary check](evidence/dependency.json) · [Qualified gate](qualified.py)

This supplementary deployment is outside the primary denominator. Applying the extra five-file scan at 779 setup, administration and decision checks would add at least 34,952,951 measurement ticks alone. It still assumes a trusted interpreter, native libraries and loader.

## Trust and integration boundary

The authority uses a trusted logical clock and one durable journal. An administrator's revocation takes effect on application. The withheld-order control demonstrates a valid dispatch before delivery and a refusal after application. An unfenced change-and-restore control demonstrates that identical endpoint measurements cannot detect every intermediate change. The theorem assumes trusted code loading, cooperation of the runtime manager, protected keys, and storage that cannot be restored to an earlier authority state. An admitted worker can continue private work after revocation. Its next protected publication must refuse. Hardware attestation, guaranteed network availability, real-time expiry and exactly-once external actuation remain untested.

A future WolfAlibi adapter could pass the current authority decision into the same two broker boundaries and return receipts binding the decision to the grant, job, phase and output digest. Such an adapter would need independent agreement on namespace and key roles, canonical bytes, effective revocation time, idempotency and receipt verification. No WolfAlibi API, key or deployment participated in this experiment. Independent-family CEI transfer also remains untested. [Custody requirements](../distinction_006c/FUTURE_EVALUATION.md)

## Reproduction

From the repository root on x86-64 Linux with Python 3.12, SQLite support and OpenSSL 3:

```sh
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
python -m experiments.distinction_008c.replay
```

The replay checks all manifests, recomputes the 008B reference invoice, validates every original signature, runs a separate fleet with three new in-memory keys, and compares the logical outcomes, exact costs, task transcript bytes and fault ledger. Fresh signatures deliberately differ. No private key is saved. The protocol was committed at `9a04454` and the operational code and numerical tariff at `62e1daa` before any scored signing run. The original 671 files outside the two navigation pages retain their bytes. This is one development-family audit on an existing allocation; there were zero experimental model calls, paid inference calls or independently withheld families. [Design freeze](DESIGN.sha256) · [Preservation inventory](baseline.sha256) · [Claim ledger](claim_ledger.json)

One local complete replay under CPython 3.12.14 took 34.32 seconds. Linux reported 67,580 KiB peak RSS for the largest child process. This includes independent verification and fault testing. Concurrent process memory is not summed.
