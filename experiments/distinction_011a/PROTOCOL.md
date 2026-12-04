# DISTINCTION-011A · Choosing among heterogeneous mechanisms

Freeze the protocol, public portfolio, worker, generators, release and costing contract before drawing one fresh 256-bit seed. Publish its SHA-256 commitment before observations. Freeze all 32-answer submissions before disclosing remaining answers, then all 64-answer submissions before opening task identifiers and evaluator reports. Each isolated worker receives an identical public library and only its own ordered row answers. It sees no generator, family name, slot, other task, cost outcome or verifier feedback. No retries or replacements. This is an offline development pilot. Independent-family CEI evaluation is NOT_RUN.

## Common interface and competing mechanisms

A row is an integer 0 through 63; position zero is the least significant bit and the first bit of a chronological stream. All sources request rows in increasing SHA-256 order of UTF-8 strings "011A/row/{x}", using unpadded decimal x. The inherited measurement is the number of active bits. A representation extension adjoins a separately executable measurement to that count.

| Family ID | Measurement description | Permitted Boolean readout | Total installed wire bits |
|---|---|---|---:|
| 0 | Population count | Arbitrary seven-bit acceptance mask | 9 |
| 1 | Final state of a three-state binary deterministic automaton, start 0; six successor trits in state-major, symbol-minor order, low trit first | Three-bit acceptance mask | 17 |
| 2 | Reachable vertex set from 0 in K4; assign the six input bits to a permutation of the lexicographically ordered undirected edges | Membership of vertex 3, optionally inverted | 13 |
| 3 | Minimum makespan on two identical processors for the active jobs; six weights in 1..3, encoded as low-trit-first weights minus one | Makespan at most an integer 0..9, optionally inverted | 17 |

Every wire includes a two-bit family tag. The automaton stores two bits per transition. Graph wiring uses a ten-bit lexicographic permutation rank. Packing uses a ten-bit weight-vector rank, a four-bit capacity and one inversion bit. Search the entire bounded portfolio. Report every applicable family and description count. Select first by wire size, then family, measurement ID and readout. Compute an explicit observed-row exclusion for every inapplicable family by greedily buying, from already observed rows, the greatest reduction in surviving distinct truth signatures, ties by smaller row. No truth queries are made for these checks. The code index and feature semantics are public.

## Three primary endpoints

1. For representation credit require an observed equal-count unequal-label pair, an explicit new measurement separating it, and sufficiency on all 64 rows of the pair (old count, new value) under arbitrary deterministic readout. At full coverage compare every joint fibre. On partial coverage report observational evidence only. Prefer a fitting program's measurement; when no executable fits, search the measurement portfolio for sufficiency of the joined representation. Break ties by measurement wire size (two-bit tag plus 12 transition bits or ten parameter bits), then family and ID. Retaining a raw label table as an unrestricted readout does not earn portfolio repair credit.
2. For certified executable repair require complete authenticated-by-interface coverage and independent agreement of the frozen program with all 64 bits. Report exact no-extension predictions separately from repairs that needed an observed distinction. If no program fits, supply a cover excluding every description of every mechanism and abstain. At cap 32, predictions are explicitly provisional; withhold release even if the surviving functions agree, and provide two arbitrary tables consistent with the observations that differ on an unobserved row.
3. Compare total cost with keeping all raw inputs as uncompressed addresses and their observed response bits. Use the same tasks, observations, verification and post-release horizon. Report the cost of abstention separately; also run an equal-service portfolio policy with an explicit raw fallback. The fallback never receives credit for a portfolio repair.

## Development allocation

Four fresh assignments per stratum, independently sampled with replacement within each stratum and then shuffled. Keep overlaps with any mechanism or duplicate draw. The investigator is never told the allocation distribution. The generators are:
- Chronological events: a uniformly chosen active bit, a suffix run counted since the last inactive bit, acceptance when that count mod 3 equals a uniformly chosen residue.
- Communications: random permutation of six switches on K4 links and a fair polarity. Determine whether a cut separates two fixed terminals.
- Scheduling: independent uniform weights 1..3 and capacity 3..6, with fair polarity. Determine feasibility of assigning selected jobs to two machines.
- Code validation: an independent uniform permutation of the eight three-bit payloads, accept exactly the associated three-bit check value in the second half. No codebook primitive in the portfolio.
Four separate fixed controls: constant true, odd population, the component of vertex 0 in the identity wiring has exactly two vertices, and equality of the two three-bit halves. Keep all failures. These are designer-selected development semantics. Anonymity to the worker is not independent family provenance.

## Observations, forecasts and audit

Run actual independent cap-32 and cap-64 sessions. At 32 freeze the chosen provisional full vector or abstention. Evaluate exactness of all 32 remaining answers as a unit. Include raw zero-on-miss and source-free whole-vector prior mode under the predeclared development distribution (integrate out code permutations, without revealing the source's sampled assignment). For the source-free reference the endpoint is the 32 reserved bits. Break ties by smaller packed integer (bit x corresponds to row x). Preserve intentional control outcomes separately. At full coverage the investigator must distinguish a contradiction in the representation, sufficient joint measurement and expressibility by the declared readout. No evaluator-supplied witness counts.

Record observations, full search and certificate costs, representation and program descriptions, installation, verification, 256 post-release reads per task and deployment code bytes. Tariffs are proxies. Report physical replay time and process memory separately. Numerical verification must use different implementations of automata, reachability and scheduling. Check the complete finite applicability matrix and recompute every measured endpoint. Include adversarial tests of false witnesses, false exclusion, forbidden programs, omitted cases and premature release. Freeze an identifiable public runner and scoring specification for a future custodian. Keep independent family count zero until separate signed and timestamped external custody, provenance, isolation and release are audited. Do not generate any externally withheld families in this project.
