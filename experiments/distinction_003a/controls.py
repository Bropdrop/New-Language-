"""Deliberate post-unsealing refutations and interface probes, outside all pilot budgets."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .evaluator.score import certificate
from .evaluator.service import initialize, respond
from .independent import (Refuted, count, inputs, inspect_events, match, prediction, replay,
                          signature, targets, witness_check)
from .model_session import PACKET, export_packet
from .pilot import investigator_stage
from .verify import check_pin, check_report
from .wire import pack, read, save, validate


def refutes(fn):
    try:
        fn()
    except Refuted as exc:
        return str(exc)
    raise RuntimeError("fabrication accepted")


def controls(directory):
    records = check_pin(directory)
    worlds = read(directory/"worlds.json")
    expected = replay(worlds,records)
    world = worlds["draw-1"]
    pair = expected["evaluator_only_obstructions"]["draw-1"]
    witness = [list(row) for row in zip(pair["states"],pair["targets"])]
    p = deepcopy(records[2]["events"][-1]["request"]["submit"])
    p["witness"] = witness
    observed = dict(witness)
    out = {}

    def check(proposal, obs, obstruction, added):
        cert = witness_check(proposal,world,obs)
        match(cert,certificate(world,proposal,list(obs.items())),"both witness implementations")
        match([cert["obstruction"],cert["information_added"]],[obstruction,added],"intended control")
        return cert

    out["true_control_certificate"] = check(p,observed,True,True)
    wrong = deepcopy(p)
    wrong["witness"][0][1] += 1
    out["false_claimed_target"] = check(wrong,observed,False,True)
    unequal = deepcopy(p)
    zero = "0"*12
    y0 = targets(zero,{"w":world})["w"]
    unequal["witness"][1] = [zero,y0]
    out["unequal_R2"] = check(unequal,{**observed,zero:y0},False,False)
    out["renamed_T111"] = check({**p,"feature":[[1,"111"]]},observed,True,False)

    # Constructed after unsealing. Both rows have identical R2 and N(0010).
    single = {**p,"feature":[[1,"0010"]]}
    out["separates_control_witness"] = check(single,observed,True,True)
    pair14 = ["10100110010000","11010010001000"]
    measured = [[list(signature(s)),count("0010",s),targets(s,{0:world})[0]] for s in pair14]
    match(measured[0][:2],measured[1][:2],"single motif collision")
    if measured[0][2]==measured[1][2]:
        raise RuntimeError("single motif counterexample absent")
    out["single_motif_insufficient"] = {"states":pair14,"R2_g_target":measured}

    rows = out["true_control_certificate"]["rows"]
    bad = {**p,"prediction":[[rows[0]["true"]-rows[0]["g"],"one"],[1,"g"]]}
    validate(bad)
    cert = check(bad,observed,True,True)
    match([r["predicted"] for r in cert["rows"]],list(observed.values()),"witness-fitting prediction")
    s = "0"
    pred = prediction(bad,inputs(signature(s),1),{m:count(m,s) for _,m in bad["feature"]})[1]
    true = targets(s,{0:world})[0]
    if pred==true:
        raise RuntimeError("incorrect predictor was not refuted")
    out["witness_fitting_wrong_predictor"] = {"proposal":bad,"state":s,"target":true,"prediction":pred}

    shortened = deepcopy(expected)
    shortened["domains"].pop()
    out["omitted_reserved_size"] = refutes(lambda:check_report(shortened,expected))
    forged = deepcopy(expected)
    forged["trials"][0]["status"] = "certified_extension"
    out["fabricated_success"] = refutes(lambda:check_report(forged,expected))
    altered = deepcopy(records[0]["events"])
    altered[0]["response"]["population"] += 1
    out["false_disclosure"] = refutes(lambda:inspect_events(altered,worlds["draw-0"]))

    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ("freeze.json","frozen.jsonl"):
            (tmp/name).write_bytes((directory/name).read_bytes())
        changed = read(tmp/"frozen.jsonl")
        changed[0]["events"][-1]["request"]["submit"]["feature"] = []
        save(tmp/"frozen.jsonl",changed)
        out["changed_frozen_proposal"] = refutes(lambda:check_pin(tmp))
        private = tmp/"private"
        initialize(private,world)
        for i in range(32):
            answer = respond(private,pack({"observe":format(i,"012b")}))
            match(set(answer)=={"population"},True,"population-only response")
        out["query_33"] = respond(private,pack({"observe":format(32,"012b")}))
        match(out["query_33"],{"error":"resource_exhausted"},"query limit")
        for action in ("rule","trajectory","world","file","table","inspect"):
            match(respond(private,pack({action:True})),{"error":"invalid_input"},"unsupported operation")
        out["request_40"] = respond(private,pack({"observe":zero}))
        match(out["request_40"]["error"],"resource_exhausted","request limit")
        match(respond(private,pack({"observe":zero})),{"error":"closed"},"persisted terminal state")

        for field in ("feature","prediction"):
            instance = tmp/field
            initialize(instance,world)
            answer = respond(instance,pack({"submit":{**p,field:[[1,"oracle"]]}}))
            match(answer["error"],"invalid_input","closed language")
            match(respond(instance,pack({"submit":p})),{"error":"closed"},"invalid attempt consumes freeze")
            out["forbidden_"+field] = answer
        packet = tmp/"packet"
        export_packet(packet)
        match(sorted(p.name for p in packet.iterdir()),sorted(PACKET),"packet allowlist")
        out["packet_files"] = sorted(PACKET)

    with investigator_stage() as stage:
        # Exercise the actual elimination entry point at the boundary.
        program = """from baseline import Meter, Limit, solve
m=Meter(matrix_updates=199999)
try:
    solve([[1]], [0], m)
except Limit as exc:
    assert str(exc)=='matrix_updates' and m['matrix_updates']==199999
    print('resource_exhausted')
else:
    raise RuntimeError('budget bypassed')
"""
        proc = subprocess.run([sys.executable,"-E","-s","-B","-c",program],cwd=stage,capture_output=True,
                              text=True,check=True)
        out["matrix_work_limit"] = proc.stdout.strip()
    return {"controls":out,"scope":"Evaluator-authored post-unsealing controls; no pilot proposal was revised.",
            "extra_full_checker_passes":1,
            "work":{"full_replay_targets":131070*len(worlds),"full_replay_disclosure_checks":384,
                    "six_certificate_controls_two_rows_twice":24,"other_numeric_control_targets":5,
                    "live_fixture_population_disclosures":32},
            "experimental_model_calls":0,"paid_inference_calls":0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(controls(parser.parse_args().directory),indent=2,sort_keys=True))
