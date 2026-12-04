# Selecting better memory at the original eight-query budget

The primary learner's historical word memory lost to matched controls on mean repair count. This follow-up learned which dictionary to deploy from completed development tasks. It kept eight target queries and the three-instruction program cap. The design, conditional policies and menu were frozen before the random split; selection was committed before test scoring. [Protocol](PROTOCOL.md) · [Allocation](evidence/allocation.json) · [Frozen choices](evidence/selection.json)

Each calibration and test task belonged to the four-essential, minimum-five-primitive-instruction stratum. Removing equivalence classes touching the earlier grid and additional deployment panels left 136 groups. The single random allocation put 68 whole groups (738 tasks) into calibration and 68 (810 tasks) into test. No table from one side is an input permutation or output complement of a table on the other side under the declared test. The groups belong to one public world family; local truth functions had previously been covered by an exhaustive audit.

## Did learned selection help?

| Dictionary selection | Exact witnessed repairs / 6,480 | Complete archive bits | Expanded primitive operations |
|---|---:|---:|---:|
| Inherit the word-trained dictionary | 93 | 110,935 | 380,464 |
| Mean of four frozen, size-matched controls | 45 | 110,645 | 377,940 |
| Learn a choice from calibration outcomes | **131** | **111,137** | **412,048** |
| Choose by public grammar coverage, without calibration labels | **133** | 111,135 | 427,472 |
| Evaluator chooses best in hindsight | 187 | 111,433 | 426,944 |

For each checkpoint, the calibrator considered its actual word-trained memory and eight dictionaries generated without the word examples but matched to the same definition lengths. It selected one for the entire test panel. Its advantage over the first four matched controls averaged **86 repairs**, or **+1.3272 percentage points**. Against the inherited dictionary alone it gained 129 cases and lost 91, for a net 38. Against the stronger coverage heuristic it gained 58 and lost 60. All eight primary selections came from the source-free candidates. This supports learning a deployment choice on this split. It leaves a benefit over selection by public grammar coverage unestablished. That comparator uses no calibration labels and can also choose the inherited candidate.

**Contribution of word experience.** In an equal-menu comparison the two selectors received identical calibration labels, memory prices and candidate counts. One menu offered the word-trained library plus controls C1–C7; the other substituted C0 for the word-trained entry. The first scored **148**, the second **131**. There were 34 wins, 17 losses and 6,429 ties, a net **+0.2623 percentage points**. Checkpoint 0 selected the word library and contributed 11 net repairs (26 versus 15). At checkpoint 6, removing C0 changed the choice to C7 and contributed the other six (8 versus 2). This measures the effect of the swap on the whole selector. The 148 result is the predeclared secondary comparison, not a replacement for the primary 131. [Complete paired outcomes](evidence/report.json)

**Remaining error and cost.** Of the primary calibrator's 6,480 predictions, **6,349 were refuted** and zero were absent. All remained provisional at eight observations. The installation charge totaled 236 bits and the eight selector indices added 32 bits. The learned selector cost 492 more archive bits than the four-control mean. Training used 11,808 calibration label bits and scored 53,136 candidate–task pairs across 71 distinct frozen policies. These are acquisition costs in addition to the 51,840 test queries per arm. The hindsight reference also consumed reserved answers and never entered the learner.

## Use the selected memory

```sh
# Same eight-query exploratory policy used in the selection test
python -m experiments.distinction_007a.calibration.session --mode explore --checkpoint 0

# Same selected dictionary, with the separately tested reliable-release protocol
python -m experiments.distinction_007a.calibration.session --mode deploy --checkpoint 0 --budget 16
```

The commands read the frozen choices and the assigned dictionary. The scorer and real test outcomes are unnecessary at runtime. The combined interface was exercised in both modes for all eight checkpoints using public software probes. Each verified release passed separate scalar execution. [Integration checks](evidence/controls.json) · [Verified release design](../deployment/README.md)
