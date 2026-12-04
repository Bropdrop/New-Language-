# DISTINCTION-007B · When is an early release justified?

A four-input rule in this experiment answers one bit per query. If any truth table is possible, sixteen distinct answers are necessary for a verified release. If the world is constructed from positive AND and OR, knowing a positive answer also settles every superset, and a negative answer settles every subset. Under that contract the optimal worst-case number of observations is **ten**. [Proof](THEOREM.md) · [Frozen protocol](PROTOCOL.md)

## Reliability

The checker enumerated all 65,536 bit tables and found 168 monotone functions. Eleven distinct policies had **1,848 correct leaves** in all. Each complete predictor passed all sixteen local inputs, giving 29,568 checked bits. The minimax tree certified **142/168** functions by query eight. The remaining 26 still admitted at least two monotone completions. Worst depth on the eleven trees ranged from 10 to 14. The priors optimized for particular workloads retained correct releases even on rules assigned zero workload weight. [Full depth histograms](evidence/report.json)

For example, the rule “at least two inputs are active” requires all six pairs and all four singletons. At budget eight the actual minimax session returned two compatible tables, 61160 and 65512. Both fit its eight answers and they disagree on omitted inputs. The program-backed broker checks the positive syntax and evaluates the same rule throughout the session. For an arbitrary external oracle, the public session issues an unconditional release only on a complete table. The raw endpoint was separately tested on every one of the 65,536 tables at both fifteen and sixteen observations. [Runtime conformance](evidence/conformance.json) · [Controls](evidence/controls.json)

## Causal value of source experience

There were eight designed workload contexts. Each generated sixteen source tasks and 64 targets, with replacement. The public source and target pools contained 108 and 60 rules, disjoint even under input permutations and lattice duality. The 512 paired target draws covered 58 distinct rules. The learner used the source observations to choose one of eight public query policies. It correctly identified seven contexts. Episode 4 selected context 7 for context 4. Every target still received an exact certificate.

| Policy | Target observations, 512 tasks | Including source observations | Exact expected observations per target, rounded |
|---|---:|---:|---:|
| Learned memory | 2,905 | 3,877 | 5.714 |
| Matched memory from another episode | 3,852 | 4,824 | 7.615 |
| Label-free optimal workload mixture | 3,404 | 3,404 | 6.661 |
| Label-free uniform target prior | 3,678 | 3,678 | 7.233 |
| Full-family minimax | 4,096 | 4,096 | 8.047 |
| Evaluator with the true context | 2,905 | 2,905 | 5.692 |

Relevant experience saved **947 target observations** against matched experience and **499** against the strong label-free mixture. Against the mixture, 301 individual targets took fewer queries, 56 took more, and 155 tied. All eight episodes used fewer target queries in total. The learner and privileged reference tied on sampled total, with a small gap in exact expected cost. The expected comparison sums over every rule in each target distribution. Context identity was available only to the evaluator and oracle arm. [Per-episode results and exact fractions](evidence/report.json)

Source acquisition required 972 observations. At the tested horizon this made the learned arm **473 observations more expensive overall than the label-free mixture**. At the observed frozen choices and source cost, expected query-only break-even requires 129 targets per episode under an unchanged context and balanced deployment. The actual horizon was 64. Planning, memory and execution add separate costs. The comparison establishes a causal reduction in target queries under this constructed coupling. A general total-cost advantage remains open.

## Costs and controls

- All eleven public trees took 83,391 dynamic-program states and 400,884 informative splits over 1,304,688 candidate inputs. The independent closure-based solver checked the same optima. Tree planning was shared across episodes. A standalone learned deployment can precompute nine trees including the source collector. The mixture needs one.
- Source selection evaluated 1,024 likelihood factors. Each installed memory uses three bits. The packed representation of a full decision tree uses 1,003 bits (335 node markers and 167 four-bit inputs). The literal preorder string takes 335 bytes per tree. Each final predictor takes sixteen bits and a prediction is one bit lookup.
- Under the declared archive encoding, the learned arm costs **38,676 bits**, the matched arm 43,411 and the mixture 26,215. This charges the policy bank, choices, complete query transcripts at five bits per query and tables for every acquired source and target task. It assumes the common interpreter, known protocol framing and task order. The executable source and persisted JSON use separate byte counts. These are description prices, independent of elapsed time.
- Target evaluation of the positive programs used 5,727 conjunction tests under learned memory, 7,016 under matched memory and 6,424 under the mixture. Source acquisition adds 1,830 conjunction tests to each experience arm. The offline study also executed 348,992 closure position tests across the source and six target arms. The checker validated every one of their 21,812 disclosed bits. The two experience arms shared the same source archive. Its acquisition is charged once to each hypothetical deployment.
- Fourteen controls cover membership spoofing, contradictory answers, partial evidence, prior-zero rules, corrupted observations, changes to selected memory, premature leaves and missing target sessions. The independent unrestricted test found zero early releases at fifteen queries and 65,536 exact releases at sixteen. [Work records](evidence/report.json) · [Negative controls](evidence/controls.json)

## Reproduce or run a session

From the repository root with Python 3.12 on Linux:

```sh
python -m experiments.distinction_007b.replay
python -m experiments.distinction_007b.verify experiments/distinction_007b/evidence
python -m experiments.distinction_007b.session --positive-terms 3 5 6 9 10 12 --budget 8
python -m experiments.distinction_007b.session --positive-terms 3 5 6 9 10 12 --episode 0
python -m experiments.distinction_007b.session --raw --budget 16
```

One local full replay took 3.45 seconds with 34,444 KiB peak resident memory (Linux child-process resource usage). This machine-specific measurement is separate from the deterministic costs and carries no speed claim.

The first command checks hashes, regenerates the source and target stages in a temporary directory, independently recomputes the scores, exercises the release APIs and compares evidence bytes. The final command requests bits interactively. In the positive-program interface each decimal argument is the mask of a conjunction. The broker supplies the investigator only its query responses. The offline replay process can read the repository. This tests the software interface under a trusted runtime. The baseline inventory binds 482 of the 484 files at starting main `ab9947f`. The two updated navigation pages are `.github/README.md` and `RESEARCH.md`.

## Independent transfer

The withheld unit here was a rule orbit within a researcher-designed development family. The public eight-regime menu supplies the structure learned during source selection. The retained memory changes query order within that menu. It introduces zero new operators. There were zero independently held-out families, experimental model calls or paid inference calls. Independent transfer and CEI remain unestablished. The separately frozen protocol requires independent family custody, a timestamped commitment, design freeze and auditable release. [Future qualification procedure](../distinction_006c/FUTURE_EVALUATION.md) · [Claim ledger](claim_ledger.json)
