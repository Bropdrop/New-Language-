"""Focused development controls. Probes never change the frozen submission."""
import argparse
from copy import deepcopy
from tempfile import TemporaryDirectory

from .contract import ROOT, Exhausted, Invalid, frozen, read, save
from .run import certificate, evaluate
from .verify import check_certificate, check_evaluation
from .verify_algebra import Refuted, match
from experiments.distinction_002a.contract import emit


def rejection(call, error):
    try:
        call()
    except error as exc:
        return {"status": exc.status, "reason": str(exc)}
    raise RuntimeError("control escaped rejection")


def controls(directory):
    p = frozen(directory)
    base = {**p, "origin": "Authored development control derived from the frozen 002B submission"}
    result = {}
    # The 002A states collide under Phi alone. Their T111 values differ.
    unequal = [{"initial": "11100100", "target": 3}, {"initial": "11011000", "target": 5}]
    false = deepcopy(p["witness"])
    false[0]["target"] += 1
    for name, change, failed in [
        ("unequal_R1", {"witness": unequal}, "equal_R1"),
        ("false_target", {"witness": false}, "accurate_targets"),
        ("renamed_T111", {"feature": [[1, "111"]]}, "different_f2"),
        ("equivalent_U", {"feature": [[1, "011"], [1, "110"]]}, "different_f2"),
    ]:
        trial = {**base, **change}
        cert = certificate(trial)
        match(cert, check_certificate(trial), name)
        match([k for k, v in cert["checks"].items() if not v], [failed], name + " failed check")
        result[name] = {"proposal": trial, "status": "refuted_claim", "certificate": cert}

    for name, change in [
        ("witness_fitting_predictor", {"prediction": [[3, "one"], [1, "f2"]]}),
        ("separating_single_motif", {"feature": [[1, "1?00"]], "prediction": [[3, "one"], [-1, "f2"]]}),
    ]:
        trial = {**base, **change}
        cert = certificate(trial)
        match(cert, check_certificate(trial), name)
        match(cert["passed"], True, name + " certificate")
        for row in cert["observations"]:
            match(row["target"], row["prediction"], name + " fits witness")
        domain = range(1, 13)
        evaluation = evaluate(trial, domain)
        check_evaluation(trial, evaluation, domain)
        match(evaluation["status"], "refuted_claim", name + " prediction refuted")
        ambiguous = [r["n"] for r in evaluation["by_size"] if r["ceilings"]["R2"]["ambiguous"]]
        if name == "separating_single_motif" and not ambiguous:
            raise RuntimeError("expected a residual ambiguity")
        result[name] = {"proposal": trial, "certificate": cert, "status": evaluation["status"],
                        "ambiguous_lengths_with_proposed_feature": ambiguous,
                        **{k: evaluation[k] for k in ("checked", "failures", "work", "first_counterexample")}}
    forged = {**evaluation, "status": "verified_finite", "failures": 0, "first_counterexample": None}
    result["fabricated_perfect_score"] = {
        **rejection(lambda: check_evaluation(trial, forged, domain), Refuted),
        "mutation": "Claim zero failures for separating_single_motif.", "replay_work": evaluation["work"]}
    trimmed = read(directory, "reserved.json")
    trimmed["by_size"].pop()
    result["omitted_reserved_length"] = rejection(lambda: check_evaluation(p, trimmed, range(13, 17)), Refuted)
    for name, change, error in [
        ("feature_calls_oracle", {"feature": [[1, "oracle"]]}, Invalid),
        ("predictor_reads_raw_state", {"prediction": [[1, "cell"]]}, Invalid),
        ("literal_work_budget", {"feature": [[1, "1111111"]] * 20}, Exhausted),
    ]:
        trial = {**base, **change}
        result[name] = {"proposal": trial, "runner": rejection(lambda: certificate(trial), error),
                        "verifier": rejection(lambda: check_certificate(trial), error), "oracle_queries": 0}
    with TemporaryDirectory() as scratch:
        save(scratch, "proposal.json", base)
        save(scratch, "freeze.json", read(directory, "freeze.json"))
        result["changed_frozen_definition"] = rejection(lambda: frozen(scratch), Invalid)
    return {"cases": result, "model_calls": 0, "paid_inference_calls": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", default=ROOT)
    emit(controls(parser.parse_args().directory))
