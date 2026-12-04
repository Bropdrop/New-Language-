# External family handoff

The designer needs only a **nonspoiling custody or commitment reference**. Keep family identities, definitions, examples, seeds, observations and labels with the independent custodian. Run this packet outside the design workspace for an acceptance study.

1. Independently establish trust in the custodian and its signing key. Record who authored, chose and could see each family; document exclusion from vocabulary, search, evaluation and memory-selection design. Publish the immutable design revision and SHA-256 of DESIGN.sha256 before allocation. Register the objective sampling rule, cohort, handling of unsupported families and prior exposure. Reusing public grid or tree tasks under a new name fails the provenance requirement.
2. Use the frozen four-bit interface only if the committed cohort admits it. The four lanes must have a fixed, task-independent meaning within a family, defined from raw permitted inputs. The adapter must be label-free. Document this mapping, how to realize the sixteen input patterns, and why truth on them certifies the intended prediction in the actual world. An encoder that computes the answer or selects features with target labels invalidates the trial. Keep all allocated families in the disposition record if qualification fails.
3. On the evaluator side construct the files below. Publish a signed reservation with salted commitment before any observation release. Record its publication using an independently verifiable chronology. Store the opening, dossiers, private worlds and all reserved evaluations outside the investigator environment.
4. On a clean broker machine check the immutable source hashes and the reservation against an independently trusted signers file. Run the frozen investigator on the public packet. Pin and publish the digest of its complete submissions before accessing reserved answers. The investigator process receives a single arm's precompiled policy and eight-bit observations, with no family names, oracle choices, outcomes of other arms or evaluator code. For acceptance deploy it under an unprivileged OS identity with only those inputs mounted, network denied, and no shared writable state between arms. Record actual isolation and access logs. Python isolated mode alone cannot enforce these restrictions.
5. The custodian verifies the published submission digest and chronology and signs the release receipt. Only then make the opening and realization dossiers available to the evaluator. Score once, preserve every family, and independently examine the dossier artifacts, permissions and timestamps. Signing can authenticate an assertion; it cannot establish that the assertion about past design access was true.

## Files and commands

All semantic digests use SHA-256 of compact UTF-8 JSON with sorted keys, a trailing newline and standard Python json.dumps escaping (wire.encoded). SSH signatures authenticate the actual file bytes. The externally trusted allowed-signers file has the principal `vce-family-custodian` and the previously authenticated public key, kept outside the submitted data directory. There is no repository-owned final signing key.

- `observations.json` is a list of families, each containing one unsigned byte per task. Bit j holds the answer at the j-th even-parity pattern in ascending order. The same ordered allocation is used across arms.
- `opening.json` contains `salt` (32 independently random secret bytes in lowercase hex) and `families`, each an object with `id` (opaque 64-character lowercase hex) and `tables` (one 16-bit answer vector per task, bit i for input i). Keep the nonce secret until opening.
- `realizations/ID.json` contains `id`, `tables_sha256` (canonical digest of that family's table list), and immutable references in `world_specification`, `independent_replay`, `fidelity_certificate`, and `exposure_review`. Reviewers must be able to retrieve/check the artifacts independently. Bind the raw dossier file bytes by SHA-256. The scorer tests hashes and presence of references; it does not fetch or execute external world implementations.
- `reservation.json` has integer `version` 1, an opaque 32-byte hex `run_id`, `design_sha256` (raw DESIGN.sha256 file hash), `opening_sha256`, `packet_sha256`, and the ordered `families` with `id`, integer `tasks`, and `realization_sha256`. Include `custodian`, `provenance_record`, `freeze_publication_record`, `access_record`, and `sampling_record`. In `attestations` expressly attest each of the seven fields in [custody.py](custody.py) after checking the underlying evidence. An incompatible cohort stays unassessed.
- `release.json` has `stage` equal to `submissions_frozen_before_opening`, `reservation_sha256`, `submission_sha256`, and a `freeze_publication_record` referencing the independently recorded submission freeze.

From the repository root, use these commands on the indicated sides. The external signers path must come from the reviewer's trust configuration. Never take it from the data bundle.

```sh
# Custodian, before publishing even the eight observed labels
ssh-keygen -Y sign -f "$CUSTODIAN_KEY" -n vce-006c-v1 "$RUN/reservation.json"

# Broker with the reservation, its .sig, and observations only
python -m experiments.distinction_006c.run external submit "$RUN" --trusted-signers "$TRUSTED_SIGNERS"

# Custodian, after independently recording the submitted digest and before opening
ssh-keygen -Y sign -f "$CUSTODIAN_KEY" -n vce-006c-v1 "$RUN/release.json"

# Evaluator with the opening, signed receipt and dossiers
python -m experiments.distinction_006c.run external score "$RUN" --trusted-signers "$TRUSTED_SIGNERS"
```

The scorer writes `interface_score.json` separately from investigator output. Never use that file to revise the submitted checkpoint. The reported oracle uses reserved information and exists only in the evaluator. Keep the external provenance verdict separate from numerical replay. The development rehearsal and synthetic custody tests have zero independent-family credit.
