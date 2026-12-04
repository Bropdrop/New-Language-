# DISTINCTION-007A · An autonomous learner that chooses its observations

The investigator chooses which input to inspect next, uses observed contradictions to revise its measurements, and tracks every prediction still possible in its bounded language. It can return an alternative program when several survive, an exclusion certificate when none survives, or a conditional identification when just one remains. An optional deployment mode checks and repairs predictions before allowing unconditional release.

## Did adaptive observation help at eight queries?

| Query policy with learned memory | Certified repairs / 7,680 | Refuted programs | No fit | Observations | Expanded primitive operations |
|---|---:|---:|---:|---:|---:|
| Fixed 006C probes | 136 | 7,301 | 243 | 61,440 | 344,464 |
| Split surviving functions as evenly as possible | 235 | 7,445 | 0 | 61,440 | 405,200 |
| Seek both disagreement and a representation contradiction | **463** | 7,200 | 17 | 61,440 | 429,360 |
| Same joint policy with conditional early stopping | 463 | 7,217 | 0 | 61,378 | 430,176 |

All eight previously frozen source histories faced the same 960 public grid tasks. At equal budget the joint policy produced **397 wins and 70 losses** against fixed queries, a net **327 repairs (+4.2578 percentage points)**. Each counted repair includes an actually observed equal-starting-measurement contradiction and a program independently correct on every local input. Local equality certifies one update at all positive grid shapes for the assigned rule. The oracle, using reserved answers to choose one dictionary per checkpoint for the entire panel, attained 703 joint repairs. Its choices were unavailable to the investigator. [Complete paired results](evidence/report.json) · [Primary protocol](PROTOCOL.md)

**What changed in one task.** On public rule 72 the investigator first saw output 0 at input 15 and output 1 at input 3. Both have lane zero equal to 1. Its original representation therefore could not suffice. It selected mask 5, subsequently switched measurement sets, and finished with mask 15 (all four coordinates). Each added coordinate had an observed pair that became indistinguishable when it was deleted. Three candidate functions survived. The submitted program happened to pass independent evaluation; the investigator correctly marked it ambiguous. The report also preserves rule 12240, where the fixed policy was right and the adaptive policy was wrong. [Both query traces](evidence/report.json)

The inferred coordinate subset sufficed on the entire target in **3,950/7,680** joint comparisons versus **0/7,680** fixed comparisons. The grid panel consists of four-essential functions, so global sufficiency there requires all four lanes. Finding the right subset is easier than learning the full mapping from it. Among 430 joint submissions called unique within the grammar, only 45 were actually exact on the panel. The full-domain verifier constructs indistinguishable counterexamples outside the grammar. [Guarantees and assumptions](THEOREM.md) · [Adverse examples](evidence/controls.json)

## Reliability and memory are separate results

- **Deployment reliability.** The optional verified mode can ask up to sixteen queries and synthesize a conditional expression when challenged by a counterexample. It measured zero incorrect releases on 3,072 sessions. Eight- and twelve-label predictions remain provisional. Full observation provides a distribution-free guarantee; the extra queries are charged. [Release gate, tests and costs](deployment/README.md)
- **Memory advantage at eight queries.** The original word-trained memory scored **463**, while the four equal-size control dictionaries scored **571, 389, 547 and 455** (mean 490.5). The adaptive-query improvement does not establish a learned-memory advantage. A separate prospective test calibrates dictionary choice on disjoint development tasks and freezes it before test scoring. [Calibration and equal-menu ablation](calibration/README.md)

## Bounds, verification and cost

With at most eight binary observations a deterministic investigator has at most 256 answer leaves. A consistent program can exactly predict only one unrestricted truth table per leaf. Under a uniform draw over all 65,536 local functions its chance of exact identification is therefore at most **1/256**. Independent replay checked the entire domain by partitioning it into disjoint transcript cells. The joint learned arm got 2,027 exact functions across 524,288 checkpoint–function comparisons, including 1,996 with an observed contradiction. The disagreement-only policy attained the exact-match ceiling of 2,048 across the eight checkpoints. These are complete finite counts. They do not measure transfer to a new family. [Proof](THEOREM.md)

The freeze covers 192 assigned query trees (40 distinct libraries, 160 distinct trees). The compiler's distinct trees contained 81,540 nodes and 40,850 leaves and evaluated 304,040 candidate queries. For the eight learned joint policies the grammar traversal used 145,485 edges and query planning scored 20,336 candidates. The working programs used 429,360 expanded primitive operations and 91,312 macro calls over the sixteen local inputs. Including 236 installation bits and a tagged literal fallback for failed predictions, the joint lossless archive cost 132,413 bits versus 131,068 for fixed queries. These are separate cost measures. Timings on the original Linux host were 2.03 s / 12,672 KiB peak child RSS for freezing and 10.40 s / 54,284 KiB for the primary independent replay. There were zero experimental model calls or paid inference calls.

## Use and reproduce

```sh
# Interactive eight-query experiment; reply with one binary digit per request.
python -m experiments.distinction_007a.session --checkpoint 0 --memory learned --strategy joint

# Export one frozen policy and a portable standard-library-only responder.
python -m experiments.distinction_007a.session --export /tmp/vce-policy
python -I -S /tmp/vce-policy/runtime.py /tmp/vce-policy/policy.json

# Release only after complete verification, or choose a lower provisional budget.
python -m experiments.distinction_007a.deployment.session --budget 16

# Reproduce the primary comparison and both separately frozen correction tests.
python -m experiments.distinction_007a.replay
```

The portable responder receives only its assigned policy and successive binary replies. The checker reconstructs every query, tie, hypothesis count, certificate and cost from separate scalar semantics. It also drives the live pipe, tests malformed input, and reproduces the original 006C fixed-policy counts. This is a deterministic offline engineering benchmark using supplied primitives. The 006C independent-family endpoint remains unopened and unmeasured. [Future independent evaluation](../distinction_006c/FUTURE_EVALUATION.md)
