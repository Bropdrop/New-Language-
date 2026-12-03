# DISTINCTION-005B · when a new local operator buys a repair

**Five-input AND has a certified 35-bit predictor using a newly registered local operator. Every predictor in the original grammar needs at least 45 bits.** Both investigators received the same 897 observations and the same 40-bit budget. The result is a separation on a deliberately selected target. On four unscreened fresh tables neither arm found a bounded repair. [Protocol](PROTOCOL.md) · [Proof](THEOREM.md) · [Claim ledger](claim_ledger.json)

## What the two investigators saw

The evaluator retained each world's fixed deterministic five-input rule. It gave both investigator processes identical raw states, inherited measurements K and exact one-step populations. K comprises length, population, every cyclic pair mismatch count, T111, f2 and the three inherited four-input motifs. The public schedule used 799 length-15 states to look for an equal-K contradiction, followed by 98 length-12 calibration states. Each investigator submitted its first observed contradiction before receiving the second batch. Each ran the same exact base-reference fit and bounded synthesis procedure. Only the extended arm could define and call one binary operator by giving its complete four-bit truth table. The published interface supplies that registration mechanism. No precomputed five-input motif or rule identifier was sent. Staging the two reviewed investigator sources with a narrow stdin/stdout protocol enforces the tested data flow; this experiment used deterministic software in a shared host environment. [Schedule](../distinction_005a/evidence/plan.json) · [Investigator](learner.py) · [Broker](collect.py)

The size limit covers the full predictor. It charges coefficients, divisor, inherited IDs, every instruction, and every bit of the operator definition. All programs start from the initial cell field. S reads the next cyclic position, X takes XOR with the initial field, and A applies the declared binary map to the current and initial fields. Counting sums the final field over positions. The base grammar also allows rational sums of counts and inherited measurements. [Exact encoding](PROTOCOL.md)

## A missing measurement and its repair

On the AND fixture the first contradiction was `000101111001111` versus `000111001011111`. In both states n=15, W=9, D₁…D₇=(6,8,10,10,8,6,6), T111=4, f2=3, and the three inherited motif counts are (2,3,2). Their observed populations after one update were **0 and 1**. Equal K rules out every K-only predictor on that pair.

The extended investigator selected the truth bits **0001** in the order (current,initial) = (0,0),(1,0),(0,1),(1,1). Its expression counts the field produced by **S A S A S A S A**. Each shift and AND extends a run of required ones by one position. The resulting measurement counts cyclic occurrences of five consecutive ones, including overlaps. Its values on the witness are **0 and 1**, and the prediction is the measurement itself. The checker verified prediction through length 16 and matched the normalized cyclic polynomials for all positive initial lengths. [Frozen expressions and observations](evidence/transcripts.jsonl) · [Independent certificates](evidence/verification.json)

Two separate checks establish actual use of new local behavior. Every base field program is homogeneous linear over GF(2). AND returns 0 on inputs indexed 1 and 2, yet 1 on their XOR, index 3. The *used program* gives 0 on local bit masks 15 and 16, yet 1 on their XOR, mask 31. The verifier also checks that calling AND on two identical fields adds no effective local behavior, and that renaming XOR adds no primitive. The scalar language can still express five-input AND by combining more base terms. [Operator checks](semantics.py) · [Control results](evidence/controls.json)

## Why the base lower bound covers every expression

The checker enumerated all **1,815** legal S/X programs and obtained 121 parity supports. On the 400 full-K anchor contrasts, 1,464 programs have zero contrast. The others realize 47 distinct nonzero directions up to rational scaling. Every informative term costs at least 20 bits; a predictor with two costs at least 45, including its header. A shorter predictor can use only one informative direction, regardless of its K terms or coefficients. For the AND target the checker supplies a nonzero two-row determinant against each of the 47 directions. This excludes every base expression through **44** bits. The first feasible larger base expression found costs **243 bits**. The exact smallest base encoding remains between 45 and 243 bits inclusive; 35 is an achieved extended size. [Lower-bound algorithm](lower_bound.py) · [Full argument](THEOREM.md) · [Minors and term costs](evidence/verification.json)

## All seven paired outcomes

| Assigned target | Observed K contradiction | Base within 40 bits | Extended within 40 bits | Certified larger-budget base reference |
|---|---|---|---|---:|
| Five-way AND, chosen challenge | Yes | Impossible | 35 bits, added AND | 243 bits |
| Identity, control | No | 9 bits | 9 bits, base composition | 12 bits |
| Sparse parity, control | Yes | 25 bits | 25 bits, base composition | 25 bits |
| Fresh 1, 0x440e35a4 | Yes | Impossible | No submission | 198 bits |
| Fresh 2, 0x11d016a7 | Yes | Impossible | No submission | 318 bits |
| Fresh 3, 0x9ae8e458 | Yes | Impossible | No submission | 321 bits |
| Fresh 4, 0x6c672306 | Yes | Impossible | No submission | 226 bits |

The base-impossibility certificates also succeeded for all four fresh targets. The extended proposer's bounded search of single counts plus its base-reference fallback does not exhaust every legal rational sum. Its four failures leave extended impossibility unresolved. Both arms completed their declared searches without exceeding their transition budgets. Across the seven worlds, all 19 submitted expressions (counting repeated reference submissions) passed 131,070 states each, including 94,206 states at reserved lengths 1–11, 13, 14 and 16. The independent polynomial checks certify each for one update at every positive ring length. The four fresh tables are the sampled experimental units. The fresh-world separation count was zero out of four. [Allocation and draws](evidence/allocation.json) · [Per-world results](evidence/verification.json)

## Cost comparison

The larger base predictor and extended predictor below were learned from exactly the same labels and certified against the same rule. The larger base predictor uses five field counts and ten inherited terms with common denominator 16. K is precomputed for both.

| Cost on the chosen challenge | Feasible base reference | Extended bounded solution |
|---|---:|---:|
| Entire expression, bits | 243 | 35 |
| Shift / XOR / declared table instructions | 20 / 13 / 0 | 4 / 0 / 4 |
| Shifted cell reads at length 15 | 300 | 60 |
| Cell XORs / cell table lookups | 195 / 0 | 0 / 60 |
| Cells folded across counts | 75 | 15 |
| Inherited reads / scalar products / scalar accumulations | 10 / 15 / 15 | 0 / 1 / 1 |
| Final scalar divisions | 1 | 1 |
| Median time per 1,024 inputs, five runs | 3.827 ms | 3.046 ms |

The separate list interpreter instrumented each operation on the actual witness. The timing sample used the same bit-parallel generic table interpreter, identical length-15 states, precomputed K, cyclically rotated execution order and the same checksum (454). The duplicated base reference in the extended process measured 4.260 ms, illustrating run-to-run variation. A table lookup, an XOR and a bit-parallel shift are different operations. These are source-level counts and one host sample. Hardware performance and general speed advantage remain open. [Work meter](semantics.py) · [Benchmark code](benchmark.py) · [Five raw times per entry](runtime/sample.json)

Across all seven worlds the base unit search generated 1,574 transitions and tested 627 local functions. The extended search generated 179,817 and tested 78,464 (counts summed by world and table pass). These searches made 2,107 and 129,291 candidate-to-label comparisons respectively. Both arms also incurred the common exact reference-fit cost, recorded per world as elimination-cell updates. There were **6,279 distinct observations**, **12,558 investigator disclosures**, **2,490,330 executable predictions**, and **1,789,914 reserved predictions**. The full-fibre enumeration, contrasts, minors, grouped-polynomial checks and predictor replay are evaluator costs. Experimental model calls and paid inference calls were both zero. [Search counters](evidence/transcripts.jsonl) · [Certification counts](evidence/verification.json) · [Replay wall time, CPU and peak RSS](runtime/phases.json)

## Reproduce from the repository root

```sh
python -m experiments.distinction_005b.reproduce
```

The command checks the 266-file starting inventory and both manifests, repeats all fourteen matched investigator sessions in a temporary directory, compares freezes byte for byte, independently scores the executable predictions and reruns the controls. The original Git history records the protocol, frozen code, salted commitment and terminal submissions before reserved scoring. Timing samples can be collected separately.

```sh
python -m experiments.distinction_005b.reproduce --runtime /tmp/005b-phases.json
python -m experiments.distinction_005b.benchmark experiments/distinction_005b/evidence > /tmp/005b-timings.json
```

The evidence establishes a resource-bounded need for an added local operator on the chosen task under this charged grammar. Autonomous grammar invention, global optimality over other encodings, general speed advantage, cross-family transfer and blinded model discovery remain untested.
