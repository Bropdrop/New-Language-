"""Rebuild the post-opening audit solely from immutable public 009B records."""
import argparse
from collections import Counter
import json
from pathlib import Path
import resource
from tempfile import TemporaryDirectory
import time

from . import controls, counterexample, development, origins, receipt_checks
from .audit import WORDS, require
from .score import digest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def attest(root, manifest):
    for line in manifest.read_text().splitlines():
        h,path=line.split("  ",1)
        require(digest((root/path).read_bytes())==h,"archive mismatch "+path)


def regenerate(folder):
    start=time.perf_counter()
    work=development.prepare(folder)
    freeze=json.loads((folder/"freeze.json").read_bytes())
    origin=origins.audit((folder/"allocation.json").read_bytes(),(folder/"submissions.json").read_bytes(),
                         development.public_packets().__getitem__,freeze["allocation.json"],freeze["submissions.json"])
    require(origin["verified_arm_matrices"]==48*26,"incorrect origin coverage")
    development.save(folder,"origins.json",origin)
    counts=development.opened(folder)
    primary=time.perf_counter()-start
    start=time.perf_counter()
    result=counterexample.run()
    development.save(folder,"counterexample.json",result)
    development.save(folder,"example-packet.json",dict(graph=result["graph"],observations=[[w,counterexample.target(w)] for w in WORDS]))
    demo=time.perf_counter()-start
    start=time.perf_counter()
    checked=controls.run(development.old("layouts.json"),*((folder/n).read_bytes() for n in
                                                         ("allocation.json","submissions.json","opening.json")))
    development.save(folder,"controls.json",checked)
    control_time=time.perf_counter()-start
    start=time.perf_counter()
    receipts=receipt_checks.run()
    development.save(folder,"source-receipts.json",receipts)
    source_receipt_work=sum(p["submission"]["work"]["systems"] for _,p in receipts)
    audits=json.loads((folder/"audit.json").read_bytes())
    total_graph_work=sum(sum(r["audit"]["graph_work"].values()) for r in audits)
    development.save(folder,"summary.json",dict(archived_outcomes=counts,source_and_forward_work=work,
                       verified_arm_origins=origin["verified_arm_matrices"],source_receipt_systems=source_receipt_work,source_receipt_replayed_replies=len(receipts)*341,conditional_audits=len(audits),conditional_graph_work=total_graph_work,
                       layouts_checked_on_archived_graphs=sum(r["audit"]["graph_programs_completed"] for r in audits),
                       example_support=result["audit"]["compatible_by_arity"],example_graph_matrices=len(result["complete_matrices"]),
                       hypothetical_worst_case_graph_observations=max(result["hypothetical_leaf_depths"]),
                       independent_families_scored=0,new_experimental_units=0,experimental_model_calls=0,paid_inference_calls=0))
    replayed=Counter()
    for _,proposal in receipts:
        replayed.update(proposal["submission"]["work"])
    alloc=json.loads((folder/"allocation.json").read_bytes())
    development.save(folder,"costs.json",dict(receipt_search_work=dict(replayed),
        receipt_replayed_bits=341*len(receipts),receipt_program_description_bits=sum(
            p["submission"].get("bits",0) for _,p in receipts),
        packet_new_code_bytes={p.name:p.stat().st_size for p in sorted(HERE.glob("*.py"))},
        original_solver_bytes=(development.PREVIOUS/"layout/learner.py").stat().st_size,
        record_bytes={p.name:p.stat().st_size for p in sorted(folder.glob("*.json")) if p.name!="costs.json"},
        origin_graph_work=sum(t["graph_work"] for t in origin["tasks"]),
        scored_matrix_cells=sum(t["n"]**2*27 for t in alloc["tasks"]),
        conditional_audit_graph_work=total_graph_work,public_example_forward_census=result["forward_census"],
        offline_probe_planning=result["planning_work"],new_experimental_oracle_queries=0))
    return dict(seconds=dict(archive_scoring=primary,counterexample=demo,controls=control_time,receipt_rehearsal=time.perf_counter()-start),
                peak_process_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def replay(runtime=None):
    for manifest in ("baseline.sha256","DIAGNOSIS.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        attest(ROOT,HERE/manifest)
    with TemporaryDirectory() as directory:
        out=Path(directory)
        timing=regenerate(out)
        archive=HERE/"evidence"
        require({p.name for p in out.iterdir()}=={p.name for p in archive.iterdir()},"incomplete deterministic scope")
        for f in out.iterdir():
            require(f.read_bytes()==(archive/f.name).read_bytes(),"changed record "+f.name)
    if runtime:
        runtime.write_text(json.dumps(timing,indent=2)+"\n")
    print("009C verified the source census, graph ambiguity and query bound, 48 conditional audits and all paired scores.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--runtime",type=Path)
    replay(parser.parse_args().runtime)
