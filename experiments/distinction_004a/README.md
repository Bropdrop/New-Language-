# DISTINCTION-004A · When the four-input representation loses information

**The investigator observed and repaired information loss in 8 of 8 fresh five-input worlds.** It observed 17 populations per world, all on length-14 rings. In each fresh world two of the first six states agreed on every inherited measurement and produced different populations. The investigator then synthesized a weighted cyclic motif count from the disclosed populations. Every frozen predictor passed both exhaustive evaluation and a separate algebraic certificate. All three predeclared controls required only inherited measurements. [Protocol](PROTOCOL.md) · [Per-world evidence](evidence/verification.json) · [Claim ledger](claim_ledger.json)

003D remains the baseline for one fixed deterministic translation-invariant **four**-input table, exact observations and one synchronous update. Nine queries suffice there. Tables 12 and 48 establish the need for a ninth query after that particular eight-query prefix. Global optimality remains open. Here the neighborhood grows to **five** consecutive cells. The eight fresh tables were drawn without behavioural screening. Each kept its own table at every length. [003D baseline](../distinction_003d/README.md) · [Allocation and draw dispositions](evidence/allocation.json)

## One observed failure and its repair

On fresh draw 5 (table 1873507950), the investigator queried `00000000011001` and `00000000010011`. Both have n=14, W=3, D₁…D₇=(4,6,4,4,6,6,6), T111=0, f2=2 and (M(11?1), M(1?11), M(1111))=(0,0,0). Their observed next populations were **8 and 6**. Any function of these shared measurements returns the same answer on both states, so it must miss at least one target.

The investigator selected the following measurement of the initial ring. M counts overlapping forward cyclic matches, with position zero displayed at the left and `?` matching either bit.

```text
g = 2 M(11??1) + M(1?1?1) + M(1?111) − 3 M(11111)
next population = 3 W − C2 − 2 C3 − 3 T111 + 3 M(1111) − C4 + g
```

The new measurement takes values **2 and 0**. The remaining terms contribute 6 for both states. Each C_d is the cyclic count of ones at separation d and already follows from W and the mismatch counts. This is a world-specific extension assembled from seven published motif shapes. [Disclosures, selected expressions and rejected candidates](evidence/transcripts.jsonl)

## Procedure and measured outcomes

| Outcome | Result |
| --- | --- |
| Diagnosis | 8/8 observed full-key collisions in fresh worlds. 0/3 in controls. The investigator recorded a pair or null before receiving its second batch. |
| Construction | All 8 fresh submissions defined a separating feature with 4–6 nonzero motif terms. The 3 controls used only inherited terms. Complete fresh feature definitions occupy 50–77 bytes in compact JSON under the published interpreter. |
| Prediction | Each of 11 submissions passed 32,766 development states (lengths 1–14) and 98,304 reserved states (15–16), for 1,441,770 world–state predictions and zero errors. |
| All-length certification | The frozen expression for each of the 11 tables matched its independently derived cyclic polynomial. The argument below applies at every positive initial ring size for one synchronous update. |
| Failures and resources | 1,631 inconsistent systems and 17 systems outside the integer coefficient contract were rejected. 11 systems were accepted. No failed terminal submission, budget exhaustion or retry. |
| Planning | 16,384 public states, 978 full-key fibres, 15,406 reference differences, 5 distinct nonzero contrasts tested, rank 3. The six diagnostic endpoints had design rank 6. Eleven additional independent rows raised it to 17. Planning used zero target observations and 3,839,651 elimination-cell updates. |
| Observation and fitting | 187 population disclosures in total. Fitting tried 1,656 systems in the fresh worlds and 3 in the controls, using 2,514,335 elimination-cell updates. These counts are work proxies. |
| Evaluator | 21,626,902 local table lookups in exhaustive scoring. The independent checker also replayed all disclosed targets, every attempted fit and the public schedule, and checked 32 local inputs per world for the algebraic certificate. |

The old-only controls recovered parity on four consecutive cells, XOR at distance four (2W−2C4), and the inherited nonlinear fixture (2C1+C2−3T111+f2). These controls distinguish a genuinely missing measurement from an available measurement that a narrower regression might overlook. No investigator received a table, local transition or reserved response. The staged investigator was trusted code on the same host. Its inputs and imports are auditable. A hostile-process sandbox or a blinded model study would require separate isolation. Experimental model calls and paid inference calls were both zero. [Observation broker](collect.py) · [Investigator](investigator.py) · [Independent checks](verify.py)

## Why the certification extends beyond enumerated lengths

Write z₀,…,z₄ for the five input bits in forward order. Any Boolean table is its unique multilinear polynomial on the cube. Starting with the 32 table values indexed by support masks, for each bit j subtract the entry without j from every entry containing j. This computes the Möbius coefficients. Summing those coefficients over submasks of each local input must reconstruct the table's value. The independent verifier checks all 32 reconstructions for each fixed table.

Summing a monomial over all initial positions makes translations of its support equal by reindexing the cyclic sum. Shift its leftmost constrained position to offset zero. The empty support gives n and a singleton gives W. For spans d=1,…,4 there are 2^(d−1) remaining support shapes per span, according to the free interior offsets. Thus there are 17 grouped columns. Ten are the published nine plus C4, and seven are the new candidate motifs. The old f2 can also be expanded into these columns by substituting (1−z) for every required zero in its definition. This explains why a design with 18 supplied columns can have rank 17 and why different coefficient lists can represent the same function.

The certifier expands the **actual submitted predictor**, including f2 and the complete definition of g, by this second method. It compares the integer coefficient at each normalized support with the independent table expansion. Equality term by term proves equality after cyclic summation for every positive length. Offsets may coincide on short rings: substitution of the same cell for different z variables preserves the local identity, and shifting a cyclic sum still preserves its value. The written implication and the per-table coefficient checks are distinct from the finite all-state replay. The coefficient source accessed table bits only after the transcripts were frozen. [Independent algebra and measurement code](audit.py)

The rank-three contrast result concerns length 14 and the full inherited key. A null witness there gives no general all-length diagnosis for arbitrary five-input tables. Each control's stronger old-only result follows from its own verified identity. The pilot examines eight draws from a nested family of 2³² tables. It neither estimates a reliable success rate for that family nor establishes transfer to unrelated dynamics. Minimal query count, minimal description, speed advantage, autonomous grammar invention and blinded discovery remain open.

## Reproduce

From repository root with Python 3.12 and GNU sha256sum:

```sh
python -m experiments.distinction_004a.reproduce
```

The command verifies the 175-file starting inventory and the milestone manifest. It rebuilds the schedule, reopens the original allocation, replays the disclosures and fitting in separate staged processes, and compares regenerated transcripts and proposal hashes byte for byte. It then executes the public predictors and independently recomputes the complete scores, certificates and negative controls. Temporary files stay outside the archives. The controls falsify a label, omit f2 from a collision key, rename an inherited measurement, attempt oracle access, fit both witness endpoints with a false predictor, omit reserved cases and alter frozen evidence. [Controls](evidence/controls.json)

The protocol was committed at `6ce91cc`, public schedule and scientific code at `e1e0007`, salted allocation commitment at `0a987d8`, and all 11 terminal submissions at `ac33b1d`. Reserved scoring and opening the allocation followed the joint freeze. All tracked files from starting main `9f0220a` are covered by the preservation inventory. [Public schedule](evidence/plan.json) · [Freeze](evidence/freeze.json) · [Starting inventory](baseline.sha256)
