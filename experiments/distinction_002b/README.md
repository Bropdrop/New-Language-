# DISTINCTION-002B — a second representation extension

Knowing every cyclic pair mismatch count and the number of consecutive triples of ones still leaves a two-step population ambiguous. Two six-cell states have identical starting measurements and different targets. An additional signed count of initial-state motifs separates them. The frozen predictor has zero errors on **8,190 development states** (lengths 1–12) and **122,880 reserved states** (lengths 13–16).

This development investigation used a deterministic certificate search and a mathematical derivation with bounded enumeration. Both the world and the method of proposing measurements were available during development. Experimental model calls and paid inference calls were both zero. The future blinded model study remains proposed.

## Calibration before task selection

At fixed length `n ≥ 1`, write `W = sum x[i]`, `D_d = sum (x[i] != x[i+d])`, and `C_d = sum x[i]x[i+d]`, always modulo `n`. The representation `Phi` supplies `W` and all mismatch counts through `floor(n/2)`. Reduce displacements modulo `n`, using `D_0 = 0` and `D_d = D_(n-d)`. Summing the bit identity `a XOR b = a + b - 2ab` gives `C_d = W - D_d/2`. The initial representation here is `R1 = (Phi, T111)`, with `T111 = sum x[i-1]x[i]x[i+1]`.

For any three-input Boolean rule `g(l,c,r)`, its unique multilinear polynomial over the integers has one coefficient `q_S` for each subset of the three positions. Inclusion–exclusion gives `q_S = sum_{U subset S} (-1)^(|S|-|U|) g(1_U)`. Summing the constant, singles, adjacent pairs, outer pair and triple over the ring gives

```text
W(next) = q_empty*n + (q_l+q_c+q_r)*W + (q_lc+q_cr)*C1 + q_lr*C2 + q_lcr*T111.
```

This holds even when offsets coincide on a short ring. Thus R1 determines the one-step population for every three-neighbour rule. Changing only that rule cannot produce the required obstruction. The executable calibration checked **256 rules × 256 eight-cell states = 65,536 cases**, with zero failures. Rule bit `l + 2c + 4r` gives the local output. The independent replay uses explicit finite differences and compares the digest of all 256 coefficient rows as well as the predictions. This is elementary Boolean algebra, with no historical priority claim.

## Development search and freeze

The selected world applies `l XOR (c OR r)` synchronously and predicts the population after **two** updates. The search visited increasing lengths and unsigned words, displaying bit zero at the left. It kept the first state for each R1 class and stopped on the first disagreement. The numbers visited at lengths 1–6 were 2, 4, 8, 16, 32 and 14. The declared three-step fallback was unnecessary.

| Initial | After one update | After two | W | (D1,D2,D3) | T111 | f2 | Predicted and actual target |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: |
| 110100 | 100111 | 011100 | 3 | (4,4,2) | 0 | 0 | 3 |
| 101100 | 101011 | 001010 | 3 | (4,4,2) | 0 | −1 | 2 |

The second ring is a rotation of the first ring's reversal. R1 assigns the same value to both. No function of R1, irrespective of its complexity, can give both correct targets. The different values of f2 prove that it supplies information absent from R1.

Calibration was committed first (`b34b6d9`), followed by the search protocol (`c37bdd4`). The proposal, development evidence and hash were committed and pushed at `daca8e4` before opening the two-step reserved evaluation. The SHA-256 of the exact submitted JSON bytes is `12d7fe46efe19bdf21079f31ee618cbc1d87906319b8213203a74469013468d5`. The reserved pass used the first frozen proposal and passed on its first run. These are reserved sizes in the same known world family. Earlier milestones already used these lengths for other tasks. See the [protocol](protocol.json) and [freeze](freeze.json).

## Measurement and derivation

Let `N(s)` count starting positions at which the cyclic initial ring matches the motif `s`. Each `?` matches either bit and still occupies one offset. Overlapping matches count separately, including those crossing position zero. On a short ring, two references to the same position read the same initial bit.

```text
f2 = 2 N(1000) − 4 N(11000) + 2 N(11?00) − N(1?00) + 2 N(1?000)
W(after two) = 2 C1 + C2 − 3 T111 + f2
```

This is **one scalar measurement with five fully charged motif terms**. The certificate establishes information gain for the scalar. Individual motifs are components of its definition. Their necessity, a globally shortest expression and reuse on other targets remain open.

For the derivation, take a five-cell window `a,b,c,d,e`. Apply the Boolean rule to each of its three internal triples, then once to the three resulting bits. This gives the two-step output at the centre. Enumerate the 32 possible ways to complement a subset of the five input coordinates before computing the multilinear polynomial of this local truth table. Translate each product to a motif count. Expand terms supported on singles, pairs or three consecutive positions into their R1 coordinates. Combine identical remaining translated motifs. The protocol ranks by residual motif count, number of constrained cells, number of old predictor terms and polarity mask.

The selected mask is 28, so write `C=1−c, D=1−d, E=1−e` in the following local polynomial (these capital letters here denote complemented bits). Integer finite differences give

```text
a + b + C − 2ab − 2aC − 2bC + 4abC − CDE
          − bDE + 2abDE + 2aCDE + 2bCDE − 4abCDE.
```

In the first line the sum of `abC` is `C1−T111`. The sum of `CDE`, the count of three consecutive zeros, is `n−3W+2C1+C2−T111`. Substitution and cyclic translation of the single and pair terms reduce the line to `2C1+C2−3T111`. The five products on the second line give the five signed motifs. This establishes the identity at every positive ring length by summing a local Boolean identity over positions.

The verifier reconstructs all 32 candidates by a separate inclusion–exclusion implementation. It also checks all 32 five-bit neighbourhoods directly after aligning each motif at offset zero. Specifically, it constructs an integer function `H` on four-bit windows and checks that the local output minus the aligned prediction density equals `H(bcde)−H(abcd)` on every five-bit word. These differences cancel around every ring. The potential and local case count are archived in the [independent receipt](verification.json). The written argument and finite checks have no proof-assistant compilation.

All 31 lower-ranked candidates are archived with full terms, ranking and provenance from the same derivation. Ranking eliminates them from selection. It does not refute their algebra. The selected feature and predictor occupy 61 and 40 canonical JSON bytes, respectively, with five motif terms, 20 constrained cells and four predictor terms. The complete submission is 347 bytes. The archived direct baseline unrolls the local rule into a count expression of 171 bytes with nine cell leaves. Two-pass simulation shares intermediate cells and requires two rule applications per position. The description sizes depend on the chosen languages. They establish neither minimality nor a computational advantage. See the [candidates](candidates.json), [full baseline](development.json) and [frozen definition](proposal.json).

## Exact evaluation and ceilings

Each length contributes exactly `2^n` states. Both implementations computed the full trajectory, measurements and prediction for every state. A per-length SHA-256 binds the ordered canonical JSON observations, each followed by LF. For each length and representation the records give the number of classes, ambiguous classes and best possible number correct under uniform input. The six-cell records also include every class's outcome histogram. The optimum is the sum, over classes, of the largest frequency of any one target in that class.

| Representation at length six | Classes | Ambiguous | Maximum correct | Accuracy |
| --- | ---: | ---: | ---: | ---: |
| Phi | 13 | 1 | 58 / 64 | 90.625% |
| R1 | 13 | 1 | 58 / 64 | 90.625% |
| R2 = (R1, f2) | 14 | 0 | 64 / 64 | 100% |

The ambiguous R1 class has six states each with targets 2 and 3. At length 16 the corresponding ceilings are 42,832, 46,536 and 65,536 out of 65,536. R2 has zero ambiguous classes at **every** evaluated length. The submitted predictor made zero errors on all 131,070 inputs. See the [development census](development.json) and [reserved census](reserved.json).

## Costs and controls

| Phase, per implementation | Oracle queries | Oracle cell updates | T111 reads (proxy) | Pair comparisons (proxy) | f2 evaluations | f2 literal reads (proxy) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development witness search | 76 | 684 | 1,026 | 732 | 0 | 0 |
| Certificate replay | 2 | 24 | 36 | 36 | 2 | 240 |
| Development certification | 8,190 | 180,228 | 270,342 | 489,696 | 8,190 | 1,802,280 |
| Reserved certification | 122,880 | 3,751,936 | 5,627,904 | 14,073,856 | 122,880 | 37,519,360 |

The runner and verifier each incur their own replay costs. The two-step algebraic derivation also used 32 local table rows, 128 local rule applications, 32 polarities and 2,560 coefficient subtractions. Calibration evaluated 524,288 local outputs for 65,536 population comparisons. Rejected control attempts have separate work records. Portable operation counts omit interpreter overhead, digesting, histogram maintenance and memory. Model and paid inference calls were zero throughout.

The controls refute a Phi-equal pair with unequal T111, a false target, a renamed T111 and the 002A alternate `U = N(011)+N(110) = 2C1−2T111`. The predictor `3+f2` fits both witnesses but misses 6,764 development states. Keeping only `N(1?00)` separates the same witnesses, yet its extended representation is still ambiguous at lengths 8–12. Its witness-fitting predictor misses 7,843 development states. The verifier rejects a fabricated perfect score, an omitted reserved size and a changed frozen submission. Both implementations reject oracle access and raw-cell prediction terms and report an exceeded work budget before evaluation. See the [control records](controls.json) and [claim ledger](claim_ledger.json).

## Reproduction and contract

From the repository root with Python 3.10+ and the standard library, run

```bash
bash experiments/distinction_002b/reproduce.sh
```

The script checks the three manifests, independently replays committed 002B evidence, regenerates every computed 002B record in a temporary directory, verifies the regenerated records and runs the controls. Each deterministic output must match the archive byte for byte. To run the stages separately, use

```bash
out=$(mktemp -d)
mod=experiments.distinction_002b
python -m "$mod.calibrate" > "$out/calibration.json"
python -m "$mod.develop" "$out"
python -m "$mod.run" "$out"
python -m "$mod.verify" "$out"
python -m "$mod.checks" "$out"
```

The versioned contract `DISTINCTION-002B/1` accepts integer-weighted lists of raw-state motif counts and a linear predictor over fixed-domain constants, W, cyclic pair counts or distances, T111 and f2. `one` denotes scalar 1. `n` denotes the length. Feature terms can read only initial cells. The closed predictor vocabulary excludes state and trajectory access. The wire format admits up to 127 motif terms of width 1–7, up to 16 predictor terms, integer coefficients of magnitude at most 4,096 and at most 250,000,000 constrained-cell visits in one full pass. The reserved entry point checks the proposal and protocol against the committed freeze before interpreting the proposal.

The generator uses bit masks and cyclic rotations. The verifier enumerates cell lists, computes the synchronous update itself, counts overlapping motifs in cyclically extended strings and replays the fixed domains independently of the reported lengths or scores. It imports neither the runner nor the discovery or calibration implementation. The code distinguishes invalid input, a refuted claim, resource exhaustion and finite verification. The scientific archives of the earlier experiments retain their original bytes.
