# DISTINCTION-009C · Can word evidence determine a graph prediction?

**Two legal 009B layouts agree on every finite word and disagree on the same three-vertex graph.** Even unlimited word observations cannot guarantee the correct graph prediction when either layout could govern the target. This audit supplies an executable certificate of that ambiguity and identifies the assumption behind the successful 009B transfers. [Theorem and proof](THEOREM.md)

## A concrete obstruction

Both layouts start at opposite ends of the word and accept if their two positions meet. The first can move forward on a 0 at the left while moving backward on a 1 at the right. The second also permits the reverse of that move. On a word, both accept exactly k zeroes followed by k ones, including the empty word. The observed labels on `01` and `10` are 1 and 0 despite equal symbol counts. Thus both repair a genuine insufficiency on the source.

Now take vertices 0, 1 and 2 with a colour-1 edge from 0 to 1 and a colour-0 edge from 1 to 2. When asked about anchors **(2,0)**, the first layout cannot move. The second reaches (1,1) using its reverse move and accepts. An investigator seeing only word labels has optimal expected whole-matrix accuracy **1/2** for the two equally likely worlds. One bit at (2,0) distinguishes them if those are the only two possible worlds.

The actual 341 source observations admit **94 of the 104,085 layouts** and **four distinct whole matrices** on this graph. Direct forward search and a bit-parallel census recovered the same 94 definitions. The two exhibited programs were also executed on all **21,845** words through length seven. Their agreement at every length follows from the proof. The three alternatives to the identity each add a different single bit. In the worst case, a diagnostic with access to graph-bit observations needs **three bits**, and the checked decision tree attains that bound. Zero target bits were purchased. This is an author-supplied counterexample and a checker result. [Definitions, work and tree](evidence/counterexample.json)

## What the previous graph transfers relied on

For a given graph, the auditor compares the matrices of the complete set of programs consistent with the word labels. One matrix allows a conditional certificate **if the same program governs source and target**. A pair of disagreeing matrices proves ambiguity. A cutoff before either certificate is unresolved.

| Public 009B condition | Unique conditional matrices | Predicted matrix equals opened truth |
|---|---:|---:|
| Source matching preserved | 24/24 | 24/24 |
| Matching redrawn | 24/24 | 2/24 |

The two compatible layouts within each source block agreed on every allocated graph. Their common prediction was wrong on 22 redrawn matchings. A test of agreement among hypotheses therefore cannot establish that their shared assumption holds on an unfamiliar target. All 48 rows are the original development cases. [Conditional certificates](evidence/audit.json) · [Opened scores](evidence/scores.json)

The audit recomputed **1,248** learned, identity and permuted control matrices before comparing predictions to published truth. It scored the source-free model separately, reproducing all **1,296** prior arm verdicts in scope, including their first counterexamples. All multiplicities of the 24 label permutations remain charged. The numerical scorer preserves incompatible and exhausted tasks and averages paired effects equally over families. The two development generators fall short of the minimum three independent families. [Verified origins](evidence/origins.json) · [Scoring format](SCORING.md)

## Who diagnosed the contradiction?

The original layout entry point returns a proposed program or an exclusion. An auditor can find collisions in its input transcript; this alone supplies no investigator-issued diagnosis. A separately versioned source entry point now emits its count witness **before fitting**, then emits the fitted program or failure. In a public software rehearsal on the 15 earlier input packets plus the supplied counterexample, it issued 14 observed contradictions. Thirteen had a fitted repair. The concatenation challenge produced a witness and a complete grammar exclusion. Both count-only controls had a fit and no observed contradiction. The 15 original numerical fits and exclusions replayed unchanged. These new source events belong only to the wrapper rehearsal. [Frozen instructions](DIAGNOSIS.md) · [Actual source events](evidence/source-receipts.json)

## Reproduce or use the audit

Run from the repository root with Python 3.12. The commands use only public inputs.

```sh
python -m experiments.distinction_009c.replay
python -m experiments.distinction_009c.audit experiments/distinction_009c/evidence/example-packet.json
python -m experiments.distinction_009c.audit experiments/distinction_009c/evidence/example-packet.json --budget 0
```

The main replay verifies all 836 original files outside the two edited navigation pages, compares regenerated evidence byte for byte and exercises tampered inputs, false controls, incomplete coverage, resource exhaustion, and unequal family sizes. The auditor charges graph transitions, acceptance tests and predecessor visits; the fixed word profile kernel is reused from the 009B independent checker. The 48 conditional audits cost 4,565,192 charged graph operations and 132,530 source-mask intersections. The receipt rehearsal replayed 5,456 existing source replies and visited 727,116 candidate systems. The direct example census performed 273,446 word tests. Operation counts omit interpreter overhead and are separate from wall time, implementation bytes and serialized storage. Use `--runtime /tmp/009c-runtime.json` for a fresh host sample. [Work and storage](evidence/costs.json) · [Recorded timing sample](runtime.json)

No independently custodied family has been opened or scored, and there were zero experimental model or paid inference calls. The numerical components can be frozen for an external evaluation. Authenticating an independent custodian, timestamping the complete design and reservation, establishing isolation, independently reproducing hidden semantics, and auditing actual costs remain essential. No new learning substrate was invented in this audit. [Custody boundary and commands](SCORING.md) · [Claim ledger](claim_ledger.json)
