# DISTINCTION-008E · Independently authorizing dispatch and publication

**Two authority implementations reproduced the same 24,576 certified task results on the same 256-site fleet.** One used the dedicated VCE 008D gate. The other used a new VCE deployment profile over WolfAlibi’s sector admission routine and atomic signed-head journal. Each had its own keys, journal, grant checks, protected transitions and verifiable receipts. During the fresh WolfAlibi replay, both VCE gates’ decision methods were disabled. [Protected effects and verification](evidence/report.json) · [Responsibility and trust boundary](ASSURANCE.md)

The unchanged WolfAlibi action gate authorized a laboratory counter increment, rejected both VCE action names, enforced revocation on a pending operation and recovered its original signed counter receipt after restart. Supporting VCE required defining job identity, generation, runtime scope, pending dispatch and result-digest publication in the new profile. The published upstream counter fixture uses synthetic attestation. No TPM evidence or production WolfAlibi service participated. [Native control](evidence/native.json) · [Pinned counter contract](https://github.com/Bropdrop/WolfAlibi/blob/a951e1dc248111c73f83149759c3960d6ac9521f/docs/authority-gate-assurance/CONTRACT.md)

## What survived revocation and interruption?

| Executed check | Result per implementation |
|---|---|
| Authorized fleet | 256 dispatches, 256 publications, 146,910 target observations and 24,576 independently checked task results |
| Six invalidations at three positions, with and without reopening | All 36 histories preserved the expected number of effects |
| Administrative revocation competing with publication | Publication committed when it held the transaction first. Publication was denied when revocation committed first. |
| Process death immediately before or after dispatch or publication commit | All four reopenings recovered the exact committed prefix. A retry could complete missing work and could not duplicate either effect. |
| Process death immediately before or after the revocation commit | The pending job could publish after the uncommitted revocation. The committed revocation survived restart and blocked publication. |
| Duplicate dispatch or publication on separate connections | Exactly one caller committed in each race |
| Worker finished before revocation | 96 correct private results, zero published |

The checker reconstructed every grant, administrative order, dispatch and publication against independent expected fields. It checked 786 public signatures per arm, the full terminal WolfAlibi checkpoint and every worker result against the historical seed. It rejected an altered output digest, missing phase, altered signed head and underpriced checkpoint. A missing retained head refused reopening. The original unmodified finance target has a different crash boundary. In its upstream test, death after SQL commit but before the separate checkpoint preserved historical evidence and blocked automatic reopening. The selected history primitive commits both stores together. [Lifecycle records](evidence/controls.json) · [Evidence falsifications](evidence/rejections.json) · [Native crash controls](evidence/native.json)

## How much did each implementation cost?

The primary comparison uses one complete occupied fleet and dedicated storage for both authorities. Both use the same installed crypto, Python, SQLite and Linux platform and the same 67,308,821-tick underlying 008B fleet. All 256 workers were actually launched in each arm. [Protocol](PROTOCOL.md) · [Itemized invoices](evidence/report.json)

| Deterministic tariff, fleet ticks | VCE 008D dedicated | WolfAlibi deployment profile |
|---|---:|---:|
| Added authority, code, verification, storage and distribution | 42,783,296 | 2,649,024,180 |
| Complete protected fleet | **110,092,117** | **2,716,333,001** |
| Excess over price-only at 70,254,235 | 39,837,882 | 2,646,078,766 |

Most of the difference came from operations the implementation actually performed. The Wolf profile scanned its 70-file image 1,025 times for 1,068,587,100 ticks. Its 1,557 native state hashes processed 125,825,894 serialized bytes. Under the posted byte and SHA prices, checkpoint serialization cost 1,258,258,940 ticks and hashing another 251,715,238. The VCE configuration used kernel read leases for its stable 34-file image. The original occupied two-tenant 008D charge of 41,734,720 ticks remains a separate comparison. [Runtime and checkpoint meters](evidence/wolf-meters.json) · [008D comparison](../distinction_008d/README.md)

The profile's invoice includes the complete additional source closure, distribution of its broker and worker, key setup, proof validation, signed traffic and parsing, signature work, grant and receipt retention, local state, dual journal/head reservations, two-store application of the durability tariff, state serialization and hash work. The verifier reconstructs the byte counts from the enrolled policy and successive journal rows. The freeze fixes these accounting conventions, including 10 ticks per serialized checkpoint byte and a full 8,448-tick transaction charge per participating store. The application platform is already installed. Actual interpreter operations, kernel scheduling, page-cache hits, database page allocation and physical device service time have no separate tick price. Hardware observations below give a second view of the same code. [Frozen tariff](tariff.py) · [Independent reconstruction](verify.py)

## Actual storage, latency and resources

Two untraced runs per arm used fresh process trees in VCE–Wolf, then Wolf–VCE order. Wall and CPU entries cover the whole program, including enrollment, workers, retirement and public evidence packaging. The latency timer spans the call from gate entry through durable return. It excludes private worker execution and the receiver's subsequent signature verification. Percentiles pool 512 observations per phase per arm. Another full run under `strace -f` counted positioned reads, positioned writes and synchronization calls across the process tree. Tracing time is excluded from the latency table. [Machine observations](evidence/platform.json) · [Measurement driver](measure.py)

| Local machine observation | VCE 008D dedicated | WolfAlibi deployment profile |
|---|---:|---:|
| Whole fleet wall time, seconds | 18.32, 18.85 | 25.14, 25.83 |
| Process-tree CPU time, seconds | 17.36, 17.66 | 22.21, 22.77 |
| Largest process RSS observed, KiB | 47,368 | 48,844 |
| Dispatch latency p50 / p95, ms | 2.155 / 3.886 | 11.716 / 15.159 |
| Publication latency p50 / p95, ms | 2.784 / 4.712 | 12.614 / 16.358 |
| Retained authority database bytes | 98,304 | 192,512 + 8,192 |
| Successful `fsync` calls | 3,116 | 8,573 |
| Positioned read calls / bytes returned | 2,585 / 452,400 | 26,680 / 88,615,180 |
| Positioned write calls / bytes returned | 8,466 / 14,618,700 | 28,117 / 33,168,107 |

Linux reported 20,586,496–20,676,608 write bytes for the VCE deployment interval and 48,144,384–48,259,072 for Wolf. Both reported zero device-read bytes on this warm host. These runs used overlayfs, SQLite 3.53.1, CPython 3.12.14 and a local tmpfs for the copied worker image. Filesystem requests may be cached or coalesced below the kernel interface. RSS is a process high-water mark. The machine was shared, caches were not flushed and two repetitions provide descriptive measurements. No cross-hardware speed or cost ordering is established.

**Measurement correction.** A preliminary shell-launched series left the final VCE process with 86.53 seconds of cumulative child CPU over 20.06 seconds of wall time. The shell's final exec could inherit accounting from earlier children. That series is preserved and excluded from the table. A dedicated supervisor launched and reaped every measured process independently with `wait4`. Both series had identical deterministic meters. [Preliminary observations](evidence/preliminary-platform.json)

## Reproduction

Use x86-64 Linux as a non-root user with local tmpfs leases, SQLite, Python 3.12 and OpenSSL 3. From the repository root:

```sh
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
bash experiments/distinction_008e/reproduce.sh
```

The script fetches the two pinned public WolfAlibi revisions to a temporary directory. All experiments then run locally. For offline replay, pass existing clean checkouts in sector, action order. To repeat both accounting views, use the same pinned sector checkout for the separate machine panel:

```sh
bash experiments/distinction_008e/reproduce.sh /path/to/WolfAlibi-sector /path/to/WolfAlibi-action
PYTHONPATH=/path/to/WolfAlibi-sector python -m experiments.distinction_008e.measure /tmp/008e-fleet-measurements
python -m experiments.distinction_008e.physical /tmp/008e-fleet-measurements/platform.json
```

A local end-to-end evidence replay including the independent checker and fault tests took 75.29 seconds, with a 60,536 KiB maximum child-process RSS. This is an offline verification cost in addition to the deployment measurements. Independent replay checks both fresh fleets, archive signatures, task traces, prices and fault outcomes. Machine timings vary and remain separate. CI repeats the two untraced runs and traced storage census on its own host. The VCE protocol and design were frozen in commits `83c566c` and `f8d72e6`. No files were changed in WolfAlibi. VCE retained the original bytes of all 724 files outside its two navigation pages. [Preservation inventory](baseline.sha256) · [Claim ledger](claim_ledger.json)

Neither independently withheld-family transfer nor genuine autonomous concept invention was tested. A separate research handoff specifies evidence for construction, operator origin, matched-memory value and independent custody. [CEI research handoff](CEI_HANDOFF.md)
