# DISTINCTION-011C · When is a concept identified well enough to reuse?

A learner can make an exact source prediction with the wrong meaning for a downstream task. Here the investigator keeps every source-compatible program, asks what **all** of them predict for the requested target, and buys a calibration observation only when every possible reply will settle the disagreement. It uses the historical 011B source and the same 4,032-description grammar. [Protocol](PROTOCOL.md) · [Proof](THEOREM.md)

| Decision | Observed example with all 64 source answers |
|---|---|
| **Certified** | All four surviving descriptions agree on relative queue load at every tested address through width 20. Either scalar offset gives the same ordering. No query is needed. |
| **Ambiguous** | At width eight, deadline input 3 has two active jobs in the low bank and zero in the high bank. The zero-seed concept accepts at deadline two. The one-seed concept rejects. Both fit every source answer. Graph-only access cannot distinguish them. |
| **Resolvable** | Ask whether the scalar on the one-bit word 1 is at most one. A yes selects the ordinary count; a no selects count plus one. Either response certifies the full deadline profile. This costs four ticks; a scalar meter costs at least six. With a three-tick budget the investigator abstains. |

These decisions concern a specific request and observation authority. Even without a probe, both concepts agree on **160 of 256 individual deadline answers** at width eight. The whole profile still requires a witness or a resolving query. [All query partitions, programs and contingent plans](evidence/plans.json)

## Does the investigator check every compatible concept?

The full source yielded two scalar meanings among four wire descriptions. The stress test used only the first four source graphs and left **15 descriptions**. On the eight-bit relative-load task a cheap graph query distinguished the exhibited pair, but one possible response still admitted conflicting predictions. The cheapest guaranteed observation instead read the scalar on three-bit word 3, at price eight. It had five attainable responses and resolved four different whole-profile answers. Syntax, scalar identity and target identity need not have the same partition. [Rejected partial separator](evidence/controls.json)

Each request was tested under four authorities. The full lane covered three target tasks, four widths and two scopes (word zero and whole profile). The sparse lane used width eight. Plans and all contingent releases were committed before the broker supplied any replies.

| Source evidence | Request–authority decisions | Certified immediately | Ambiguous under authority/budget | Resolvable in one observation |
|---|---:|---:|---:|---:|
| 64 graphs | 96 | 64 | 16 | 16 |
| First four graphs | 24 | 12 | 6 | 6 |

## Reliability and query costs

Every compatible hidden description was exercised separately for every decision. Across **744 counterfactual sessions**, the investigator made **590 correct releases, 154 refusals and zero incorrect releases**. The first-fit baseline issued 212 incorrect releases. These are exhaustive executions of one finite contract with repeated descriptions and requests; the counts do not estimate a success rate on new worlds.

| Policy | Correct | Incorrect | Refused | Extra observations | Posted price |
|---|---:|---:|---:|---:|---:|
| Investigator | 590 | 0 | 154 | 154 | 1,040 |
| First affordable resolving meter (or abstain) | 590 | 0 | 154 | 154 | 1,104 |
| Always release first fit | 532 | 212 | 0 | 0 | 0 |
| Always abstain | 0 | 0 | 744 | 0 | 0 |

The 64-tick reduction is in observation charges. The two query policies use the same frozen planning evidence. The full planner enumerated 4,032 programs, modeled 496 probe replies and charged 35,993,216 batch-work units to constructing target profiles. Its independent checker tested 3,968 query/pair separations. The sparse planner modeled 1,860 probe replies, and its checker tested 24,056 query/pair separations. The source inputs are 64 and four archived observations respectively. No additional live target labels were provided. Costs of first-fit or abstention need not include the planner's exhaustive reasoning. No end-to-end economic advantage is established. [Per-lane work and scores](evidence/audit.json) · [Broker disclosures and releases](evidence/sessions.json) · [Host measurement](runtime.json)

## Reproduce and inspect

From repository root on Python 3.11 or later:

```bash
python -m experiments.distinction_011c.replay
python -m experiments.distinction_011c.inspect_transfer full relative 8 graph-only
python -m experiments.distinction_011c.inspect_transfer full deadline 8 graph-only --word 3
python -m experiments.distinction_011c.inspect_transfer full deadline 8 all --word 3
python -m experiments.distinction_011c.inspect_transfer full deadline 8 all --word 3 --reply 1
```

The inspector returns a counterexample with both complete programs when answers disagree. A certified profile includes the executable representative, named adapter and digest. Adding `--word` requests a single answer. A supplied `--reply` shows the conditional release for that exact observation; it does not authenticate an external sensor. The pilot's broker supplied the actual answers from the hidden description. The planner is a trusted offline subprocess with a source-only data interface; it is not a hardened sandbox for untrusted workers.

Independent-family CEI evaluation remains **NOT_RUN**. The pilot assumes a fixed concept in the stated grammar, exact probes and a shared deployment interpretation. An executable class-external counterexample agrees on every permitted observation but changes the answer downstream. Prior 011B transfer and economic results remain intact. Experimental model calls and paid inference calls were zero. [Scientific limits](THEOREM.md) · [Custody requirements](../distinction_011a/CUSTODY.md)
