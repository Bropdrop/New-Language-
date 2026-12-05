# DISTINCTION-011D · Inferring how a concept applies in a new environment

The investigator learned the relationship between two raw sensor pins and its inherited accumulator from aggregate readings. Without a starting calibration, no single permitted query identified the relationship. At most three adaptive observations identified every one of the **16 possible Boolean sensor tables**, at a worst-case extra price of **15 ticks**. Keeping all compatible interpretations also exposed settings in which a transfer had to be refused. [Protocol](PROTOCOL.md) · [Proof](THEOREM.md)

## What was unknown?

The original 64 graph observations admitted four complete 011B source descriptions, computing either count or count plus one. The new sensor supplies a sequence of two-pin settings. One fixed unknown Boolean function maps each setting into the bit consumed by the source operation. The investigator enumerated all 64 joint interpretations and constructed 76 stimulus sequences using repetition and concatenation. A 77th probe reads the existing source port. The instrument discloses one numeric result per purchase. The selected environment, sensor truth table, source seed and target labels stay private during planning. [Frozen public model](evidence/model.json) · [Actual receipts](evidence/sessions3.json)

In one unanchored session the investigator drove raw setting **0** and read **0**, drove **1** and read **1**, then drove **2, 3, 3** and read **1**. The final posterior contained exactly (source 218, table 6) and (source 290, table 6). Both described the same executable relationship: the sensor produces one when the pins differ. The investigator could release the relationship while preserving both source descriptions. On the alternative first reply of **1**, it instead drives **1, 1**; the parity of that reading resolves the hidden source offset. [Adaptive trees](evidence/plans3.json)

When setting 3 was forbidden, tables 0 and 8 with the same source description had identical authorized readings and different bits at setting 3. Both policies returned this counterexample and withheld the table. A request asking whether permutation of a fixed four-symbol stream preserves the reading was already unanimous and needed no extra probe. The zero-address dispatch request could be settled without identifying the entire table. [Certificate scopes](THEOREM.md)

## One query versus three

Each arm served the same 1,024 reset sessions: 64 joint assignments × four requests × two instrument permissions × two starting-calibration conditions. The four requests covered the table itself, the full dispatch decision over all 4,096 six-symbol streams, one dispatch address and a permutation invariant. The source anchor in the calibrated condition was actually read and billed in each session.

| Full fleet | One-query cap | Three-query cap |
|---|---:|---:|
| Correct releases | 640 | 768 |
| Incorrect releases | 0 | 0 |
| Explicit refusals | 384 | 256 |
| Extra observations, excluding 512 paid anchors per arm | 384 | 896 |
| Posted price of extra observations | 3,456 | 4,544 |
| Fully charged fleet cost | 11,523,501 | 14,708,933 |

The adaptive policy gained 128 releases: all 64 unanchored, open-access table requests and all 64 corresponding full dispatch requests. The remaining 256 refusals involved a permanently unobservable pin setting. An independent verifier reconstructed every target, attainable reply, exact posterior, released value and refusal. It checked tree optimality with a separate bounded feasibility algorithm. These are exhaustive counterfactual sessions in one supplied development class. [Audit](evidence/audit.json) · [Independent proof work](evidence/proof_work.json)

## Did cheaper measurements pay for the machinery?

On the predeclared matched subset, both policies certified all 64 anchored, open-access relationship requests. The one-query policy constructed a length-15 fixture with symbol multiplicities 1, 2, 4 and 8. The two-query solution used two length-three fixtures, each extracting two truth bits.

| Equal-service charge | One-query cap | Three-query cap |
|---|---:|---:|
| Source anchors | 384 | 384 |
| Extra observation price | 1,152 | 768 |
| Fixed cost including planning, checking and installation | 7,334,759 | 7,604,703 |
| Variable cost per 64-session fleet, including receipts | 140,122 | 146,288 |
| **Fully charged total** | **7,474,881** | **7,750,991** |
| Modeled total for 100 fleets sharing the frozen plans | 21,346,959 | 22,233,503 |

The adaptive plan saved **384 instrument ticks** and cost **276,110 more ticks overall** on equal service. Extra posterior checks, longer receipts and their storage outweighed the smaller purchase price even in the variable costs. Both fixed and variable differences favor the single query in this subset under the declared tariff, so repetition alone cannot reverse the result. On the full fleet the more expensive policy also delivered more answers. These are deterministic implementation-specific cost proxies. [Complete invoices](evidence/invoices.json) · [Tariff](TARIFF.md) · [Host measurement](runtime.json)

## Reproduction and inspection

From the repository root with Python 3.11 or newer:

```bash
python -m experiments.distinction_011d.replay
python -m experiments.distinction_011d.inspect_bridge bridge
python -m experiments.distinction_011d.inspect_bridge bridge --replies 0 1 1
python -m experiments.distinction_011d.inspect_bridge bridge --access masked
```

The inspector exposes every remaining joint interpretation. A reply entered manually conditions a certificate; the experiment used a separate reset instrument for actual readings. The replay regenerates and checks the frozen plans before running the sessions, then compares deterministic records byte for byte. Fifteen negative checks exercise omitted interpretations, fabricated or incomplete certificates, unsupported releases, authority and spend limits, stale seals and uncharged verification. [Controls](evidence/controls.json) · [Preservation inventory](preservation.json)

The planner and reset instrument are separate trusted software components in one offline process. The implementation provides a narrow data interface and no adversarial sandbox. The two-pin interface, stationary truth-table language, scalar grammar and instrument contract were supplied. A context-sensitive sensor passed every available calibration but changed a dispatch answer on a descending stream. This experiment identifies and verifies relationships within the declared class. Autonomous invention of the class and independent-family CEI evaluation remain open; the latter is **NOT_RUN**. No independent families were generated or accessed, and no experimental model or paid inference calls were made.
