# DISTINCTION-008D · What is the cheapest way to preserve both protected decisions?

**All four optimizations together were cheapest among the 16 eligible architectures.** On the 008B fleet, this configuration added 41,734,720 security ticks. That saves 63,444,069 ticks (60.3%) against the signed 008C overlay. It still costs **38,789,306 ticks more than price-only**. Under the posted tariff, the required synchronous commits alone exceed the break-even allowance. [Itemized invoices](evidence/matrix.json) · [Conditional lower bound and equivalence proof](THEOREM.md)

| Fleet comparison | Security charge | Total ticks | Difference from price-only |
|---|---:|---:|---:|
| Original price-only | — | 70,254,235 | 0 |
| Original shared economic certificate (008B) | — | 67,308,821 | −2,945,414 |
| Original signed enforcement (008C) | 105,178,789 | 172,487,610 | +102,233,375 |
| Full checks in the larger 008D implementation, no optimization | 153,963,800 | 221,272,621 | +151,018,386 |
| Read leases, cached grants and compact receipts, dedicated journal | 42,783,296 | 110,092,117 | +39,837,882 |
| All four optimizations, occupied shared journal | **41,734,720** | **109,043,541** | **+38,789,306** |

The dedicated-journal invoice also applies if the shared-journal fleet must cover the entire reservation itself. The all-off 008D configuration measures 34 files, including the four helpers qualified after the 008C freeze, and ships the new gate and client. Its costs give the matched baseline for the four switches. The historical 008C total remains unchanged. [008C audit and qualifications](../distinction_008c/README.md)

## How much did each change save?

Each cell is the additional security cost for the same 256 sequential deployments. Every column includes a separately committed dispatch and publication. A shared journal serves a second fully occupied fleet with different keys and overlapping job numbers. Each fleet pays for its own transactions, live state and receipts. Only the fixed database reservation is split. [Design freeze](DESIGN.sha256) · [Independent bill checker](verify.py)

| Runtime measurement and grant verification | Full receipt, dedicated | Full receipt, shared | Compact receipt, dedicated | Compact receipt, shared |
|---|---:|---:|---:|---:|
| Full scans, verify grant each time | 153,963,800 | 152,915,224 | 149,671,960 | 148,623,384 |
| Full scans, reuse immutable attestation | 152,243,312 | 151,194,736 | 147,951,472 | 146,902,896 |
| Read leases, verify grant each time | 48,795,624 | 47,747,048 | 44,503,784 | 43,455,208 |
| Read leases, reuse immutable attestation | 47,075,136 | 46,026,560 | 42,783,296 | **41,734,720** |

- **Event-driven runtime measurement saved 105,168,176 ticks** in each of eight matched comparisons. On this stable fleet the gate read all 34 files at commissioning, then performed 17,408 kernel lease and pathname checks. It recomputed the manifest at each boundary. A break, replacement or restart invalidates the cached evidence. An outstanding writer or writable mapping requires direct measurement. Absence of a notification never authorizes reuse.
- **Reusable signed-grant attestations saved 1,720,488 ticks.** Eight signature verifications and 504 cache hits replaced 512 grant verifications. The protected journal binds the immutable claims to their exact signed bytes and trust namespace. The gate still checks revocation, generation, logical time, image, scope and job state inside both transactions.
- **Compact authority receipts saved 4,291,840 ticks.** The wire shrank from 144 to 71 bytes. Every transition still has its own Ed25519 signature over the complete 80-byte body. The receiver reconstructs and verifies that body against its expected job, phase, grant and result. The journal preserves the information needed to verify historical receipts after restart.
- **Sharing the journal saved 1,048,576 ticks.** Both complete tenant histories fit in one 256 KiB reservation. A cold owner loses that saving. Neither marginal commits nor signature work were transferred to the co-tenant.

The largest remaining charges for the winning fleet include receipt retention (7,853,824), client code (7,813,120), journal I/O and checks (6,580,992), signing and verification (6,438,912), and runtime measurement (6,025,262). The repeated comparison uses 008C's installed crypto, SQLite and Python platform. Prices are deterministic operation and storage proxies. The study does not price a cold installation of that entire platform or establish execution-speed gains. [All categories and meters](evidence/matrix.json)

## Which guarantees survived?

Administrative operations and both protected transitions serialize in a durable journal. A dispatch receipt admits private work. A different receipt authorizes publication of the staged result digest. Each returns only after its own commit. Applied revocation between those commits prevents publication even if the worker finishes. A historical receipt proves a past transition; presenting one does not authorize a new effect. The equivalence argument is a written induction on journal transitions under explicit trust assumptions. The tests provide finite implementation evidence. [Protocol](PROTOCOL.md) · [Proof and trust boundary](THEOREM.md)

| Executed check | Outcome |
|---|---|
| Six invalidations × three positions × two restart choices × 16 architectures | All 576 matched 008C's protected state |
| Process death immediately before or after either commit | All 64 recovered the expected state and allowed safe retry |
| Two competing requests for the same dispatch or publication | Exactly one committed in all 32 races |
| Wrong namespace, stale authority, altered delivery, missing jobs, replayed orders and receipts, changed or missing files | Required refusals on all 16 profiles |
| Real winning worker revoked after completing private work | 96 private results, zero published |
| Evidence integrity | A writable mapping invalidated runtime evidence; omitting a required transaction invalidated the invoice |

The matrix exercised actual authority, journal and receipt operations using independently verified staged worker traces. After selecting the cheapest eligible configuration, a fresh authority dispatched 256 actual workers on the primary fleet. They made 146,910 target queries and reproduced all 24,576 independently checked releases. The verifier reconstructed every canonical signed statement, checked 18,864 signatures in the matrix and 1,572 in the selected rerun, and additionally verified all 786 primary rerun signatures with the OpenSSL executable. Keys were generated fresh in memory. Public records permit verification without access to a signer. [Fault outcomes](evidence/controls.json) · [Publication and accounting controls](evidence/adversarial.json) · [Independent results](evidence/report.json)

## Why the price-only target remains out of reach here

A necessary 512 sequential durable commits at 8,448 ticks each cost **4,325,376 ticks**, already 1,379,962 above the allowance. Independently, signing and checking 512 receipts costs at least 4,194,304 ticks. The two nonoverlapping charges sum to **8,519,680 ticks**. This lower bound applies to any implementation charged these marginal prices under the same synchronous-return contract. A cheaper durability mechanism could change the comparison; its cost and its linearization, recovery and revocation semantics would need evidence. The proof gives no universal lower bound on real hardware prices. [Derivation](THEOREM.md)

The runtime comparison assumes a trusted Linux kernel and loader, protected keys and journal, a trusted logical clock, and a manager that fences live changes before they can affect in-flight work. Read-lease acceleration was qualified on owned regular files on local tmpfs. Trusted management remains necessary for a change followed by restoration between observations. Arbitrary external side effects, storage rollback and real-time revocation before an administrative order reaches the authority remain outside the contract.

A separate WolfAlibi comparison would need independently administered credentials, equivalent effective-revocation and publication boundaries, verifiable receipt reconstruction, crash and replay tests on the same fleet, and billing for adapter, authority, storage and marginal operations. No WolfAlibi service participated. Independently withheld-family CEI transfer remains untested. [Future family custody protocol](../distinction_006c/FUTURE_EVALUATION.md)

## Reproduction

From the repository root on x86-64 Linux with Python 3.12, SQLite, OpenSSL 3, and a local `/dev/shm` tmpfs supporting read leases:

```sh
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
python -m experiments.distinction_008d.replay
```

Replay checks the 699 immutable baseline files, frozen source and evidence manifests, the archived 008C comparison and the original signed matrix. It regenerates the controls and fleet with fresh keys, checks the occupied journal sizes against the charged reservations, compares exact invoices, and reruns the publication and accounting controls. Lack of support for the accelerated primary configuration fails its qualification. The deployment path still has a direct-measurement fallback. The protocol was committed at `5b7d9a6` and the operational design at `e950a55` before scoring. Two project navigation pages were updated. All earlier scientific evidence retains its bytes. [Claim ledger](claim_ledger.json) · [Preservation inventory](baseline.sha256)

A local fresh-key replay on CPython 3.12.14 with SQLite 3.53.1 took 124.51 seconds. Linux reported a 63,664 KiB peak for the parent and 63,664 KiB for its largest child; these figures do not sum concurrent memory. The two-tenant winning database occupied 167,936 bytes. The largest measured journal in the panel occupied 233,472 bytes, within the same 262,144-byte reservation. These machine measurements are separate from the tick tariff and deterministic invoice. [Local measurements](evidence/platform.json)
