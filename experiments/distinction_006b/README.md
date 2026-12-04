# DISTINCTION-006B · When should an investigator use what it learned?

This offline study carried the eight executable dictionaries learned on word tasks in [006A](../distinction_006a/README.md) into two tests. One asked the investigator to decide when to install its dictionary before seeing the next target labels. The other asked it to bind a three-input definition to a four-input grid rule, witness a prediction failure, and produce a certified repair.

The grid repairs worked, but dictionaries chosen without source experience solved more cases at the same instruction cap. The online policy had a provable bound on its excess cost, but lost to both static strategies at the longest measured horizon. Neither experiment qualifies as an independently held-out family trial under the [CEI acceptance standard](CEI_ACCEPTANCE.md).

## Decisions before observations

Each of eight streams contained 32 tree tasks drawn without replacement from 89 eligible local rules. The pool excluded every source and target rule used in 006A. Across streams there were 87 distinct functions. Before each task's eight labels, the sender had to choose whether to pay once to install its frozen dictionary. It installed on the first request after cumulative savings on previous tasks reached its installation price. The broker received its decision before sending labels over a separate Python process's input stream. [Protocol](PROTOCOL.md) · [Submissions](evidence/submissions.json)

| Prefix of each stream | Never install | Install immediately | Online choice | Best static choice per stream in hindsight |
|---:|---:|---:|---:|---:|
| 4 tasks | 584 bits | 788 bits | 584 bits | 584 bits |
| 16 tasks | 2,356 bits | 2,504 bits | 2,382 bits | 2,356 bits |
| 32 tasks | 4,652 bits | 4,682 bits | 4,716 bits | 4,606 bits |

Four endpoints installed at tasks 31, 28, 16 and 29 (streams 0, 1, 4 and 7). The other four stayed with their original instructions. All 256 predictions have exact, all-finite-tree certificates. At horizon 32 the online policy brought 163 tasks under three tokens versus 159 for never installing and 176 for immediate installation. Its objective here was total description bits. Its aggregate excess over per-stream hindsight was 110 bits. For any prefix of any admissible stream, the individual-stream excess is bounded by D+M−1, where D is the one-time installation fee and M is the largest permitted single-task saving. All 256 prefixes passed independent verification. [Proof](THEOREM.md) · [Prefix costs, fees and domain maxima](evidence/stream_score.json)

## Binding a learned definition to a new interface

The public transfer fixture uses a synchronous two-dimensional binary grid. The four inputs at each cell are its current bit and the east, south and southeast bits. The investigator constructed an equal-current, unequal-output witness on **all 960 distinct rules** after observing the focal cell on sixteen possible 2×2 configurations. Every rule genuinely depends on all four inputs and has primitive minimum length four. The panel is a complete complexity stratum. Each learner can choose among 24 assignments of its three formal arguments to four grid inputs. It receives only its library and the observed bits. [Adapter](grid_learner.py) · [Independent grid evaluator](grid_verify.py)

| Three-token language | Library–rule fits / 7,680 | Rules fitting at least one library / 960 | Excluded at cap |
|---|---:|---:|---:|
| Restart | 0 | 0 | 7,680 |
| Word-trained definitions | 3,017 | 932 | 4,663 |
| Source-free definitions with the same body lengths | 3,101 | 950 | 4,579 |

In matched comparisons both libraries fit 1,670 times, only learned memory fit 1,347 times and only control memory fit 1,431 times. The denominator of 7,680 is the same 960 rules assessed with each of eight source histories. These are exhaustive development-panel comparisons. They do not supply thousands of independent experimental worlds.

**One certified repair.** In grid rule 4, both observed patterns indexed 0 and 2 had current bit zero. Their focal outputs were 0 and 1. Source library 0 had learned “complement the register, then AND with formal input c.” The adapter ORed the current bit with south, ORed with southeast, and invoked that definition with formal c bound to east. Expanding it computes east AND NOT(current OR south OR southeast), exactly the rule on all sixteen local patterns. The shortest primitive repair takes four tokens. The finite checks also exercised wrapping on narrow tori. Local equality proves correctness for every positive grid shape after one synchronous update. [Witnesses and programs](evidence/grid.json) · [All-shape proof](THEOREM.md)

**What the operator is.** This is a useful learned macro with an inferred argument binding. Its full definition compiles into the existing instruction set. The genuinely improved property on positive cases is length measured in calls. There is no evidence here of invention of a fundamentally new operation.

## Costs, failures and separation

- The streaming run disclosed 2,048 label bits, explored 42,240 semantic edges at initialization, then priced both languages after each of 256 tasks. Its submitted programs used 6,896 expanded primitive steps on the local probes. Source learning was already paid and reported in 006A.
- The grid broker generated 15,360 focal observations once and supplied the same replies to all arms. Bounded fitting explored 8,216 edges for restart, 145,485 for memory and 137,921 for the source-free controls. Independent replay certified each positive result and directly executed 4,028 distinct table/program expansions on every configuration of five small grid shapes.
- With a shared six-bit instruction encoding including bindings, program plus dictionary bits for the complete grid panel totaled 222,736 for restart, 201,134 for memory and 201,630 for controls. This accounting uses four-token base fallbacks wherever the cap fails. A base-only alphabet using four bits per token instead costs **161,296 bits**. Expanded primitive steps on the local probes totaled 491,520, 529,984 and 538,160 respectively. Short callable programs did not imply a general speed or storage advantage.
- Nine negative controls checked premature installation, forgotten or duplicate fees, a false minimum, incorrect labels, partial search, a lifted source rule, and a false witness. All searches finished and all failures at the cap are retained. Experimental model calls and paid inference calls were zero. [Controls](evidence/controls.json) · [Grid costs](evidence/grid_score.json)
- Original host wall time and child-process peak RSS were 0.33 s / 11,648 KiB for streaming, 1.01 s / 20,864 KiB for grid fitting, and 6.41 s / 67,396 KiB for independent scoring and controls. Timings are environment-specific and separate from the deterministic records.
- Source definitions, policy, allocation and submissions were committed in sequence. The process input protocol prevents ordinary lookahead and the verifier recomputes each choice. The isolated Python invocation does not enforce an operating-system security boundary against a hostile investigator. The grid family and adapter were deliberately developed together and cannot count as an independent CEI test.

## Reproduce and interpret

From the repository root on Linux with Python 3.12 and GNU sha256sum:

```sh
python -m experiments.distinction_006b.replay
```

This checks the 385 archived files inherited from 006A main, regenerates both experiments in a temporary directory, independently verifies their scores and controls, and compares deterministic files byte for byte. The [acceptance record](CEI_ACCEPTANCE.md) specifies the outstanding independent-family provenance and isolation requirements. An independent replay checker is evidence of numerical correctness; independent custody of the test families is a separate requirement.
