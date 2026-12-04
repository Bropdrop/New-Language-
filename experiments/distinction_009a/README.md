# DISTINCTION-009A · Learning what to remember about a word

**On 11 of 12 source tasks, the investigator observed two words with the same symbol counts and different labels, constructed an executable state update, and submitted a predictor certified on every finite word.** It received membership answers and generic state-construction machinery. It received no transition table, named target operator or catalogue of candidate machines. The remaining source task depended only on counts and produced no installation. Both fixed count-only controls returned exact base programs. [Frozen source transcripts](evidence/source.json) · [Proofs and independent checker](THEOREM.md)

The learned updates helped on unfamiliar ternary tasks that reused the source dynamics. With sixteen target labels per task, learned memory yielded **28/48** exact predictors, versus **5/48 on average** for four size-matched memories and **2/48** for reassigned source memories. A source-free model with the development distribution also achieved **28/48**. On fresh graphs drawn from that distribution, the learned arm achieved **1/24** and the distribution-informed model achieved **10/24**. [Full paired results](evidence/verification.json)

## One constructed concept

The first source investigator queried `01` and `10`. Both contain one zero and one one. Their observed labels were **0** and **1**. Even an arbitrarily expensive predictor using only the counts must fail on at least one. The investigator then compared how different prefixes responded to common suffixes. Those answers gave this update, with starting state 0:

| Current state | Next state on 0 | Next state on 1 | Source readout |
|---:|---:|---:|---:|
| 0 | 1 | 1 | 0 |
| 1 | 1 | 2 | 1 |
| 2 | 0 | 1 | 0 |

The two witness words finish in states 2 and 1. Prefixes ε, `0` and `01` reach the three states. The empty suffix distinguishes states 0 and 1 and states 1 and 2; suffix `0` distinguishes states 0 and 2. These observations exclude any deterministic recognizer with fewer than three states. The full source wire costs 19 bits. Installing the transition body costs 15 bits, including its header. Only the transition body is carried forward. [Source certificates](evidence/verification.json) · [Installed definitions](evidence/memory.json)

In the fourth target of that block, `02` and `20` had the same counts and observed labels 0 and 1. The frozen fitted call maps target letters 0, 1 and 2 to binary words `01`, `1` and `0`, respectively, and accepts states 1 and 2. The same installed update now ends in state 0 on `02` and state 2 on `20`. The checker verified this 14-bit call against the new ternary rule on all words. Other fitted calls failed. For example, in the second target of this block the learned program agreed with every disclosed label and incorrectly accepted the unqueried word `002`. [Frozen target submissions](evidence/target.json)

```sh
python -m experiments.distinction_009a.execute --source 1 01 10
python -m experiments.distinction_009a.execute --task 1 4 02 20
```

## What was learned and what was supplied

The frozen starting representation is the count of each letter. A base instruction counts a chosen letter subset modulo 1–4 and reads an acceptance bit. The separate definition language supplies a register, table entries and a readout. The investigator distinguishes histories by testing appended suffixes. Appending a letter to a representative history determines an entry in its new transition table. Ten certified information-bearing updates needed three states and one needed two. Every one has an observed contradiction excluding the old language at **any** description budget. No evaluator witness was credited to an investigator.

The sixth source task illustrates the distinction between a weak language and missing information. The checker found its acceptance condition was `(#0 + 2·#1) mod 3 = 2`. Its counts suffice, but none of the 120 base wires implements that weighted test. The investigator produced an exact recognizer and abstained from installing it under the observed-contradiction rule. The two fixed base controls exercised ordinary positive base fits. [Source work and statuses](evidence/source.json)

The new operators add order-sensitive behavior to the callable language. Their individual transition bodies were constructed from observations. The register, update interface, suffix-search policy, cost grammar and three-state source bound were authored. This establishes construction within a supplied implementation language. It leaves invention of the underlying state mechanism open.

## Unfamiliar development tasks and controls

There were 12 source blocks with 11 distinct binary source functions. Each block contained four ternary tasks derived from its latent source graph, two with independently drawn development graphs and one parity control. Fresh readouts and letter encodings were hidden. All 48 related target functions were distinct within their stratum, as were all 24 newly drawn targets. Across strata and parity controls there were 76 distinct ternary functions over the 84 task occurrences. The 12 source blocks are the paired experimental units. These are known development generators.

| Arm | Exact / 48 related | Exact / 24 fresh graph | Exact / 12 base controls | Refuted / abstained over 84 |
|---|---:|---:|---:|---:|
| Empty memory | 0 | 0 | 12 | 8 / 64 |
| Learned update | **28** | 1 | 12 | 25 / 18 |
| Reassigned learned update | 2 | 2 | 12 | 17 / 51 |
| Matched draw 1 | 4 | 1 | 12 | 17 / 50 |
| Matched draw 2 | 3 | 0 | 12 | 23 / 46 |
| Matched draw 3 | 8 | 3 | 12 | 18 / 43 |
| Matched draw 4 | 5 | 1 | 12 | 16 / 50 |
| Source-free distribution model | **28** | **10** | 12 | 34 / 0 |

The primary learned-minus-matched difference was **23 exact predictors per 48 tasks**, or 47.9 percentage points. The difference was positive in ten blocks and zero in two. None of the four matched arms received source labels; they were told the installed state count, including the disabled case. Reassignment retained the entire learned multiset. It had to leave the lone two-state memory and the disabled memory in place. The distribution-informed comparator enumerated 10,663 generating descriptions and chose the most probable whole function compatible with each probe signature. It had no information about which graph had actually been drawn. The learned and distribution-informed arms shared 20 related successes; each solved eight that the other missed.

All arms saw the same sixteen labels per task. They exposed a count contradiction on 38 related and 19 fresh-graph tasks. All 29 exact non-control predictions from learned memory had an investigator-observed witness. The nominal program on every other task has an explicit refutation or abstention, including the cases where a base program matched the probe labels and failed later. The executable interpreter and an independent decoder agreed on all 2,810 state/letter transitions and 950 state readouts in 366 submitted programs, including refuted ones. [Program checks](evidence/vm.json) · [Adverse controls](evidence/controls.json)

## Costs

The 12 source histories cost **404 label observations** on 1,376 input symbols. The two additional fixed controls cost 126 observations. Each target arm logically consumed 1,344 labels; physically the broker obtained them once and shared them across arms. The learned arm tested 20,160 base candidates and 9,123 memory bindings, taking 53,187 binary state transitions in binding search. The matched controls tested 15,604–17,112 bindings. The distribution-informed policy used 319,890 input-symbol steps for its precomputation, then one lookup per task. Its 1,250-entry signature table would take 56,785 bits in the reported materialized format; it can also be regenerated from code. [Per-arm work and code bytes](evidence/costs.json)

The lossless target description pays for installation once per block and an outcome tag at each task. Exact proposals use their wires. A refutation or abstention pays for the evaluator's complete canonical direct program and earns no repair credit. Learned memory used **1,752 bits**, versus **1,836** empty, **1,988** reassigned and **1,983.25** on average for matched memories. Charging one bit for each new source reply raises learned cost to **2,156 bits** even before charging its query words and computation. The related-task coverage advantage did not establish an overall cost advantage over source-free controls at this horizon. The source-free prior's archive was 1,872 bits before charging for compiling or storing its policy. Description lengths, logical computation and wall time are different measures.

## Reproduction and scope

```sh
python -m experiments.distinction_009a.replay
```

The standard-library replay verifies the preservation and evidence manifests. It regenerates the original word–label sessions, learned programs, matched memories and all 672 target proposals byte for byte. A separate allocator, wire decoder, minimizer and reachable-product checker rebuild every verdict. In one local replay the investigator and memory stage took 0.59 s, the target and prior stage 0.83 s, and the two independent checks 1.01 s and 0.95 s. Peak resident sizes were 15,948 KiB for the parent and 15,436 KiB for the largest child. These values depend on the host and omit some replay overhead. Use `--runtime /tmp/009a-runtime.json` for a fresh sample. [Recorded host timings](evidence/runtime.json) [Design freeze](DESIGN.sha256) · [Source freeze](evidence/SOURCE_FREEZE.sha256) · [Target freeze](evidence/TARGET_FREEZE.sha256) · [Claim ledger](claim_ledger.json)

The protocol was committed at `76f5b9c` and investigator, allocation, query policies and comparator at `e5945a3`. The fresh seed commitment preceded observations. Source programs and installed memories were frozen at `2de96af`. All target proposals were frozen at `f1d0633` before revealing the seed and checking full target equivalence. The investigator process received only its frozen source file, mode, observations and (for fitting) the permitted memory. This is an auditable boundary for trusted deterministic code on one host. A single implementation operator knew the development distribution. The comparison used zero experimental model calls and zero paid inference calls.

No independently withheld family was allocated or exposed. CEI qualification still requires an independent custodian, precommitted hidden families, investigator and vocabulary freeze, and an auditable release. [Independent evaluation protocol](../distinction_006c/FUTURE_EVALUATION.md) · [Preservation inventory](baseline.sha256)
