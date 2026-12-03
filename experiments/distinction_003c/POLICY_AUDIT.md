# Does the frozen 003B contrast policy implement the diagnostic argument?

**Yes for witness detection in the permitted query domain, conditional on the table model, correct disclosures and sufficient execution resources.** An available failure must be observed by query 16+2(r−r₀) at the latest, where r₀ counts all completed prefix contrasts. This bound concerns the time of the first witness in observation units. The investigator still fills to 32, fits a predictor and submits once. At length 14 the original constructor actually exhausts its hash budget before the first observation. Length 14 was never on the 003B query schedule.

## Source invariants

The audit targets the contrast arm of the frozen policy at c0374da. The random, legacy and global-only arms have different selection rules. [Planner, solver call and investigator loop](../distinction_003b/policy.py) · [Independent 003B replay](../distinction_003b/audit.py) · [Meter and trial settings](../distinction_003b/settings.py)

1. **Representation and edges.** The constructor sorts every displayed string by seeded priority. The orbit key is its least cyclic shift, and `reps.setdefault` keeps the first priority member. Grouping uses the complete signature. All distinct representatives of each signature appear in a double loop; the lexical test s<t emits each unordered pair once. Within-orbit differences are zero by rotation invariance. The width-four masks from `supports(4)` are 11, 13 and 15, exactly the three public features in the theorem. Width five has seven other columns. [Support enumeration](../distinction_003a/baseline.py) · [Published R2 implementation](../distinction_003a/packet/measure.py)
2. **Observed states really are representatives.** Prefix and fill choose the first priority state of an unused orbit. Explicit contrast edges have representative endpoints. In fallback, every rotation of a possible partner has the same signature, eligibility and anchor-orbit test; the first eligible member in its ordered bucket is its priority representative. The new-anchor search also has rotation-invariant eligibility and partner existence. By induction, membership in `positions` suffices for the representative edge test in `informative`. This detail matters because that test uses exact strings.
3. **Rank.** Given a stored row b with pivot j, `residual` replaces v by b[j]v−v[j]b whenever v[j]≠0. The pivot is nonzero. This step preserves membership modulo the stored span up to a nonzero scalar, kills column j, and preserves earlier zeros. Stored rows have zeros left of their first nonzero entry. Ascending pivot order therefore works even when a newly inserted row has a pivot left of an older pivot. A nonzero residual has a previously unoccupied pivot and increases rank. A zero residual expresses dependence. Python integers give exact arithmetic.
4. **Incidental contrasts.** At each width-four planning decision the first pass scans *all* edges, inserting each nonzero fully observed edge once, including incidental pairs. Dependence remains dependence as the span grows. The resulting basis equals the span of all within-fibre contrasts among queried states. There can be a delay between a disclosure and the next planning call. `record` checks the actual labels against every prior equal-R2 observation immediately until the first differing pair.
5. **Availability and choice.** If this observed span is proper, at least one width-four edge lies outside it. Such an edge is nonzero and has one or two missing endpoints. With at least two free slots every such edge is feasible. The option key starts with `not fresh_direction`, so an independent option precedes every dependent one, including a dependent option with an observed anchor. Remaining tie breaks affect which valid direction gets tried. A two-new-endpoint edge enters the batch with both states, in priority order. The loop completes the batch unless the first response already establishes a true witness. An incidental witness is sufficient grounds for cancellation.
6. **Feasibility induction.** If the prefix already contains a witness, detection is complete. Otherwise at the start of the adaptive phase 16 slots remain and 2(r−r₀)≤6. At a decision with a rank deficit k and at least 2k slots, the next complete independent edge uses at most two slots and reduces the deficit by at least one. Before coverage, neither a dependent width-four option, widening nor fallback can preempt this step. Thus coverage or earlier detection occurs within the stated bound. Once all directions have been observed with equal labels the theorem already applies; the implementation has no explicit “basis complete” terminal verdict. It can continue spending requests on dependent width-four edges, width-five edges or fallback. Width five is considered only when no nonzero width-four option fits. Independent directions across these *different* feature spaces have no combined-rank interpretation.
7. **Execution limits and scope.** With only one free slot some independent edges could be infeasible in general. The induction rules this out before the needed progress on the scheduled domains. A meter/process stop, truncated enumeration, different feature class, or changing worlds invalidates this execution argument. A witness alone carries no prediction score. The terminal fit still faces its own bounds and correctness checks.

The supplementary audit re-executed the unmodified planner on the four archived contrast/identity transcripts using their existing disclosures. Until a witness occurs, label values affect query order only through the witness flag. Each such path therefore represents the no-witness prefix for that seed and length. Independent code rebuilt every representative edge and its width-four and width-five vectors. It measured the full contrast rank among **all** queried states after each disclosure. The archived seeds yielded the following exact coverage checkpoints. [Edge hashes, queries and charges](evidence/policy.json) · [Independent coverage](evidence/verification.json)

| n | Seed | Complete representative edges | Rank at 16 | Required rank | Full span by query |
| ---: | --- | ---: | ---: | ---: | ---: |
| 12 | cedar | 53 | 0 | 1 | 18 |
| 12 | quartz | 53 | 0 | 1 | 17 |
| 13 | cedar | 99 | 0 | 2 | 20 |
| 13 | quartz | 99 | 0 | 2 | 20 |

## Length 14 and every frozen cap

The actual constructor probe made zero observations and stopped on prospective priority hash 8,193. Its other ten counters were zero. The original schedule has LENGTHS=(12,13). The estimates below analyze the source on length-14 public geometry so the next binding limit is visible. They do not represent a completed 003B run at length 14. All frozen sources and limits are preserved. [Measured stop and static geometry](evidence/policy.json)

| Meter | Frozen cap | Length-14 requirement or upper bound for contrast arm |
| --- | ---: | ---: |
| Priority hashes | 8,192 | **16,384 required** |
| Orbit rotation candidates | 110,000 | **229,376 required** for initialization |
| Signature states | 8,192 | 1,182 rotation orbits |
| Profile literal visits | 1,000,000 | 208,656 at initialization |
| Contrast coordinates | 1,000,000 | 2,170 at initialization |
| Edge tests | 200,000 | ≤14,105 |
| Rank cells | 3,000,000 | ≤74,936 |
| Partner tests | 2,000,000 | ≤315,244 |
| Witness tests | 496 | ≤496 |
| Final fit candidate literal visits | 120,000 | ≤16,128 |
| Final fit matrix cell updates | 200,000 | ≤24,256 |

The rotor examines 14 shifts per raw state. There are E=217 unordered representative edges and 414 incident representatives. Precomputing both widths costs 414×14×(10+26) literal visits and E×(3+7) contrast coordinates. After construction at most 16 adaptive decisions scan at most four lists of E edges each, hence (1+4×16)E visits. Eight edges have nonzero width-four contrasts and 77 have nonzero width-five contrasts. Each can be reduced at most once for insertion and once per decision for a candidate test. Width w costs at most w(1+w) rank cells for w **coordinates**, giving 17×(8×3×4+77×7×8).

There are 71 distinct fibres with a nonzero edge at one or both widths. At most 30 observations can have touched 30 of them at a decision with at least two free slots. An untouched informative edge fits, so `paired` fallback can be reached at most once, with one slot left. Scanning observed anchors then costs at most 31×56 tests, where 56 is the largest raw class. Scanning every candidate starting state costs at most Σ|C|²=313,508 more. Post-witness fill calls no partner tests. Over the whole run, comparing each new observation to its predecessors takes at most 32×31/2 tests. Fitting all stages costs at most 32×14×36 motif literal visits. For c columns in a stage, initial augmented cells plus ≤c pivots with ≤32 rows charged per pivot costs ≤32(c+1)². Here c=10,13,20. [Independent census implementation](verify.py)

The protocol also limits successful observations to 32, all requests to 40, and the terminal to one with zero retries. The regular path sends 32 queries and one terminal. A 14-cell query fits the 8,192-byte frame; even two 16-term lists of bounded short symbols, the witness and JSON framing occupy under 1 KiB in the investigator encoding. The 60 CPU seconds, 256 MiB address space and 90 wall seconds are machine-dependent constraints. The failed constructor provides no measurement of a complete length-14 execution under those limits. Our separate 003C public census has its own measured resources. There was no need to change or run a new investigator policy.
