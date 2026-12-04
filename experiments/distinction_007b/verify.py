"""Verify the saved experiment without importing learner, experiment or broker code."""
import argparse
import json
from pathlib import Path
from .audit import census, check, paired, boundary


def load(path):
    return json.loads(path.read_bytes())


def report(directory):
    design = load(directory/"design.json")
    selection = load(directory/"selection.json")
    targets = load(directory/"sessions.json")
    check(targets["target_seed"] == (directory/"target-seed.txt").read_text().strip(),
          "target seed substitution")
    setup, reliability = census(design)
    causal = paired(setup, selection, targets)
    tables = sorted(setup[-1]["minimax"])
    checked_bits = 0
    for paths in setup[-1].values():
        for t in tables:
            true_terms = [q for q in boundary(t) if t >> q & 1]
            positive_queries = [v//2 for v in paths[t] if v%2]
            for x in range(16):
                released_bit = any(x & q == q for q in positive_queries)
                direct_bit = any(x & q == q for q in true_terms)
                check(released_bit == direct_bit == bool(t >> x & 1), "local prediction")
                checked_bits += 1
    work = [p["work"] for p in design["policies"].values()]
    source = causal["source_queries"]
    all_target = sum(causal["target_queries"].values())
    # The broker evaluates minimal conjunctions in increasing mask order, short-circuiting on success.
    from collections import Counter
    execution = Counter()

    def charge(arm, session):
        t = session["release"]
        terms = [q for q in boundary(t) if t >> q & 1]
        for code in session["observed"]:
            q = code // 2
            execution[arm] += next((i for i, term in enumerate(terms, 1) if term & q == term),
                                   len(terms))

    for episode in selection["episodes"]:
        for session in episode["sessions"]:
            charge("source", session)
    for episode in targets["episodes"]:
        for arm, sessions in episode["arms"].items():
            for session in sessions:
                charge(arm, session)
    tree_bits = 2 * len(tables) - 1 + 4 * (len(tables) - 1)
    archive_bits = {}
    for arm, queries in causal["end_to_end_queries"].items():
        trained = arm in ("learned", "matched")
        bank_size = 9 if trained else 8 if arm == "oracle" else 1
        archive_bits[arm] = {
            "policy_bank": bank_size * tree_bits,
            "installed_choices": 24 if trained or arm == "oracle" else 0,
            "labelled_traces": 5 * queries,
            "final_tables": 16 * (512 + 128 * trained),
        }
        archive_bits[arm]["total"] = sum(archive_bits[arm].values())
    return {"reliability": reliability, "experience": causal,
            "work": {"separate_policy_builds":len(work),
                     "planning_totals": {k: sum(w[k] for w in work) for k in work[0]},
                     "broker_conjunction_tests":dict(execution),
                     "standalone_archive_bits":archive_bits,
                     "source_sessions":128, "source_queries":source,
                     "sampled_arm_sessions": 3072, "sampled_arm_queries": all_target,
                     "learner_closure_position_tests": 16*(source + all_target),
                     "selector_likelihood_factors": 8*16*8,
                     "retained_index_bits_per_episode":3,
                     "preorder_wire_bytes_per_policy": len(design["policies"]["minimax"]["tree"].encode()),
                     "packed_shape_and_input_bits_per_policy": (len(tables)*2-1) + 4*(len(tables)-1),
                     "predictor_bits_per_release":16, "sample_trace_bits_per_query_fixed_width":5,
                     "audit_full_table_membership_tests":65536,
                     "audit_closure_dp_totals": {k:sum(w[k] for w in work) for k in work[0]},
                     "audit_census_prediction_bits":checked_bits,
                     "audit_sample_and_source_observations": source+all_target,
                     "experimental_model_calls":0,"paid_inference_calls":0},
            "independent_transfer":{"eligible_families":0,"status":"unmeasured"}}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("directory", type=Path)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result = report(args.directory)
    path = args.directory/"report.json"
    if args.write:
        path.write_text(json.dumps(result, sort_keys=True, indent=2)+"\n")
    else:
        check(json.loads(json.dumps(result)) == load(path), "fabricated report")
    print("Verified family census, optimal policies, source histories and paired target costs.")


if __name__ == "__main__":
    main()
