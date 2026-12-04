# Independent-family evaluation / 1 · not run

**Current disposition.** The operator confirmed that no independently verified external custody record is available. There are zero independent test families and no measured final effect. No hidden family material is needed to reproduce the public development work.

The external custodian must be independent of the design team and have control over the unseen families and reserved answers. Freeze vocabulary, source histories, memory selection, search, query and tie policies, score, costs and this qualification protocol first. The sole permitted primary analysis is the learned-minus-four-matched-control difference specified in [PROTOCOL.md](PROTOCOL.md). A family invented, viewed or screened by the designers cannot be enrolled. Changing the implementation after disclosure requires a new protocol and entirely new independently held-out families.

## Required order and public audit trail

Use the formats, provenance records, signatures and machine separation in [the custody packet](CUSTODIAN.md). For a qualifying future run, use the timestamped entry point below. The unsigned-time transport rehearsal in that packet yields only an interface test. The independent custodian and reviewer must obtain their trust roots outside the data bundle. The custodian signing key and timestamp authority must be independently governed. Keep both private keys away from the investigator.

| Before moving to the next stage | Required evidence |
|---|---|
| Freeze design | Obtain a trusted RFC 3161 timestamp response `design.tsr` over the exact bytes of `QUALIFICATION.sha256`. This manifest binds the frozen investigator, vocabulary, complete dispatch policy and verification procedure through `DESIGN.sha256`. Publish the manifest, token and immutable revision. |
| Allocate and commit the hidden cohort | Bind the whole ordered allocation, salted opening, family realization evidence, query packet digest and access/sampling records in the custodian-signed reservation. Also include `qualification_sha256` and `design_token_sha256` (raw file hashes). Obtain `reservation.tsr` on the exact reservation bytes. Publish the commitment and auditable receipt **before** releasing even the allowed observations. Publish no family definitions, task examples, seeds or labels during development. |
| Submit | Only the broker receives the permitted observations after the prior records have been verified. Each investigator runs in isolation with its assigned frozen dictionary. Publish the canonical submission digest and obtain `submissions.tsr` over the exact frozen submissions. Keep the opening inaccessible. |
| Release | The custodian signs the release receipt including `reservation_token_sha256` and `submission_token_sha256`. Obtain `release.tsr` over the exact release bytes and independently publish the receipt and timestamp before opening. The evaluator then opens the cohort, recomputes the commitments, verifies numerical predictions and scores the privileged oracle. Review access logs, world fidelity and the actual independence of the families separately. |

Custodian timestamp requests can be generated offline with `openssl ts -query -data FILE -sha256 -cert -out REQUEST.tsq`. Have the independently trusted timestamp provider return a standard DER time-stamp response for each request; only its cryptographic imprint needs to leave custody. Keep the tokens, certificate chain, evidence of contemporaneous publication and verification material for independent replay. Doc references in a self-signed record and local file or Git dates cannot replace this evidence. The development tests generate ephemeral local keys solely for exercising rejection paths.

From the repository root on the respective machines:

```sh
python -m experiments.distinction_006c.timed submit "$RUN" \
  --trusted-signers "$TRUSTED_SIGNERS" --tsa-ca "$TSA_CA"
# After the signed and timestamped pre-opening receipt is publicly recorded
python -m experiments.distinction_006c.timed score "$RUN" \
  --trusted-signers "$TRUSTED_SIGNERS" --tsa-ca "$TSA_CA"
```

Use immutable input snapshots and document the digest of every artifact. Publish all allocated families' dispositions, paired outcomes and costs, including incompatibility, exhaustion, contamination or null effects. The scorer verifies timestamp signatures, bound bytes, chronology, submissions, truth vectors and certificates for the interface. Independent reviewers must still establish who had access when, authenticate the custody and timestamp authorities, audit release chronology, and verify the family-to-interface realizations. If this evidence is unavailable, leave the final endpoint unassessed.
