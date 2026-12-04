# DISTINCTION-009B · Learning how to represent a match

**The investigator selected a memory layout as well as its update.** Given labelled words, it allocated two input positions, put one at each end, chose which movements had to happen together, and accepted when the positions met. A separate checker verified each submitted program on every finite word of its assigned matching language. Any one-pass predictor with fixed finite state and full symbol counts must fail somewhere on these languages. The learned layout uses read access to the original input. [Layout protocol](layout/PROTOCOL.md) · [Proofs](THEOREM.md)

The twelve sources exhaust the twelve ways to assign two opening letters and their closing partners on a four-letter alphabet. They are relabellings of **one** semantic template. Both graph generators, all task distributions and the two construction languages were designed in this project. No external family was used.

## Two distinct experiments

| | Recursive relation | Memory layout |
|---|---|---|
| What was supplied | Identity, union, composition, least fixed point on a binary relation | Generic allocation of 0–2 vertex references, comparison, graph movement and reachability |
| What the investigator chose | The complete recursive clauses and their letters | Arity, starting locations, acceptance test, move count, directions, colours and coordination |
| Source evaluation | Preregistered twelve assignments, two count controls, one harder language | Separately frozen follow-up on known source assignments, two layout controls, same harder language |
| Positive source result | All twelve have an observed count contradiction and a 26-bit exact repair | All twelve select a 25-bit, two-position repair. No zero- or one-position definition fits |
| Excluded challenge | All 632,867 legal clause sets excluded by observations or sound pruning | All 104,085 legal layouts excluded by the independent census |
| Transfer question | Can six graph labels identify a new readout of the learned relation? | Does the frozen program execute correctly on freshly allocated graphs with a prescribed walk-existence readout, without target labels? |

For the first assignment `02` was accepted and `20` rejected although their complete counts agree. Prefixes `0001, 0010, 0100, 1000` also have the same counts. On suffixes `2223, 2232, 2322`, their observed answer rows were `000, 001, 010, 100`. Those observations exclude every three-state one-pass tracker even with counts. The all-finite-state exclusion uses the growing number of distinguishable balanced-count prefixes. [Observed labels](evidence/sources.json) · [Source certificates](evidence/source-verification.json)

The relation learner recovered `R = I ∪ 0·R·2 ∪ 1·R·3`. The separate layout learner chose a forward 0 paired with a backward 2, or a forward 1 paired with a backward 3. Digits encode generic movement. The investigator received neither the pairing nor the clause learner's answer. It examined 51,455 layouts before its first fit on this source. A bit-parallel checker tested the full space and found only two fits, interchanged by renaming the coordinates. It independently recovered a zero-position layout for a constant source and a one-position layout for words made solely of zeroes. Both grammars failed the challenge that permits arbitrary concatenation as well as nesting. Neither search hit its resource cap. [Frozen layout programs](evidence/layouts.json) · [Independent census](evidence/layout-census.json)

## Transfer on public development families

The unit of success is an exact matrix on **every ordered vertex pair**. Streets are directed grids with coloured edges; switch networks contain partial permutations and may have cycles. Related tasks intentionally preserve the source matching. Fresh-matching tasks choose a new pairing from the same twelve possibilities, allowing chance agreement. All allocated tasks remain in their denominators.

| Frozen policy | Related, six probes /48 | Fresh matching, six probes /24 | Related, zero probes /24 | Fresh matching, zero probes /24 |
|---|---:|---:|---:|---:|
| Learned | **17** | 2 | **24** | 2 |
| Empty | 2 | 2 | 2 | 0 |
| Reassigned source memory | 2 | 4 | 0 | 1 |
| Mean size-matched memory | 3.5 | 2.58 | 2.5 | 2.25 |
| Source-free distribution model | 10 | **5** | 4 | 2 |

On the six-probe tasks the learned arm solved 9/24 related street matrices and 8/24 related switch matrices. It got all 24 identity controls right, had 48 refutations and abstained five times across 96 tasks. The mean matched control covered every possible pairing. The source-free comparator selected the most probable full matrix consistent with the labels, pooling hypotheses with identical semantics. The learned arm's advantage disappeared on redrawn matchings. [Every graph verdict and counterexample](evidence/graph-verification.json)

The layout search was designed after seeing the first experiment. Its source observations are a retrospective ablation. Its separate graph seed and source layouts were committed before opening fresh graphs. The unchanged learned programs solved all 12 related instances of each generator without any target labels. Permuting the letter names preserved the layout and full definition price across all 24 permutations. The independent evaluator checked the result against reachable pairs computed by different numerical implementations. The prescribed readout makes this a different task from the six-probe study. The theorem also covers any finite graph, if its target asks for existence of a walk spelling a word of the same language. [Fresh layout results](evidence/layout-graphs.json) · [Exact paired summaries](evidence/summary.json)

## Cost, reproduction and custody

Primary learning consumed 4,236 Boolean source replies for the twelve assignments, 16,176 input letters, 648 evaluated systems, and 312 installed definition bits. Each graph arm received the same 576 target replies. The layout search reused 4,092 previously disclosed source replies for the twelve assignments. Starting from scratch each time it inspected 621,363 complete layouts, tested 1,417,152 word memberships and retained 300 definition bits. Execution on the 48 fresh graph matrices visited 13,619 configurations and tested 25,340 instructions in the learned arm. Counting definitions does not pay for learning or for storing the input graph. The two experiments used zero experimental model or paid inference calls. [Arm costs and implementation sizes](evidence/costs.json) · [Adverse controls](evidence/controls.json)

```sh
python -m experiments.distinction_009b.replay
python -m experiments.distinction_009b.replay --runtime /tmp/009b-runtime.json
```

One local replay took 8.60 s for layout selection, 1.12 s for clause learning and 0.52 s for graph fitting. Parent and largest-child peak resident sizes were 28,228 and 23,948 KiB. The timings are host-specific and vary between runs. [Timing sample](evidence/runtime.json)

All design files are archived with their exact pre-allocation bytes. The replay extracts the original broker and learners and runs them in a temporary directory. It checks the readable Python copies against those files after normalizing only blank lines at the end of each file. [Frozen design package](frozen-design.zip)

The replay checks 788 immutable baseline paths, the two design freezes, seed commitments, sources, submissions, dependent records and controls. A staged worker sees only its own code and permitted observations or graph packet. This is a trusted-code process boundary on one host. The independent checker uses substring implications for clauses, bit-parallel configuration reachability for layouts, and separate graph allocation, set semantics and numerical scoring. It checks both archived and regenerated evidence. [Freeze history and scope](claim_ledger.json)

The investigator chose what space to search during **execution of its learned program** by selecting the number of positions and how they move. Its designer supplied the language for specifying layouts and the policy for searching them. Autonomous invention of that underlying substrate remains open. Whether retained programs help on independently designed families also remains unmeasured. The separately frozen packet can be staged for an external custodian without exposing future family material during development. [Independent evaluation packet and custody requirements](CUSTODY.md)
