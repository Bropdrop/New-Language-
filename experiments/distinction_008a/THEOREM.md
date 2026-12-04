# What can be known before a purchase?

Consider a nonempty set of feasible common futures. A site chooses one of two immutable backends, E or A, for n streams of h tasks. A task and all its costs are exogenous to that choice. Both backends must issue the same exact release under the validated world contract. Let D(w)=E(w)−A(w), including all backend costs, and let l≤D(w)≤u for every feasible future w. A dominates nowhere economically if u<0. At u=0 there is no strictly profitable purchase, but a tie may be feasible. At u>0 a ceiling alone gives no profitable witness.

### What can a signal buy?

A signal may be perfect, randomized, biased or expensive. Its only allowed use is a single choice between E and A before the deployment. Starting with E, its pathwise improvement is bounded by max(0,u). Starting with A the corresponding ceiling is max(0,−l). This follows by pricing both terminal actions on the same w. If the ceiling is strictly less than the unavoidable signal price K, acquiring the signal loses even before any additional decision overhead. Equality rules out a strict net gain. These bounds also hold in expectation under every law on the feasible futures. When eager already dominates and is the fallback, the maximum gross information value is exactly zero. The proof decision itself costs money and is invoiced separately.

For a known prior and a risk-neutral decision maker who already selects the cheaper backend in expectation, classical expected value of perfect information is E[max(D,0)]−max(E[D],0). If l<0<u, convexity bounds max(D,0) by the chord u(D−l)/(u−l). Optimizing the resulting expression over the mean gives EVPI ≤ −lu/(u−l), attained by endpoint mass with mean zero if those endpoints are attainable. If the interval has one sign the EVPI is zero. An arbitrary price-only rule need not be the prior-optimal action, so the operational comparison uses the pathwise ceiling.

### Constructing the interval without running A

Use the published tariffs. On a canonical positive program r, service for tree j costs 150 ticks per query plus one tick per tested conjunction. The canonical terms form an antichain of subsets of four labelled inputs. Each maximal chain (one of 4! permutations) meets an antichain in at most one member. A mask of size k belongs to k!(4−k)! chains, so the sum of reciprocal binomial coefficients over the terms is at most one. Hence there are at most six terms. A nontrivial full-family tree asks at least one and at most sixteen distinct questions. Thus even over different choices on the same r the service spread is at most M=16(150+6)−150=2346. This coarse price needs no expensive service table.

Write B=ceil(h/16), L=max(0,h−32), b=ceil(L/16), S=p+13 for posted price p≥128, including the action log. In the first block both backends use the mixture. At the first revision adaptive has no completed training example, so its threshold is one. It makes the same choice as eager, with no safeguard displacement. They agree throughout the first 32 tasks, even if the horizon ends earlier. After that, eager has at most b install opportunities. Adaptive may also return to eager partway through each block, giving at most 2b installs. Their common launch cancels. Thus gross operating savings X=service and installs of E minus those of A obey

    −n(LM+2bS) ≤ X ≤ n(LM+bS).

At the historical tariff the 007D potential argument bounds adaptive excess per stream by M+282+141 ceil(sqrt(h)); using a coarser valid M preserves the proof. Increasing the install price adds at most 2b(p−128) to adaptive excess. Take the smaller of this and the elementary upper bound on excess to tighten the lower end of X. Backend actions are invariant under this external repricing.

A adds mandatory F=96,295 ticks once per site. Its incremental recurring charges per stream are 1024+10B+16h+16(B−1)+fit_work. Each fitted decision costs between one and 81 proxies inclusive; there are B−1 such decisions. Subtract F and the maximum recurring charge from the lower end of X; subtract F and the minimum from the upper end. This produces a sound interval [l,u]. On h≤32 each fit has empty relevant history, so fit_work=B−1 and X=0. Both extrema then equal the same negative number. Common broker and release costs cancel in D.

### A long-horizon exact certificate

Suppose every allowed rule in a stream has the *same entire nonempty set* J of minimum-length query trees. For any nonempty block, a tree in J attains the sum of the individual minima. Every tree outside J is strictly longer on each task. Thus the summed-length minimizers are exactly J. At the first revision both backends either retain the mixture in J or select min J. Their incumbent has zero query gap at every later revision, so neither can subsequently switch. The safeguard always agrees. There can be one positive-gap training opportunity at the first revision in the nonrepeat group. All later winners repeat, so that example never enters another fit. Each fit costs one proxy. This proves the exact identity

    D = −96,295 − n[1024+10B+16h+17(B−1)]

for every positive horizon in the metered support. Rules and their certified tables can differ. This is a theorem about a closed two-backend menu. A different mechanism permitted to bypass release checks, change the workload or use a different predictor requires a new analysis.

The interval, decision overhead and acquire-or-abstain comparison have different quantifiers. In particular, rejecting a purchase correctly can cost more than deploying the already-cheapest price-only decision directly. These are written proofs with independent finite checks.
