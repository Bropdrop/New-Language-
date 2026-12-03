"""Run deterministic controls against both the proposal runner and the verifier."""
from copy import deepcopy
from pathlib import Path

from .contract import MAX_PROPOSAL_BYTES, Exhausted, Invalid, emit, load_json
from .run import run
from .verify import Mismatch, verify


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def summarize(p, report, receipt):
    evaluation = report["evaluation"]
    if evaluation is not None:
        fields = ("by_size", "split_cases", "checked", "failures", "first_counterexample")
        evaluation = {key: evaluation[key] for key in fields}
    return {"proposal": p, "description_size": report["description_size"],
            "certificate": report["certificate"], "runner_status": report["status"],
            "runner_cost": report["cost"], "independent_verification": receipt,
            "evaluation": evaluation}


def rejected(call, expected):
    try:
        call()
    except expected as exc:
        outcome = {"status": exc.status, "reason": str(exc)}
        if isinstance(exc, Mismatch):
            outcome["independent_replay_cost"] = exc.cost
        return outcome
    raise RuntimeError("expected rejection: " + expected.__name__)


def main():
    p = load_json(Path(__file__).with_name("proposal.json"), MAX_PROPOSAL_BYTES)
    control = {**p, "origin": "Deliberate control derived from the author-supplied development fixture"}
    cases = {}
    false_target = deepcopy(p["witness"])
    false_target[0]["target"] = 5
    unequal = [p["witness"][0], {"initial": "00000000", "target": 0}]
    for name, changes, failed in [
        ("false_target", {"witness": false_target}, "true_target_claims"),
        ("unequal_old_representations", {"witness": unequal}, "equal_phi"),
        ("constant_feature", {"feature": ["count", ["bit", 0]]}, "different_features"),
        ("renamed_population", {"name": "new_population", "feature": ["count", ["cell", 0]]}, "different_features"),
        ("witness_fitting_wrong_repair", {"prediction": ["add", ["int", 4], ["scale", 2, ["feature"]]]}, None),
    ]:
        submission = {**control, **changes}
        report = run(submission)
        receipt = verify(submission, report)
        require(report["status"] == receipt["status"] == "refuted_claim" and receipt["evidence_agrees"], name)
        failures = {k for k, v in report["certificate"]["checks"].items() if not v}
        require(failures == ({failed} if failed else set()), name)
        if failed:
            require(report["evaluation"] is None, name)
        else:
            evaluation = report["evaluation"]
            require(all(s["prediction"] == s["target"] for s in report["certificate"]["observations"]), name)
            require(evaluation["checked"] == 131070 and evaluation["failures"] > 0, name)
            first = evaluation["first_counterexample"]
            require((first["initial"], first["prediction"], first["target"]) == ("0", 4, 0), name)
        cases[name] = summarize(submission, report, receipt)

    # A different measurement: count live centres whose neighbours disagree.
    # This equals 2*C1 - 2*T111. Use it as a second, independently replayed
    # submission; exercise negative displacements, reflection and D as well.
    other = {**p, "name": "live_centre_unequal_neighbours", "origin": "Authored interface control",
             "feature": ["count", ["and", ["cell", 0], ["xor", ["cell", -1], ["cell", 1]]]],
             "prediction": ["sub", ["add", ["sub", ["W"], ["C", -1]], ["D", -2]], ["feature"]]}
    report = run(other)
    receipt = verify(other, report)
    require(receipt["status"] == "verified_finite" and receipt["replayed_cases"] == 131070, "alternate proposal")
    cases["alternate_valid_proposal"] = summarize(other, report, receipt)

    # Keep a plausible, computed success report for adversarial comparisons.
    # Substituting the proposal in this report must never confer its verdict.
    success = report
    wide = ["cell", 0]
    for _ in range(4):
        wide = ["or", wide, wide]
    for name, changes, error in [
        ("oracle_access", {"feature": ["count", ["oracle"]]}, Invalid),
        ("raw_cell_in_predictor", {"prediction": ["cell", 0]}, Invalid),
        ("boolean_as_offset", {"feature": ["count", ["cell", True]]}, Invalid),
        ("self_reported_score", {"claimed_score": "131070/131070"}, Invalid),
        ("expression_work_limit", {"feature": ["count", wide]}, Exhausted),
    ]:
        submission = {**control, **changes}
        forged = {**success, "proposal": submission}
        cases[name] = {"proposal": submission,
                       "runner": rejected(lambda: run(submission), error),
                       "independent_verifier": rejected(lambda: verify(submission, forged), error),
                       "oracle_queries": 0, "feature_evaluations": 0,
                       "model_calls": 0, "paid_inference_calls": 0}

    # Keep valid schema, description sizes, histograms and a claimed perfect
    # score. Fabricate a certificate and, separately, shorten a claimed census.
    forged = deepcopy(success)
    forged["proposal"]["witness"][0]["target"] = 5
    forged["certificate"]["observations"][0]["target"] = 5
    cases["forged_success_certificate"] = {
        "mutation": "Change the first submitted and observed targets to 5, retaining the success verdict.",
        "verifier": rejected(lambda: verify(forged["proposal"], forged), Mismatch)}
    forged = deepcopy(success)
    forged["evaluation"]["by_size"].pop()
    cases["omitted_size_with_perfect_score"] = {
        "mutation": "Omit the size-16 row from alternate_valid_proposal, retaining totals and success verdict.",
        "verifier": rejected(lambda: verify(other, forged), Mismatch)}

    emit(cases)


if __name__ == "__main__":
    main()
