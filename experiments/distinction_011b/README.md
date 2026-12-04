# DISTINCTION-011B · Constructing a missing readout

The 011A component-size control ended with a sufficient graph representation and no executable predictor. Here an observation-only worker constructed the missing readout from a register, an iterator over bits and elementary instructions. The resulting numeric operation also solved a scheduling decision and a word-recognition task. A supplied population routine matched it without any source experience. [Source observations and programs](evidence/submissions.json)

## What failed, and what was built?

Two source graphs each have one active edge and leave terminal 3 unreachable. In graph 1 the edge joins vertices 0 and 1, so the component containing 0 has size two. In graph 8 the edge joins 1 and 2, leaving vertex 0 alone. The observed answers are 1 and 0. Even an arbitrary readout of edge count and terminal membership must give the same answer on this pair. The full reachable masks, 3 and 1, distinguish the graphs. Checking all 64 graphs confirms that every attained mask determines its answer. The archived 011A exclusion of all 21,980 original programs stands. [Proof and scopes](THEOREM.md) · [011A source](../distinction_011a/README.md)

The worker checked 4,032 descriptions. Its first fitting program initializes a five-bit register to zero, adds each input bit, then accepts if the register equals two. Four descriptions fit. An equal-size alternative starts at one and accepts at three. It gives the same Boolean answers on every source graph and a different numeric value. Both were frozen before target scoring. The independent checker reconstructed the graph components, the entire search and the 64 transition cases used by the induction proof. The operation is synthesized inside a supplied language; its addition instruction and loop were supplied. [Executable](machine.py) · [Frozen submissions](evidence/submissions.json)

## Reuse on different development tasks

Only the numeric operation moved to the target. The queue adapter tests whether two serial machines can each finish their active unit jobs by a deadline. The bracket adapter checks every prefix for underflow and requires zero final balance. Both received the same frozen operation. It received zero target labels before its predictions were scored. The adapters, input convention and shared meaning of an active bit were provided by the experimenter.

| Frozen memory | Aligned complete profiles | Reversed complete profiles | Errors on aligned rows |
|---|---:|---:|---:|
| Synthesized operation | 8/8 | 0/8 | 0 |
| Equally sized, equally source-accurate alternative | 0/8 | 0/8 | 341,463 |
| Matched synthesis on parity labels | 0/8 | 0/8 | 701,338 |
| Boolean source cache | 0/8 | 0/8 | 701,338 |
| Source-fitted catalogue | 8/8 | 0/8 | 0 |
| Source-free population routine | 8/8 | 0/8 | 0 |

Each condition had **two distinct target objectives**, each tested on every input of widths 8, 12, 16 and 20. That is **2,236,928 rows per condition**. The largest individual profile had 1,048,576 rows. Reversing the pin semantics made zeros denote jobs or opening brackets. It produced 770,060 errors for the learned operation and caused all eight structural releases to be withheld. For example, a queue input with all pins zero denotes no jobs under the aligned convention and two full queues under reversal. These failed forecasts remain in the record even when an economic arm installs a verified raw fallback. [Per-panel errors, first counterexamples and receipts](evidence/report.json)

## When was it cheaper than raw storage?

The following totals cover one cold deployment of each aligned queue and bracket service, with 256 post-certification requests per service. Tariff ticks include acquisition, search, independent checking, deployed source, evidence, installation and execution. All services return the same correct answers after release. The dense target reference may purchase all answers, or construct its cache directly from the trusted public specification under structural authority.

| Width | Inputs per task | Synthesized, structural | Dense raw, structural | Synthesized, unrestricted | Dense raw, unrestricted |
|---|---:|---:|---:|---:|---:|
| 8 | 256 | 132,693 | 11,739 | 159,673 | 32,731 |
| 12 | 4,096 | 140,825 | 53,068 | 567,806 | 421,708 |
| 16 | 65,536 | 157,125 | 677,472 | 7,446,654 | 7,100,000 |
| 20 | 1,048,576 | 162,337 | 10,593,694 | 125,045,400 | 121,742,750 |

With the source cost shared across the eight aligned panels, the trusted structural contract cost **258,735 ticks for synthesis**, **127,717 for catalogue synthesis**, **112,024 for the source-free routine** and **11,324,186 for dense memory**. The symbolic arm installed one 152-bit serialized operation. The dense arm installed 2,236,928 answer bits. Under unrestricted labels, exhaustive certification cost **132,885,288 ticks for synthesis versus 129,285,402 for raw**. Increasing the domain made dense materialization expensive. The cheaper symbolic release depended on a trusted task contract and a checked proof. The experiment did not establish an advantage from learning over a suitable catalogue or prior. [Tariff and assumptions](TARIFF.md) · [Itemized invoices](evidence/report.json)

## Reproduction and limits

From the repository root with Python 3.11 or later run

```bash
python -m experiments.distinction_011b.replay
```

The replay verifies preservation, regenerates submissions before opening the target scorer, rebuilds all deterministic evidence and runs an independent numerical audit. The auditor uses union of graph components, a separate program census, first-return decomposition of balanced words and prefix enumeration for submitted programs. Three worker controls check incomplete source coverage, a genuinely insufficient representation and an already sufficient readout. Eleven tamper and authorization controls check false witnesses, modified programs, broken freezes, missing panels and unauthorized structural release. [Controls](evidence/controls.json) · [Host measurement](runtime.json)

The source is a known historical control. The two downstream computations have different objectives and deliberately shared semantics. The source data did not uniquely determine a transferable scalar. No task adapter or computational substrate was invented. Independent-family CEI evaluation remains **NOT_RUN**; zero independent families were generated, accessed or evaluated. Experimental model calls and paid inference calls were zero. [External custody requirements](../distinction_011a/CUSTODY.md) · [Claim ledger](claim_ledger.json)
