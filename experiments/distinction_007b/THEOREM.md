# What the observations certify

## Unrestricted lower bound

A deterministic world assigns one bit to each of the sixteen four-input configurations. Take any exact, possibly adaptive transcript that omits input q. Flipping the true bit at q gives another world with exactly the same observed bits. Induction on successive queries gives the same transcript under either world for a fixed decision policy and its internal randomness. The two predictors disagree at q. This rules out a guaranteed complete release on that transcript. Observing all sixteen distinct bits suffices by direct tabulation. This argument uses the point-label interface and a fixed deterministic world.

## A checkable family assumption

Write x ≤ y when the set bits of x are a subset of the set bits of y. A positive conjunction with mask m is true exactly on x ≥ m. Any disjunction of such terms is monotone. Conversely, on a finite lattice every monotone function is the disjunction of its minimal true masks. Empty disjunction and the term with empty mask give the two constant functions. The broker validates a tuple of four-bit masks and answers queries from that same immutable program. The typed session gives the policy a bit-response callback. External black boxes have the unrestricted release contract. This is a code-level boundary under a trusted runtime. The published split, hypothesis class and simulation code make this a development experiment.

## Sufficient and necessary evidence within the family

Let P be the upward closure of observed ones and N the downward closure of observed zeros. A monotone completion exists precisely when P and N are disjoint. A conflict assigns incompatible forced bits to the same point. If they are disjoint, both the indicator of P and the indicator of the complement of N are monotone completions. Every completion lies pointwise between them. Uniqueness is equivalent to P ∪ N covering all sixteen inputs. At any earlier stop these two extremal tables give executable alternatives, including an explicit differing input.

A certificate for a fixed monotone function must query each minimal true input and maximal false input. Flipping any one such boundary bit alone yields a different monotone function that agrees everywhere else. Querying exactly those inputs suffices by closure. This gives the minimum certificate size for a teacher who already knows the function. An investigator searching for its boundary may ask more questions.

The threshold at two active inputs has six minimal true pairs and four maximal false singletons. It needs ten observations from every exact strategy. Its dual gives a second ten-boundary rule. The independently checked minimax tree has maximum depth ten on the full census. Together these give a sharp worst-case bound of ten for four labelled inputs under this contract.

## Constructing a query policy

At each node keep the entire set S of compatible monotone functions. A query partitions S into the nonempty children S0 and S1. A nonsplitting query discloses no information. For minimax depth the leaf value is zero and the internal value is one plus the minimum over queries of the maximum child depth. Induction on |S| proves optimality because every useful first query occurs in this minimum. The implementation breaks depth ties by total path cost of the recursively selected child policies, then by coordinate.

For an integer prior w with nonnegative weights on S, the weighted external path cost of a leaf is zero. Each first query adds the mass of S, plus the two child costs. Minimizing that sum gives the least expected observations for the normalized prior, again by induction. At equal cost the implementation minimizes depth, then query index. A zero-mass subtree still requires complete certification before release. Depth minimization within these ties makes the result deterministic even off the workload support. For the label-free workload mixture, each regime is normalized on the target split before mixing. Multiplying by a common denominator preserves the optimum. This optimality is for one reset task, with the stipulated information and no cross-target adaptation.

The checker indexes states by the two extremal monotone tables, visits every undetermined input and reconstructs the optimal decision and both branches. The solver uses sets of compatible rule indices. Both reach 7,581 distinct states per prior. The independent census also tests all local configurations of every released function. These are written proofs with executable finite checks. There is no proof-assistant compilation.

## What experience can change

Training selects a query tree by likelihood of *completed source observations*. The selected prior prices the possible paths. Every tree must still end in singletons of the same full family. A wrong memory can lengthen a search but cannot justify a premature exact release. The average over the oracle's known conditional distributions gives an expected-query reference. A single finite stream can tie or outperform its realized query count. The causal comparison holds the available policies, the multiset of memories and the target tasks fixed and changes which source history serves each episode. Its scope is the designed source–target workload coupling.
