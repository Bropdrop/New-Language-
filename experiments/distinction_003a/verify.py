"""Verify the commitments, allocation, discoveries and every scored case independently."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import resource
import time

from .audit_search import audit
from .independent import Refuted, match, replay
from .wire import ROOT, decode, digest, pack, read, save


def allocation():
    draws = {}
    for index in range(4):
        hexword = sha256(("DISTINCTION-003A/pilot/v1/"+str(index)).encode("ascii")).hexdigest()[:4]
        draws["draw-"+str(index)] = {"kind":"table4","table":int(hexword,16)}
    return {**draws,"control-identity":{"kind":"identity"},"control-two-step":{"kind":"two_step"}}


def check_pin(directory):
    raw = (directory/"frozen.jsonl").read_bytes()
    rows = [decode(line) for line in raw.splitlines()]
    seal = {"protocol_sha256":digest((ROOT/"PROTOCOL.md").read_bytes()),
            "transcripts_sha256":digest(raw),
            "terminal_sha256":[digest(pack(r["events"][-1]["request"])) for r in rows]}
    match(read(ROOT/"evidence/freeze.json"),seal,"committed freeze")
    match(read(directory/"freeze.json"),seal,"regenerated freeze")
    return rows


def accounting(worlds, rows, report):
    discovery = Counter()
    observation = Counter()
    per_trial = []
    cells = sum(n*2**n for n in range(1,17))
    cases = sum(r["states"] for r in report["domains"])
    census = Counter({"shared_state_summaries":cases, "world_targets":len(worlds)*cases,
                      "cell_updates_equivalent":cells*sum(1+(w["kind"]=="two_step") for w in worlds.values()),
                      "pair_comparisons_proxy":sum(n*(n//2)*2**n for n in range(1,17)),
                      "R2_motif_literal_visits_proxy":23*cells})
    for r,t in zip(rows,report["trials"]):
        h = 1+(worlds[t["trial"]]["kind"]=="two_step")
        observations = {"population_disclosures":t["queries"],"cell_updates_equivalent":t["queries"]*12*h}
        observation.update(observations)
        work = dict(r["discovery_work"])
        work.update({"R2_motif_literal_visits_proxy":work["signature_states"]*12*23,
                     "pair_comparisons_proxy":work["signature_states"]*12*6,
                     "fit_attempts":len(r["fit_attempts"]),
                     "rejected_fits":sum(a["status"]!="fit" for a in r["fit_attempts"]),
                     "terminal_attempts":1,"retries":0})
        discovery.update(work)
        p = r["events"][-1]["request"].get("submit")
        charged = {}
        if p is not None:
            literals = sum(len(s)-s.count("?") for _,s in p["feature"])
            charged = {"prediction_checks":cases,"nonempty_feature_evaluations":cases*bool(p["feature"]),
                       "prediction_term_visits":len(p["prediction"])*cases,
                       "feature_literal_visits_proxy":literals*cells}
            census.update(charged)
        per_trial.append({"trial":t["trial"],"arm":t["arm"],"observation":observations,
                          "discovery":work,"exhaustive_per_pass":charged,"canonical_bytes":t["bytes"],
                          "terminal_bytes":len(pack(r["events"][-1]["request"]))})
    # Replay checks the disclosure labels again. The two numeric census implementations
    # batch each distinct world once per state. These totals include both passes.
    witness_rows = sum(len(t["certificate"]["rows"]) for t in report["trials"] if t["certificate"])
    source = ["packet/measure.py","baseline.py","wire.py","evaluator/score.py","independent.py","audit_search.py"]
    references = {name:{"canonical_definition":w,"canonical_bytes":len(pack(w)),
                        "semantic_cell_updates_per_state_position":1+(w["kind"]=="two_step"),
                        "table_payload_bits":16 if w["kind"]=="table4" else None}
                  for name,w in worlds.items()}
    return {"per_trial":per_trial,"discovery_totals":dict(discovery),"observation_totals":dict(observation),
            "certification_per_implementation":{"exhaustive":dict(census),"rechecked_disclosures":observation["population_disclosures"],
                                                "rechecked_witness_rows":witness_rows},
            "combined":{"discovery_plus_both_certification_target_values":
                        3*observation["population_disclosures"] + 2*(census["world_targets"]+witness_rows),
                        "both_certification_prediction_checks":2*census["prediction_checks"],
                        "discovery_matrix_cell_updates":discovery["matrix_updates"],
                        "audited_matrix_cell_update_charges":discovery["matrix_updates"]},
            "direct_reference":references,
            "fixed_source_bytes":{f:(ROOT/f).stat().st_size for f in source},
            "per_submission_interpreter_additions_bytes":0,"experimental_model_calls":0,"paid_inference_calls":0}


def check_report(claim, actual):
    match([r["n"] for r in claim["domains"]],list(range(1,17)),"evaluation scope")
    match(claim,actual,"independent case replay and proposal verdicts")


def verify(directory):
    records = check_pin(directory)
    worlds = allocation()
    match(read(directory/"worlds.json"),worlds,"predeclared world assignments")
    match([[row["trial"],row["arm"]] for row in records],[[k,a] for k in worlds for a in ("guided","random")],
          "complete matched trials")
    for r in records:
        audit(r)
    report = replay(worlds,records)
    check_report(read(directory/"evaluation.json"),report)
    work = accounting(worlds,records,report)
    return {"status":"verified_finite","runs":len(records),"cases_per_predictor":131070,
            "disclosures_replayed":sum(t["queries"] for t in report["trials"]),
            "work":work}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--runtime",type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    result = verify(args.directory)
    if args.runtime:
        save(args.runtime,{"wall_seconds":time.monotonic()-start,"scope":"Linux independent checker process",
                           "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    import json
    print(json.dumps(result,indent=2,sort_keys=True))
