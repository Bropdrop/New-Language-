# DISTINCTION-006A · Learning and reusing executable concepts

Can a definition learned while solving word tasks help an investigator solve different tree tasks? Across eight fresh episodes, the investigator learned small pieces of code, retained or replaced them as it gained experience, then used its frozen library on held-out tasks. The final libraries enabled **30 of 64 hard related tree tasks** to fit in three instructions. The original language fit none of the 64 at that limit. An equal-size control library fit **29 of 64**. Storage and execution costs qualified the benefit.

## What was learned

Each episode started with a blank dictionary. A word task reads two-bit letters into a one-bit state. A tree task combines two child outputs and a bit at their parent. Both expose a local interface with three bits. The investigator received only the eight final-bit responses for each task; the recurrence, query schedule, primitives, complexity objective and dictionary mechanism were supplied. It mined repeated code in source solutions, exhaustively priced admissible libraries and retained up to two definitions. Target fits could use that frozen memory but could never change it. Each of the eight episodes had 16 word tasks and 16 tree tasks. Source and target tables were globally disjoint (73 and 79 distinct functions respectively); task occurrences can repeat across episodes. Hard/easy related tasks were constructed from the same latent motif as the source cluster. The four control tasks per episode were drawn independently of motif membership from the remaining held-out partition. [Protocol](PROTOCOL.md) · [Allocation opening](evidence/opening.json) · [Frozen libraries](evidence/train.json)

For example, in episode 1, related target 3 (indices start at zero), the investigator had retained the definition “OR with b, then AND with c.” The target could call that definition, complement the result, and XOR with b. On the observed triples (0,0,0) and (0,1,0), the starting measurement a was 0 both times and the true answers were 1 and 0. The shortest restart solution took four instructions. Calling the learned definition brought it to three, and independent replay certified it on every finite ordered tree with this transition. [Frozen programs and witnesses](evidence/transfer.json) · [Certificate argument](THEOREM.md)

## All outcomes

| Available memory | Hard related / 64 | Easy related / 32 | Control / 32 | Exact but longer than cap | Outside grammar |
|---|---:|---:|---:|---:|---:|
| Restart | 0 | 32 | 14 | 81 | 1 |
| After 8 source tasks | 19 | 32 | 16 | 60 | 1 |
| After 16 source tasks | 30 | 32 | 16 | 49 | 1 |
| Same-size dictionary with b and c swapped | 29 | 32 | 17 | 49 | 1 |
| Final dictionary without its first definition | 20 | 32 | 15 | 60 | 1 |
| Final dictionary without its second definition | 15 | 32 | 15 | 65 | 1 |

The final library passed 78/128 at the cap, including 32 cases in which restart could not fit. The swapped-input control also passed 78/128. On the hard panel they agreed on 25 successes and 30 failures. Five hard targets fit only with the learned library, four only with the swapped library. Hard fits by episode for final memory were 1, 3, 4, 6, 8, 4, 3, 1 (out of eight each). At the second checkpoint the learner added 12 definitions and retired three across episodes. A local contradiction against a alone was actually observed on 126/128 target occurrences. One control task (episode 1, target 13, table 126) was outside the entire grammar in every arm. The closure contains 240 of the 256 local functions. There were zero unresolved searches, retries, experimental model calls or paid inference calls. [Independent score](evidence/score.json) · [Negative controls](evidence/controls.json)

### Did the particular source history matter?

After reporting the primary result we specified a secondary comparison. Reassign the same eight final libraries to the eight target panels in every possible way. This keeps the total dictionary content and cost fixed. The original matching scored 30 hard fits versus a reassignment mean of 24.125. Of 40,320 assignments, 39,088 scored lower, 678 tied and 554 did better (range 15–35). Related descriptions cost 1,890 bits with the original match versus a reassignment mean of 1,929 bits. These are counterfactuals on one cohort. The cohort provides evidence of source-specific usefulness, with substantial overlap in what different libraries can do. [Secondary audit specification](MEMORY_AUDIT.md) · [Full matrices and joint histogram](audit/assignments.json)

## Costs and certification

| Quantity | Restart | Final learned dictionaries |
|---|---:|---:|
| Source descriptions, final deployment including dictionary | 2,338 bits | 2,196 bits |
| Related target descriptions including dictionary | 1,842 bits | 1,890 bits |
| All 127 representable target occurrences, including dictionary | 2,437 bits | 2,449 bits |
| Primitive operations on those targets' eight local probes | 3,648 | 3,944 |

Source descriptions use optimal segmentation of the canonical source solutions. Target descriptions price uncapped shortest programs so that the same tasks are compared; the completely unrepresentable control has no encoding in either arm. Final dictionary storage totaled 236 bits including headers. The first checkpoints cost another 117 bits (353 bits across both snapshots). Across final source programs and all encodable targets sharing one dictionary per episode, the final deployment cost **4,409 vs 4,759 bits**. Retaining both dictionary snapshots adds 117 bits (16 empty-header bits for restart), yielding **4,526 vs 4,775 bits** for that archive. These figures price the specified coding scheme and exclude observations, interpreter, search and verifier. Target-only deployment cost rose by 12 bits and local primitive executions rose by 296. The strongest observed advantage was fitting additional programs within the call budget. [Encoding](PROTOCOL.md) · [Work records](evidence/score.json)

The broker disclosed 1,024 source and 1,024 target bits through separate queries; all arms received the same target responses. Source induction performed 38,400 semantic transitions and scored 16,721 dictionary candidates. Target fitting traversed 128,400 token edges across the six arms. These work counts are proxies. Certification independently reconstructed the allocation and training objectives, enumerated the bounded target language, compared complete local functions and tested 21,760 word cases. The tree replay executed 121,380 cases across 170 distinct table/program expansions (544,068 checks counting reuse across submissions). The independent verifier imported none of the learner's numerical code. Eight adverse controls exercised aliasing, corruption, reuse of a training table, false diagnosis, wrong predictions including faulty recursion, and a truncated search. [Verifier](verify.py) · [Independent semantics](independent.py)

On the original Linux host, wall time and peak child-process RSS for source collection were 0.83 s and 11,264 KiB, target collection 0.28 s and 11,648 KiB, and independent primary certification 2.39 s and 14,720 KiB. RSS is a process high-water mark; these measurements are environment-specific and exclude CI, the secondary audit and publication.

## Reproduce

From the repository root with Python 3.12 on Linux and GNU sha256sum:

```sh
python -m experiments.distinction_006a.replay
```

This checks 357 archived files from starting main, validates the scientific source and evidence manifests, regenerates the allocation and transcripts from the opening, independently certifies every claim and replays the secondary audit. The only earlier files edited for publication are the two navigation documents. The primary protocol, scientific source, allocation commitment, source libraries and target submissions were frozen in that order before scoring. The broker used a standalone learner in an isolated Python invocation with an observation-only input schema. This is an auditable software boundary in a cooperative offline run; it provides no hostile-process security or experimental model blinding.

## What this establishes toward CEI

Here a learned concept is an executable fragment with defined behavior on the incoming register. The investigator can learn, retain, revise and reuse such definitions on different recursive structures given a common local interface. General conceptual evolving intelligence (CEI) has no agreed operational endpoint in this repository. The local interface, recursion, task distribution and primitive language were designed in advance. The work leaves open reliable selection on naturally changing task streams, transfer when the observations and primitive interface also change, and whether the investigator can decide when its own memory is unhelpful. A discriminating next test would require that last decision *before* target labels and compare its held-out total cost with both always reusing memory and always restarting. Autonomous grammar invention, a general speed advantage and blinded model discovery remain unestablished.
