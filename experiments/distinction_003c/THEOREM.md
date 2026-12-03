# When a contrast basis detects information loss

## Finite-domain theorem

Let X be finite, R:X→S, and F:X→ℚᵏ. A fibre is the set of states sharing a value of R. Fix **one** deterministic target Y and assume there exist an arbitrary h:R(X)→ℚ and a single vector θ∈ℚᵏ such that

    Y(x) = h(R(x)) + θ·F(x)     for every x in X.

Let D be the rational span of all F(a)−F(b) from pairs in the same fibre. Write r=dim D. From this generating set select a basis of r vectors, retaining an actual pair (aᵢ,bᵢ) for each. This is possible by discarding dependent generators. The basis and its endpoints can be computed using only R, F and the domain.

**Theorem.** Y fails to factor through R on X if and only if some selected pair has different target values. Observing the distinct basis endpoints costs at most 2r target observations.

**Proof.** For any equal-R pair the h terms cancel, giving Y(a)−Y(b)=θ·(F(a)−F(b)). Equal outcomes on all basis pairs therefore put θ in the annihilator of their span. Explicitly, express any within-fibre contrast as a rational sum of basis contrasts. Applying the linear functional v↦θ·v gives the same sum of their target differences, hence zero. Every fibre has a single outcome. Assigning that value to each member of R(X) defines a function through which Y factors. Contrapositively, a failure somewhere implies a difference on a basis pair. Conversely, a differing outcome on even one equal-R pair directly witnesses failure for every predictor restricted to R. This last implication requires no target-class assumption. The union of r two-element endpoint sets has size at most 2r. Reuse one observation per distinct endpoint, including any already queried. For r=0 the generating contrasts are all zero, every within-fibre target difference vanishes by the assumption, and the empty basis needs zero observations. ∎

A fitted expression that agrees on the observed states does not establish the quantified assumption on X. The theorem provides a conditional diagnostic. It gives no general method to recover h on unobserved fibres. Numeric basis differences determine the restriction of the linear functional to D, leaving θ undetermined modulo D's annihilator in general. In the special full-dimensional case, numeric differences on a basis *can* identify θ by solving a nonsingular system. Detection alone does not submit a predictor or a verified repair.

**Adaptive version.** Given already queried Q⊆X, let D_Q be the span of **all** equal-R contrasts among Q. Include endpoints of different planned pairs and incidental pairs in the common prefix. Write r₀=dim D_Q. Check already observed equal-R outcomes first. If a witness exists, nothing further is needed. Otherwise, while D_Q is proper in D, some actual generating pair has a contrast outside D_Q. Query the missing endpoints and test all newly completed equal-R pairs. The selected pair had at least one missing endpoint. Completing it either witnesses failure or increases the observed rank by at least one. After at most r−r₀ such batches, at most 2(r−r₀) further observations suffice. If r₀=r, existing observations suffice. ∎

This requires a known complete domain or a certified spanning set, exact public measurements and rank decisions, access to either missing endpoint, and correct deterministic observations for the same fixed world. A batch must finish unless a genuine witness has already appeared. The quota must cover the missing endpoints and planning must be able to execute. A single remaining slot can be insufficient when a direction needs two new endpoints. Memory, search cost and oracle noise are outside the mathematical query bound.

**Converse for unrestricted rational coefficients.** Suppose the observed labels are constant within each observed fibre, with possibly different constants yₛ, and D_Q⊊D. Some actual equal-R contrast v lies outside D_Q. Extend a basis of D_Q by v and then to a basis of ℚᵏ. Define a rational linear functional to vanish on the original basis, take value one on v and vanish on the remaining added vectors. Its standard-coordinate vector is an admissible θ. For each observed fibre choose qₛ∈Q in it and set h(s)=yₛ−θ·F(qₛ). Choose h arbitrarily on unobserved fibres. Every observed point in fibre s has the same θ·F as qₛ because their contrast lies in D_Q. The constructed target matches **every observed label** and has a difference of one on the pair giving v. At least one endpoint was unobserved. An R-only target extending those labels is also possible. Thus span coverage is necessary for a guarantee of sufficiency against this unrestricted class, including along an adaptive equal-within-fibre transcript. Independent vectors spanning a proper subspace leave precisely this ambiguity. The construction need not describe a Boolean truth table. It supplies no minimum-query result for that restricted family. Shared endpoints, favourable initial observations and early witnesses can lower the 2r upper bound.

**Efficient spans.** Fix a reference c in each nonempty fibre. The identity F(a)−F(b)=(F(a)−F(c))−(F(b)−F(c)) proves that all reference differences span the entire within-fibre space. Each reference difference is itself an admissible contrast, giving the reverse inclusion. A certificate still needs both independence and coverage. Three independent contrasts in ℚ³ span the ambient space, so independence alone at rank three provides the upper bound on D as well.

## Four-input Boolean population theorem

Let x be a binary ring of positive length n, x[0] at the left. All offsets wrap modulo n. M(p) counts all starting positions whose cells match a 0/1/? pattern, with ? free and overlaps included. W=Σx[i]. D_d counts positions with x[i]≠x[i+d]. Full R2 contains W, D₁ through D_floor(n/2), T111=M(111), and

    f2 = 2M(1000) − 4M(11000) + 2M(11?00) − M(1?00) + 2M(1?000).

At fixed length n is known. On a union of lengths use **(n,R2(x))** as key. Set F=(M(11?1),M(1?11),M(1111)). All these sums are invariant under cyclic shifts by reindexing their starting position. The synchronous one-step population of a translation-invariant table has the same invariance. Consequently one representative per rotation orbit preserves the key, the public features and the label of every endpoint. Two states from the same orbit contribute zero. Every nonzero contrast is realized by its representatives and all representative pairs are actual state pairs. Reflection can interchange the oriented triples. We make no reflection identification.

Fix a four-input Boolean table T. Write tᵤ for the table bit at mask u, with bit j of u the input x[i+j] and bit 0 at the displayed left. For each support S⊆{0,1,2,3} let

    c_S = Σ_{U⊆S} (−1)^(|S|−|U|) t_mask(U).

Then T(z)=Σ_S c_S ∏_{j∈S} z_j. Indeed, on a local input with support A only S⊆A survive. The coefficient of t_U in the resulting sum is Σ_{U⊆S⊆A}(−1)^(|S|−|U|), equal to one for U=A and zero otherwise by the binomial theorem. This proves the expansion on all local inputs.

Sum the expansion over all starting positions i. Singles translate to W. A product of two cells translates to C_d=Σx[i]x[i+d], classified by their distance. Of the triples, supports {0,1,2} and {1,2,3} translate to T111; the two gapped triples have different orientations. The four-cell product gives M(1111). In the table below cₘ uses decimal support mask m.

| Cyclic term | Coefficient from the local table |
| --- | --- |
| n | a₀=c₀ |
| W | a₁=c₁+c₂+c₄+c₈ |
| C₁ | a₂=c₃+c₆+c₁₂ |
| C₂ | a₃=c₅+c₁₀ |
| C₃ | a₄=c₉ |
| T111 | a₅=c₇+c₁₄ |
| M(11?1) | θ₁=c₁₁ |
| M(1?11) | θ₂=c₁₃ |
| M(1111) | θ₃=c₁₅ |

Thus for **every** positive n and **one fixed table**

    Y_T(x) = a₀n + a₁W + a₂C₁ + a₃C₂ + a₄C₃ + a₅T111 + θ·F(x).

From |x[i]−x[i+d]|=x[i]+x[i+d]−2x[i]x[i+d], we get C_d=W−D_d/2. Reduce d modulo n, use D₀=0, and D_d=D_(n−d) by cyclic reindexing. Hence the first six terms are a function h of the published key. Full f2 is retained when deciding fibre equality even though this expansion gives it coefficient zero. When offsets coincide, evaluate the same multilinear identity on those repeated cell values. Products of repeated bits equal the bit and every starting position is still counted. The grouping by translation remains valid even when columns coincide at a small n.

For a nonempty support of size d there are 2^(d−1) positive and 2^(d−1) negative signs in the formula for c_S. Since the table entries are zero or one, |c_S|≤2^(d−1). The grouped absolute bounds in row order are (1,4,6,4,2,8,4,4,8). In the bounded submission language use g=θ·F, up to three signed width-four motifs, and a predictor with up to six old terms and unit g. Omit zero weights and omit g when empty. This fits the 16 terms per list, width ≤5 and coefficient magnitude ≤64. The claim concerns expressibility. Finite-data fitting or diagnostic queries alone need not recover this particular formula.

Here D⊆ℚ³ so r≤3. At any stated query domain a completed contrast basis needs at most six observations for diagnosis within that domain. The seed tables used in earlier experiments play no role in the derivation.

## What six length-14 observations decide for all lengths

The independently checked length-14 endpoint pairs generate rows (1,0,0), (2,−2,0), (1,0,1). Their determinant is −2. If all three population differences vanish for the **same** table, then θ is in the nullspace of this invertible matrix and θ=0. The displayed six-old-term expression now computes the population on full R2 and known n for *every positive n*. Conversely, every nonzero θ gives at least one nonzero length-14 target difference, which precludes such factorization on the all-length domain. A nonzero θ need not yield a failure at every length. The argument also works with three independent equal-key contrasts collected across several lengths if the table is fixed and each pair is internal to its length. Different tables carry different θ and their labels cannot be combined into one certificate. [Six endpoints and minors](evidence/bases.json)

This is a written general proof using elementary linear algebra, a Boolean expansion and a finite rank certificate. The executable checks support its premises. It has no proof-assistant compilation or historical-priority claim.
