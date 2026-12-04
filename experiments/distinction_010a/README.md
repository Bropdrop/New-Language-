# DISTINCTION-010A · Autonomous representation choice

Which objects can a learner safely treat as the same? On twelve fresh eight-object tasks the investigator found a contradiction in counting input bits, learned a replacement using two to five classes, and proved that any sufficient code needs at least that many classes. Five tasks selected a decision tree and seven a dense table. All twelve encoders also merged at least one pair that the original representation distinguished. Their partitions therefore changed which information survived. [Source submissions](evidence/sources.json) · [Finite proof](THEOREM.md)

For example, objects 001 and 100 each have one set bit. In block 0 their observed answers in context 0 were 0 and 1. The learned codes for objects 000 through 111 were `0 1 1 2 2 1 3 0`. The learner retained four classes, including a single code for 000 and 111. Six pairs of observed responses certify that all four classes are needed. Its executable encoder occupied 20 bits. Four fixed controls recovered one class for a constant, four for Hamming weight, two for the low bit and eight for identity. [Observed witnesses and complete codes](evidence/sources.json)

## Did the codes help on different decisions?

The source task predicted responses of individual objects. A target batch asked eight reachability or matching questions. Edges depended on relations between objects. All outcomes in a batch had to be correct before certification for a provisional success. The investigator could buy two individual outcome bits. All twelve policies for each batch were frozen before opening the answers. The independent checker derived both graph objectives separately and reconstructed optimal decisions over all 4,140 partitions and the overlap alternative. [Protocol](PROTOCOL.md) · [Frozen policies](evidence/schedules.json)

| Policy | Preserved relation /48 | Redrawn /24 | Nontransitive /24 | All exact /96 | Probes | Total ticks |
|---|---:|---:|---:|---:|---:|---:|
| Learned encoder | 48 | 4 | 24 | 76 | 95 | 11,567,328 |
| Raw observations | 48 | 4 | 24 | 76 | 95 | 11,556,530 |
| Permuted encoder 0 | 4 | 1 | 24 | 29 | 95 | 11,580,512 |
| Permuted encoder 1 | 4 | 0 | 24 | 28 | 95 | 11,580,768 |
| Permuted encoder 2 | 1 | 0 | 24 | 25 | 96 | 11,581,586 |
| Permuted encoder 3 | 2 | 0 | 24 | 26 | 97 | 11,581,380 |
| Source-free, priced probes | 4 | 0 | 24 | 28 | 13 | 11,533,256 |
| Source-free, maximum expected accuracy | 21 | 9 | 24 | 54 | 192 | 11,536,772 |
| Learned, direct | 48 | 4 | 0 | 52 | 0 | 145,221 |
| Raw, direct | 48 | 4 | 0 | 52 | 0 | 134,423 |
| Source-free overlap, direct | 1 | 0 | 24 | 25 | 0 | 124,591 |
| Source-free topology, direct | 0 | 0 | 0 | 0 | 0 | 125,849 |

Of the learned policy's twenty refutations, twelve concerned routes and eight concerned matching. All were on independent redraws. On shared relations it solved 24/24 of each structure even in the zero-probe arm. Its success on the nontransitive condition used a supplied alternative hypothesis and probes. The direct learned code alone solved 0/24 there. The independent checker confirmed all 1,152 final vectors after charging for every correction. The twelve blocks are the paired units. [Per-block scores, counterexamples, costs and checker scope](evidence/report.json)

## What did constructing the representation buy?

Source access helped prediction on preserved relations. The raw-response control made identical predictions and bought the same probes as the fitted encoder in every batch. The twelve compiled encoders occupied 203 bits in total, against 288 raw bits. The fitted policy nevertheless cost 10,798 ticks more than raw memory. Both paid 10,944 ticks for 288 source observations. Source proof records, installation, construction, implementation bytes and independent verification enter the comparison. The exhaustive planner dominated both adaptive invoices. The cheapest learned strategy cost 145,221 ticks against 124,591 for the cheapest implemented source-free deployment. The source-free maximum-accuracy reference optimizes prior expected exactness under the probe cap. The priced reference optimizes probe and correction charges. The full invoices include both planning and certification. [Tariff](TARIFF.md) · [Cost components](evidence/report.json)

## What was supplied?

The learner discovered the partition and produced its executable definition. The researchers supplied equivalence grouping, the table/tree interpreter, input coordinates, the candidate relation prior, the edge interpretation and both target objectives. A source worker saw only ordered response bits. A target worker saw its assigned memory and public predictive quantities; evaluator-only code and the seed were absent from its staging directory. This is an audited software interface between trusted offline programs. The host account could read the repository. The experiment supplies neither an adversarial sandbox nor independent family custody.

Both target generators were designed here. The results concern structurally different development tasks with an explicitly supplied semantic link. Invention of the underlying representation mechanism, transfer to independently withheld families and a general economic or speed advantage remain open. The independent-custody protocol applies before any qualifying evaluation. [Custody requirements](../distinction_006c/FUTURE_EVALUATION.md)

## Reproduction

From the repository root on Linux with Python 3.12, run

```sh
python -m experiments.distinction_010a.replay
```

Add `--runtime /tmp/010a-runtime.json` for phase wall times, peak parent RSS and maximum individual child RSS. Simultaneous workers make the latter different from total fleet memory. The replay verifies archive manifests, stages the original workers, rebuilds every submission, compares all deterministic records byte for byte and exercises nine adversarial controls. Physical measurements vary by machine. [Controls](evidence/controls.json) · [One local replay](runtime.json)

The baseline was `bac009cc6b178d81a889a8ca6f5a47ae638fb469`. Of 872 starting files, 870 retain their original bytes. Two entry guides were updated. All historical scientific archives are included in the preservation inventory. The design froze at `88560f0`, allocation commitment at `03cc175`, source decisions at `73c1ff8` and target policies at `a214be1`. No experimental model or paid inference calls were made. [Preservation inventory](baseline.sha256) · [Claim ledger](claim_ledger.json)
