# Using the numerical tools in a separate custody process

The 009B custody packet defines independent allocation, trusted timestamps, isolation and release. This directory provides numerical components for its finite layout interface. The two public development generators in the replay are ineligible as final families. No hidden family material or trust roots are included. [Custody contract](../distinction_009b/CUSTODY.md)

## Before opening

Keep compute roles separate. The frozen investigator sees only its source observations and the allowed public graph input, as specified by the applicable design. Run the uncertainty auditor on the evaluator side after prediction freeze. It receives exactly `{"observations":[[word,bit],...],"graph":{"n":N,"edges":[[colour,from,to],...]}}`. The source validator enforces the 341 shortlex words through length four, exact integer bits, and the input graph limits. The auditor returns a conditional certificate, an ambiguity certificate, a bounded source exclusion or verifier exhaustion. Its budget is per graph in charged operation units. The source space is independently bounded at 104,085 layouts. This interface accepts zero target labels.

The optional source-side receipt is a new versioned component. To test investigator-originated diagnosis in a future study, bind DIAGNOSIS.sha256 and the complete design, cost rules and comparators into the external reservation **before allocation**. Stage `diagnosis.py` beside the exact 009B `layout/learner.py` and use a fresh isolated process:

```sh
python -E -s -S -B diagnosis.py < source-observations.json > source-events.jsonl
```

The first record contains the source digest and the investigator's own observed count contradiction or its no-witness disposition. The second contains the fit or failure and whether to install. Freeze those records before target exposure. An auditor-derived pair can verify inputs but cannot retrospectively supply an investigator diagnosis. [Versioned receipt instructions](DIAGNOSIS.md) · [Public source event replay](evidence/source-receipts.json)

## Ordered documents

All JSON digests bind the exact file bytes, including the final newline. Obtain allocation and submission hashes independently from authenticated, timestamped custody records. The replay uses canonical sorted compact JSON with a trailing newline for objects it writes. A future custodian can choose any equivalent JSON encoding if the trusted commitments bind those exact bytes. Numerical tools reject duplicate keys.

1. The **allocation** uses version `layout-score/1`, SHA-256 of the original 009B PACKET.sha256 and the digest of the independently precommitted label-free policy or its complete manifest. Reserve experiment-specific additions, source-free policy dependencies, resources, ordered families, source-to-target association and incompatible dispositions in the external custody record. Each task has a unique id, opaque family and block IDs, compatible flag, vertex count (null when incompatible), graph SHA-256 and source-observations SHA-256. Precommit incompatible tasks explicitly. Every allocated family must be represented; an empty family requires separate disposition in the external review.
2. The **submissions** bind the allocation digest and list the same task IDs in the same order. Each contains exactly 27 arms: learned, identity, matched00 through matched23 and label_free. A prediction is `{"status":"predicted","matrix":[row_bits,...]}`. Width and height equal the allocated vertex count. Other dispositions are failed, resource_exhausted or preallocated incompatible. Numerical reports retain these as zero exact successes in the full denominator. The original design uses identity for disabled learned and matched memories. Archive the actual frozen files and independently verified failure and cost receipts.
3. The **opening** binds both earlier digests, repeats the same task IDs in order and supplies one full truth matrix or null for a preallocated incompatible task. Independently check the truth using the custodian's registered implementation and its family-specific semantic evidence. Family identifiers, a correct digest or a claimed matrix alone cannot establish either provenance or fidelity.

The origin checker reads public objects from files named `<sha256>.json` in a separate directory. It reconstructs the frozen first fit, applies the collision installation rule and checks every learned, identity and matched prediction against independent graph semantics. It preserves verifier cutoffs and flags reported runtime failures for external receipt review. The independently committed label-free baseline must be replayed separately. The numerical scorer computes per-family exact fractions over all tasks, averages the 24 matched arms with multiplicity, and equally weights the family-level paired differences. A minimum count or a positive numerical effect cannot set a qualification status. External reviewers must check costs, source semantics, leakage, policies, timing and custody.

```sh
python -m experiments.distinction_009c.origins allocation.json submissions.json public-packets \
  --allocation-sha256 "$ALLOCATION_SHA256" --submission-sha256 "$SUBMISSION_SHA256"
python -m experiments.distinction_009c.score allocation.json submissions.json opening.json \
  --allocation-sha256 "$ALLOCATION_SHA256" --submission-sha256 "$SUBMISSION_SHA256"
```

The committed public documents are worked examples for arithmetic and archival reproduction. A separate control with unequal family sizes verifies that one success in a one-task family and zero in a two-task family contribute a family-weighted 1/2, including allocated incompatibility and exhaustion. The final independently withheld-family endpoint remains unassessed.
