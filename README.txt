MISSING DISTINCTION LAB - DISTINCTION-001
Version 0.1.0 | 2 December 2026

A reproducible first investigation of curiosity as the repair of provable
representation failures. One assistant developed this experiment; no other
agents were consulted. The executable engine is deterministic Python, not an
LLM benchmark. No paid inference was used.

REPRODUCE

Python 3.10+; the experiment and independent verifier use the standard library.
From this directory:
    python run_experiment.py
    python verify.py

The second command uses a separate list-based implementation. It does not import
the world, search or experiment modules. Read results/verification.json for the
independent replay, and results/summary.json for the first-stage results.

To regenerate the optional figure and PDF, install matplotlib and reportlab,
then run python make_report.py. The calculation does not depend on those packages.

FINDINGS

1. The two 12-cell strings 110010100000 and 110100010000 have equal population
   and equal aggregated pair statistics at every cyclic separation. Under the
   specified XOR update, their populations after three ticks are 4 and 8.
2. The complete pair representation has an exact maximum accuracy of
   3976/4096 (97.0703125%) over uniform 12-cell states for that target.
3. Four-cell parity repairs the prediction. A written proof covers every ring
   size. The seed obstruction extends to arbitrarily large rings and to
   arbitrarily large dyadic-scaled horizons.
4. Seven recovered parity templates passed 863,744 prediction checks on unseen
   ring sizes, all independently replayed. Of these, 860,160 exhaust all states
   of sizes 13..16; 3,584 use sampled states of sizes 17,31,64,127.
5. Across 140 paired comparisons (280 runs), saving counterexamples reduced the
   aggregate cell-work proxy by about 0.008589%. Median ratio was 1.0 for every
   horizon. This is effectively a tie, not evidence of a speed advantage.
6. A nonlinear control correctly returned grammar_exhausted: each of the 128
   single-parity candidates has an independently replayed counterexample.

FILES

PROTOCOL.json: internal pilot design, recorded after exploratory witness search.
world.py: cyclic world, features and symbolic support helper.
synthesis.py: two matched candidate-search strategies and cost accounting.
run_experiment.py: exact census, synthesis trials, seeded repair and transfer.
verify.py: separate implementation and five deliberate evidence mutations.
THEORY.txt: definitions and complete written proofs, with prior-art attribution.
NEXT_EXPERIMENT.json: proposed single-model study; not represented as completed.
sources.json: source URLs and their relevance.
results/: raw trials, certificates, predictions and independent verification.
figures/: exact, data-generated diagrams and plots.
make_report.py: optional PDF and figure builder.
Missing_Distinction_Research_Note.pdf: readable report.

CLAIM BOUNDARIES

The template grammar already contains the successful forms. Recovering them is
program synthesis within that grammar, not proof of unconstrained invention.
The benchmark contrasts two deterministic search strategies, not LLMs and not
free-form verbal exploration. A current-conversation model-vs-model comparison
would not be blinded. No model weights were changed.

The seed pair is known in homometry/music theory. Counterexample-guided
refinement, synthesis and compression-progress motivation are existing research
areas. No historical novelty, publication priority, or new named theorem is
claimed. Read sources.json and the report for references and precise scope.

The final archive includes a SHA256SUMS.txt manifest. Wall times and platform
metadata may change on rerun; exact counts and algebraic identities should not.
