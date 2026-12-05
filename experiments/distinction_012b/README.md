# DISTINCTION-012B · Governed evolution of the concept-discovery procedure

A deterministic investigator evolved both a task solver and the procedure that proposes its next edit. It retained a branching archive of candidates and certified their program identities before using them. On the four 012A development devices, **eight admitted children differed because their parent had changed its proposal generator**. The more flexible generator did **not** win the reserved comparison. [Protocol](PROTOCOL.md) · [HyperAgents sources and attribution](SOURCES.md)

## What changed?

On device 0, an archived node with no task rules acquired the instruction to prioritize longer identities. Its next task edit then installed the learned equation **132 → 03**. At that very same node the original generator would have installed **00 → empty**. The altered instruction changes which concepts a descendant acquires. The effects of each equation on all six starting states were checked. Substitution inside any word preserves the output and a decreasing orientation preserves the earliest shortest solution. [Parent 8, child 9 and all counterfactuals](evidence/evolve.json) · [Congruence and completeness proof](../distinction_012a/THEOREM.md)

## Did modifying the generator help?

The archive, fixed-generator and latest-parent-only policies saw the same validation tasks, per-device attempt limit and permissible task edits. The fixed-generator arm could exhaust its smaller set of edits early. An independent checker replayed all choices from the frozen source, reconstructed every candidate's fitness, exhaustively identified every shortest solution, and verified the final programs' execution. Each arm solved **96/112** reserved requests and certified a length-six exclusion on the other **16/112**.

| Policy | Attempted edits | Admitted children | Children changed by meta edit | Validation search work | Reserved search work |
|---|---:|---:|---:|---:|---:|
| Unchanged search, no evolution | 0 | 0 | 0 | 0 | 657,705 |
| Branching archive, mutable generator | 128 | 79 | 8 | 4,501,752 | 636,824 |
| Branching archive, fixed generator | 82 | 37 | 0 | 1,989,955 | **635,270** |
| Latest parent, mutable generator | 105 | 33 | 0 | 1,983,891 | 636,824 |

The primary archive saved 20,881 units in subsequent search relative to the initial solver. The fixed generator saved **1,554 more** and used less than half the validation search work. All four primary champions retained the original generator. The single reserved batch could not repay validation work. Search units count candidate state updates, index checks, retained profiles, filter lookups and goal tests. The archive also charged 13,413 proof/compilation units during validation, versus 10,743 fixed and 10,533 latest-only. These are development measurements, not full monetary or hardware costs. No general benefit from editable meta policies follows. [Per-device outcomes](evidence/assess.json) · [Ledger and scope](claim_ledger.json)

## What could the evolving program authorize?

The mutable language can propose an edit. A separately controlled service holds the effect sink. A governor signature authorizes bounded evolution and separate assessment. Publication also requires an auditor signature on the exact assessed checkpoint. Revocation, stale approvals, bad proofs, unsupported edits and changed scopes fail closed. In the offline pilot three of four primary policies earned publication; device 2 tied the original cost and was refused. The service committed 84 scoped dispatch results from the three published policies. All four stages have an archived cryptographic receipt. [Signed development receipts](evidence/development-signatures.json) · [Controls](evidence/controls.json)

The successful path submitted five authorization signatures across four transactions. After independent local verification, both development roles separately countersigned the terminal head and all four result digests. [Terminal acknowledgement](evidence/development-acknowledgement.json)

On that path the service performed twelve signature verifications including historical receipts. The ledger reports exact payload and envelope-bundle bytes, source cells and validation/reserved goal disclosures, and a separate local host measurement. The same frozen payloads were produced under fresh fixture keys. Cryptographic signatures and public keys differ across such replays. Administrative independence, production deployment and independently withheld-family CEI evaluation are **NOT_RUN**. The public-only package and external enrollment procedure are ready for a genuinely independent operator. [Authority assumptions and operator handoff](GOVERNANCE.md)

## Reproduce

From repository root with Python 3.11+ and an OpenSSL CLI supporting Ed25519:

```sh
python -m experiments.distinction_012b.replay
python -m experiments.distinction_012b.stage /tmp/vce-012b-runtime
```

The replay verifies the original signatures and protected values, regenerates the entire finite experiment, exercises failure cases, and verifies archived source bytes. It uses no language model, third-party agent framework or paid inference. No upstream HyperAgents code was executed. The task and meta languages, action devices, search limits and cost criterion are supplied. [Independent numerical checker](checker.py) · [Preservation inventory](preservation.json)
