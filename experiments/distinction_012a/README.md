# DISTINCTION-012A · Using a discovered concept to improve discovery

From observations of four anonymous actions, the learner found **25 device-specific program identities** and used them to change its own search. On device 0, `132` and `03` both map the six starting states to **[1,3,2,4,5,0]**. Any later candidate containing `132` has an earlier equivalent with `03` in its place. The learner therefore skipped those candidates before executing them. Neither side of that identity was supplied. Researchers supplied word composition, equality testing, and the idea of compiling a verified identity into a filter. [Frozen source experience and proofs](evidence/source.json) · [Search-preservation theorem](THEOREM.md)

## What changed for subsequent tasks?

The same four apparatuses received 144 requests after all search filters were frozen. Every arm returned the identical shortest word on 128 requests and a correct bounded exclusion on 16. There were **78 distinct device-specific concepts** whose least program was longer than any source program. For example, device 0 discovered `23030` for [1,3,5,2,0,4]. The independent checker evaluated every raw word through length six from every starting state. [Individual submissions](evidence/sessions.json) · [Independent census](evidence/audit.json)

| Device | Certified identities | Distinct new concepts | Candidates executed in cold search, original → learned |
|---|---:|---:|---:|
| Permutation 0 | 2 | 21 | 20,228 → 18,787 |
| Permutation 1 | 7 | 19 | 16,271 → 13,893 |
| Arbitrary map 2 | 3 | 18 | 24,209 → 23,395 |
| Arbitrary map 3 | 13 | 20 | 16,578 → 12,915 |

The original already deduplicated complete semantic profiles. Learning avoided 8,296 additional candidates. The exact reduction after 19,374 filter lookups was **38,698 search-work ticks**. Of the 144 individual requests, 116 used less search work, six tied, and 22 used more. On a separate device with 85 distinct short-word behaviors the learner installed nothing. Three matched letter renamings kept their chance-valid rules and rejected every invalid rule at certification. [Controls](evidence/controls.json)

## When did it pay?

| Method | Fixed ticks | Per 144-request fleet | One fleet total |
|---|---:|---:|---:|
| Original cold semantic search | 780,595 | 1,260,336 | 2,040,931 |
| Cold search with discovered identities | 805,736 | 1,183,105 | **1,988,841** |
| Renamed control 1 | 801,500 | 1,261,174 | 2,062,674 |
| Renamed control 2 | 800,893 | 1,260,336 | 2,061,229 |
| Renamed control 3 | 801,500 | 1,263,652 | 2,065,152 |
| Shared catalogue without source learning | 979,848 | 8,171 | **988,019** |
| Shared catalogue with discovered identities | 997,075 | 8,171 | 1,005,246 |

The learned cold search saved **52,090 ticks overall** on the first fleet. The cheapest implementation built the original semantic catalogue once and indexed the requests. Filtering also removed 860 candidate executions during catalogue construction, but its added costs exceeded that saving by **17,227 ticks**. Both indexed services then had identical recurring costs. Costs are declared logical units, including observation, storage, method code, independent checking and result receipts. No wall-clock advantage follows. [Itemized invoices](evidence/invoices.json) · [Frozen tariff](TARIFF.md)

## Reproduce

```sh
python -m experiments.distinction_012a.replay
```

The replay checks the original archive hashes, rebuilds the learned artifacts before target allocation, reseals the searches, independently verifies every result and compares deterministic evidence byte for byte. The experiment establishes one bounded form of self-improvement in a supplied meta-language. It does not establish that the learner invented the identity-discovery mechanism. The trusted instrument and learner are separate Python components in the offline driver. A separate administrative authority was outside this protocol. Independent-family CEI evaluation remains **NOT_RUN**. [Protocol](PROTOCOL.md) · [Claim ledger](claim_ledger.json)
