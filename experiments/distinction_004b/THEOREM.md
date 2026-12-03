# The global contrast space for five consecutive inputs

## Definitions and family assumption

Let X be the union of all positive-length binary rings. Positions wrap modulo the initial length n. For a pattern p over 0, 1 and ?, M(p) counts all cyclic starting positions matching the specified bits, including overlaps. Offset zero is the displayed left end. Write W for population, D_d for the count of unequal cells at separation d, and C_d for the count of pairs of ones. The full inherited key is

    K = (n, W, D₁,…,D_floor(n/2), T111, f2, M(11?1), M(1?11), M(1111)).

Here T111=M(111), and f2=2M(1000)−4M(11000)+2M(11?00)−M(1?00)+2M(1?000). Define

    B = (n,W,C1,C2,C3,T111,M(11?1),M(1?11),M(1111),C4)
    F = (M(11??1),M(1?1?1),M(111?1),M(1??11),M(11?11),M(1?111),M(11111)).

Every component of B is available from K. In particular, 2C_d=2W−D_d follows by summing x[i]+x[i+d]−2x[i]x[i+d]. Reduce d modulo n, set D₀=0 and use D_d=D_(n−d). The larger displacements and f2 stay in every equality test.

Fix **one** deterministic translation-invariant Boolean table T on five consecutive inputs for all lengths. The target is exact population after **one** synchronous update. Input j has table-index weight 2^j. For support S⊆{0,…,4} the multilinear coefficient is

    c_S = Σ_{U⊆S} (−1)^(|S|−|U|) T(1_U).

On input with support A, summing c_S over S⊆A recovers T(1_A) because the multiplier of T(1_U) is (1−1)^(|A|−|U|) for U⊆A with the empty difference contributing one. Sum the monomials over cyclic starting positions. Translating a support preserves its sum, so normalize each nonempty support by subtracting its smallest index. The possible normalized supports consist of the empty set, singleton, and all shapes with both endpoints and separation 1 through 4. There are 1+1+1+2+4+8=17 shapes. They are exactly the ten B and seven F terms. Thus Y_T=β·B+θ·F with β,θ independent of n. A support with endpoints 0 and 4 has only one translation in this five-input window. In the displayed order the seven θ coefficients are c at support masks 19,21,23,25,27,29,31. Repeated offsets on small rings simply substitute the same cell into the cube identity. Cyclic translation still permutes all n starting positions.

## The all-length upper bound

Put v=(1,1,−2,1,−1,−1,2). Expanding f2 gives

    f2 = H(B) + 2 v·F
    H(B) = 3W − 4C1 − 3C2 − 3C3 + 6T111
           + 4M(11?1) + 3M(1?11) − 6M(1111) − 2C4.

One way to derive this is to write p as a product of z_j at each required one and (1−z_j) at each required zero. For each subset of required zeros include its union with the required ones with sign (−1) to the subset size. Normalize each resulting support by translation and add the five weighted polynomials. The ten coefficients in B order are (0,3,−4,−3,−3,6,4,3,−6,−2) and the other seven are (2,2,−4,2,−2,−2,4). The checker independently reconstructs these coefficients from the 32 local values of the signed expression. [Expansion certificate](evidence/verification.json)

Let D_n be the rational span of F(a)−F(b) over same-K pairs of length n. Write D_* for the span of their union over all positive n. Each such pair has equal B and f2, so v·(F(a)−F(b))=0. Therefore

    D_n ⊆ D_* ⊆ v⊥,       dim D_* ≤ 6.

This argument applies without any upper bound on n. In particular the seventh coordinate cannot supply a seventh independent direction even on arbitrarily large rings.

## Attaining the bound with actual pairs

The public generator takes one reference per full-key fibre at each length. Every difference F(x)−F(y) in that fibre equals the difference of the two reference differences. Thus those differences have the full within-fibre span. Cyclic rotation permutes the starting positions in all K and F counts, and also in Y_T. Every contrast can be realized by the least rotations of its endpoints. The generator enumerates rotations only up to that equivalence. It keeps reflections as distinct candidates. The independent verifier instead visits every displayed binary string at lengths 14 and 15, recomputes the full key, and checks the first independent pairs in lexicographic order. A nonrepresentative duplicates the reference difference of its earlier least rotation.

In 004A motif order the mixed design has rows

    (1, 0, 0,−1, 0, 0, 0)
    (0, 1, 0, 0, 0, 1, 0)
    (1,−1, 0, 1, 1, 0, 0)
    (0, 0, 0,−1,−1, 0, 0)
    (1, 1, 1, 0, 0, 0, 0)
    (1, 1, 1, 0, 1, 1, 1).

The first three are exactly the published length-14 basis. The last three use length 15. Deleting the last column gives determinant −2. A separate basis drawn entirely from length 15 has determinant +2 on the same columns. Both are certified using actual equal-K endpoints. The length-14 census has rank three. The lower bound six therefore matches the universal upper bound, giving **D₁₅ = D₁₄ + D₁₅ = D_* = v⊥**. This is a written proof using a finite rank certificate. Enumeration through 15 by itself would only prove the finite ranks. [Endpoints, features and full keys](evidence/basis.json)

## Diagnostic theorem and meaning of a null result

Observe both endpoints of each mixed pair in the same world. For each pair the population difference is θ·(F(a)−F(b)). The following are equivalent:

1. Every pair in the mixed schedule gives equal populations.
2. θ annihilates D_*, equivalently θ=t v for some rational t.
3. Y_T factors through K over **every positive initial ring length**.
4. Every pair in the length-15-only basis gives equal populations.

Indeed the rows span v⊥, whose annihilator is the line spanned by v. If θ=t v, then the inherited-only expression

    Y_T = β·B + (t/2)(f2−H(B))

works at every length. Factorization forces equality on every observed same-key pair, which closes the implications for either basis. When θ falls outside that line, some basis pair has different outcomes. A single such pair refutes every K-only predictor for that world. The inherited nonlinear control has θ=2v and illustrates why a null result permits nonzero θ. The test decides whether a K-only expression exists. Its labels need not identify β, t, a rule, or a repaired predictor.

Both schedules contain six pairs and twelve distinct endpoints. Hence **at most twelve** exact target observations suffice. Starting with 004A's six diagnostic observations for the *same table*, a null prefix requires at most six more. The procedure can stop at the first unequal pair. A null result on the original three pairs establishes sufficiency at length 14 alone. A partially completed enlarged schedule only certifies the comparisons actually completed and domains already spanned. The twelve-query bound is constructive. Global query optimality is open.

## An explicit failure missed by all length-14 pairs

Let T output one exactly on local input 11111 (unsigned table 2147483648). Its target is F₇=M(11111). Every basis contrast at length 14 has zero seventh component, so **every** length-14 full-key fibre has constant target. The six published labels are in fact identical to the six zero labels of the everywhere-zero table. At length 15 the final two states in the mixed schedule give

| Initial state | K = (n,W,D₁…D₇,T111,f2,M(11?1),M(1?11),M(1111)) | M(11111) |
|---|---|---:|
| `000111001011111` | (15,9,6,8,10,10,8,6,6,4,3,2,3,2) | 1 |
| `000101111001111` | (15,9,6,8,10,10,8,6,6,4,3,2,3,2) | 0 |

The two tables even agree on all ten individual labels before that final pair. This is a counterexample for those particular queries. It assigns neither a minimum query count to other schedules nor any additional successes to the archived pilot.

## Exact classification of the Boolean family

For pair i let hᵢ(w) be the count of local word w on its first endpoint minus that on its second. The observed difference is Σ_w hᵢ(w)T(w). Each of the 32 independent table bits chooses whether to add its column of differences. Split the columns into two halves of 16. For each half count partial assignments by their integer signature. Pair signature s on the left with −s on the right and multiply their multiplicities. This counts exactly once every Boolean table with equal observations on the chosen pairs. Projecting the signatures to fewer rows counts each prefix. The verifier independently uses the alternating-sum coefficients of 32 point-indicator tables, splits even and odd inputs, and adds signature multiplicities by dynamic programming. It also counts solutions to θ_j−v_j θ₁=0 for j=2,…,7 directly.

Consequently 4,195,762,176 tables have a length-14 obstruction, 95,365,620 pass every length-14 comparison but fail at another length (already at 15), and 3,839,500 factor through K everywhere. Their sum is 2³². These are counts of local truth tables, with different tables allowed to induce the same population function. No table labels were used to select the pairs. [Exact family counts](evidence/family.json)
