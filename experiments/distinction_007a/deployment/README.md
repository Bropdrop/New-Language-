# Verified deployment with counterexample-driven repair

The primary eight-query learner can be wrong even with one surviving program. This optional mode changes the contract. It keeps an expression provisional, asks for more evidence, refits only when the expression fails on a newly observed answer, and releases a verified predictor after checking the entire sixteen-input domain. The original eight-query scores stay frozen.

## What changed on a real session

On public development rule 1, learned checkpoint 0 received eight zeros and proposed the constant-zero program. On the fifteenth query it finally observed a one at input 0. Its previous program failed. It synthesized a 37-bit expression branching on coordinate 1 and selected two short leaf programs. The last observation agreed and the explicit sixteen-input certificate passed. The submitted transcript contains every query, reply and revision. [Worked session](evidence/report.json) · [Compressed session archive](evidence/sessions.json.gz)

| Learned checkpoint 0 | Exact at 8 (provisional) | Exact at 12 (provisional) | Exact at 16 (verified) |
|---|---:|---:|---:|
| Public grid panel / 960 | 49 | 354 | 960 |
| Additional public rules / 64 | 0 | 5 | 64 |

All three arms released **1,024/1,024** exact predictors, giving 3,072 verified sessions and zero incorrect releases. They paid sixteen observations per session. On the grid panel the learned arm refitted on 2,607 counterexamples, the control on 2,537 and restart on 2,638. In 655 grid tasks no permitted flat three-token program with the learned library existed; a branching predictor succeeded. The wider grammar, higher observation budget and checkpoint-zero scope make these different outcomes from the eight-query primary experiment. [All outcomes and costs](evidence/report.json)

## Guarantee and cost

A permitted expression is either a leaf program or a binary decision on an input bit. For each subcube compute the cheapest consistent leaf and the cost of each nontrivial coordinate split plus the two optimal child costs. The less expensive option is optimal by induction on the number of remaining coordinates. A split with an empty observed child cannot reduce cost: its nonempty child already solves the whole observed problem at lower cost. Repeated tests on one path add no information and can be removed. There are at most 3⁴ = 81 coordinate subcubes. The bounded primitive grammar can express both constants, so complete splitting always supplies a solution. On a confirming reply an already optimal, first-canonical program remains so: the new constraints only remove alternatives. This justifies refitting only on counterexamples. The independent verifier reconstructs optima bottom-up, checks all refits and executes the actual expression using separate scalar semantics.

For any deterministic rule and partial transcript, one unqueried input can be flipped without changing any observation. Thus no algorithm has distribution-free exact identification before all sixteen labels on this interface. At sixteen, observed equality on all inputs is a complete certificate. This is exhaustive observation of the local rule. For the specified grid, pointwise equality then extends to one synchronous update at every positive grid shape. No extrapolation from eight or twelve labels is used for release.

With learned memory the 960 verified expressions occupied 28,476 bits before dictionary and per-task archive tags. Restart used 34,583 and the matched control 26,992. A direct 16-bit literal for each task needs only 15,360 bits. The learned expressions executed 44,002 primitive operations and 12,764 branch tests on all local inputs. Learned memory shortened the branch programs relative to restart but lost on size to the matched control and the literal representation. No execution-speed claim follows.

## Run it

```sh
python -m experiments.distinction_007a.deployment.session --checkpoint 0 --memory learned --budget 16
```

Read each JSON query and supply exactly one line containing 0 or 1 for the named input. At budgets 8–15 the result is provisional and includes another unrestricted rule consistent with the observations. The Python `Machine.certified_program()` method enforces the release gate. The command, its sub-budget behavior and protocol errors are tested through the actual process boundary. Source compilation is target-blind; the cooperative runtime is not an adversarial sandbox. [Predeclared deployment test](PROTOCOL.md) · [Adverse controls](evidence/controls.json)
