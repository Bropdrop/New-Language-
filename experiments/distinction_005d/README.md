# DISTINCTION-005D · Exhaustive operator selection

**Sixteen one-step population tasks require two registered operators at 40 bits.** Every base and single-operator expression fails on these tasks. For each, the independent checker certifies a 39-bit two-operator predictor at every positive ring length. All sixteen are from the constructed mixed-operator panel. On the eight archived uniform draws, even two operators are insufficient at 40 bits. [Per-world decisions and all tied optima](evidence/worlds.csv) · [Per-registry coverage](evidence/registries.csv)

| Smallest number of declarations that suffices | Distinct target tables |
|---|---:|
| Zero | 1 |
| One | 24 |
| Two | 16 |
| Impossible with up to two | 8 |
| Unresolved | 0 |

The census covers **137 available registries** (the base, all 16 binary maps, and all 120 unordered pairs) against **49 distinct target tables**. Of the 6,713 cells, **1,160 are certified possible and 5,553 certified impossible**. Each possible cell has an actual all-length witness and a certified minimum bit length. Counting only wires that call *every* offered operator gives 240 possible cells. The difference arises because an investigator may leave an offered operator unused and pay nothing for it. [Full matrices and polynomial certificates](evidence/verification.json)

## A strict two-operator result

On table `0xa8a8a888`, states `00010100110111` and `00010011010111` have the same full inherited K and observed next populations **4 and 5**. With A=AND (table 8) and B=OR (table 14), start at the initial field, execute `SBSASBSA`, then count ones. S shifts the current field forward; the two calls combine it with the initial field. This predictor costs **39 bits**, including both four-bit definitions, coefficients, header and all instructions. The only cheapest paid sets are {8,14} and {1,4}. The second set implements another 39-bit solution. Every one of the sixteen singleton registries fails, even allowing signed rational sums of field counts and inherited terms. The target was built from a mixed fold. The absence of a one-operator alternative is the finding that required exhaustive checking.

For the 005B AND challenge the certified minimum at one or two available operators is **35 bits**; {8} is the only minimum-price paid set. Sparse parity reaches **25 bits** with the base grammar. The new retrospective results leave every earlier investigator's observations, selections and unresolved outcomes as originally recorded. [Population disclosures](evidence/observations.json) · [Frozen wires](evidence/catalogue.json)

## What “best” means

Target-specific selection solves **1/49** with the base, **25/49** with at most one operator and **41/49** with at most two. Choosing one fixed registry for the whole panel gives a different answer. The best fixed singletons, tables **1, 2, 13 and 14**, each cover **13/49**. Ten fixed pairs tie at **20/49**. These descriptive counts depend on the panel. The CSV lists the coverage of every individual definition and pair, including constants, projections and aliases. Table ID t has output bit (t >> (current+2×initial)) & 1. [All 137 registries](evidence/registries.csv)

The 74 declared target descriptions comprise the 005B AND and sparse-parity fixtures, the sixteen 005C worlds and all 56 ordered alternating folds with two distinct essential non-affine binary gates. Deduplication preserved every origin and yielded 49 tables. The constructed targets admit a pair repair by design. The corpus is a reproducible benchmark, without a sampling interpretation. Every table has an observed full-K contradiction. These are public benchmark tasks, not fresh trials. [Panel provenance](evidence/panel.json) · [Frozen protocol](PROTOCOL.md)

## How failure becomes an exclusion

The original scalar language and prices are preserved. A second, distinct definition occupies four extra bits after the expression if the previously invalid B opcode occurs. All field paths have at most ten instructions and six shifts. At 40 bits a witnessed target must have exactly one informative path. A path of four or fewer instructions has a K-determined count. Two paths of length at least five already exceed the budget. This leaves at most 17, 13 or 9 bits of scalar correction under zero, one or two declarations. The search exhausts all affordable corrections, including negative weights, rational divisors, short counts and inherited measurements.

Synthesis receives 12 diagnostic and 129 separating population observations per table. The latter determine any cyclic sum in the grammar's eight-site locality class by triangular interpolation at length 15. The independent checker traverses raw syntax on a de Bruijn cycle, obtains a price lower bound through modular polynomial arithmetic, and checks each positive witness by **exact integer polynomial equality**. A bounded run that ends early can return unresolved. A valid witness can establish possibility before its minimum is known. Controls deliberately cut off both implementations and test both outcomes. [Proof of completeness and all-length certification](THEOREM.md) · [Controls](evidence/controls.json)

## Costs and replay

The broker disclosed **6,909** populations. Shared synthesis across the catalogue generated 372,699 prefix transitions, examined 149,547 distinct long-function/call-mask entries summed by registry, and tested 17,667 forced coefficient/divisor choices. The independent checker traversed **11,879,974 raw syntax edges**. Each pass enumerated 34,687 cheap scalar corrections summed by registry. All 240 exact-used witnesses received polynomial certificates and separate small-ring checks (all 510 states of lengths 1–8 per witness, **122,400** executable comparisons). No production pass exhausted its resources. The recorded Linux replay measures wall time, CPU and peak RSS separately by phase. [Host sample](runtime/sample.json)

From the repository root:

```sh
python -m experiments.distinction_005d.reproduce
```

The command checks the 332-file starting inventory, source, proposal freeze and evidence manifests; regenerates the entire census in a temporary directory; independently verifies every registry and reproduces both CSVs and the controls. Add `--runtime /tmp/005d-runtime.json` to measure the local replay on Linux. In the matrix file, registry rows and world columns follow the explicit order arrays. Outcome dictionary entries give the status, complete wire (if found) and verified minimum bit count (if established).

For VCE, this supplies a bounded decision procedure with checkable witnesses, exclusions and an explicit unresolved state. Its optima measure the charged description of a one-update predictor in a supplied language. Autonomous grammar invention, cross-family transfer and general speed advantage remain unestablished. Experimental model and paid inference calls were zero.
