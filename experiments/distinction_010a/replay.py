"""Reproduce and audit DISTINCTION-010A with no network dependencies."""
import argparse
from collections import Counter
import json
from pathlib import Path
import resource
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter

from . import allocation, controls, distribution, policy, run, verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=HERE/"evidence"


def open_targets(folder):
    verify.check_hashes(folder,"target.sha256")
    plans=run.read(folder,"schedules.json")["batches"]
    seed=(folder/"seed.txt").read_text().strip()
    rows=[]
    for plan,(b,kind,condition,board,rel) in zip(plans,allocation.targets(seed),strict=True):
        if (b,kind,board)!=(plan["block"],plan["kind"],plan["boards"]):
            raise ValueError("unmatched submission")
        truth=distribution.point(kind,board,rel,Counter())
        arms={}
        for name,chosen in plan["arms"].items():
            pred,queries=policy.follow(chosen["tree"],truth)
            wrong=[i for i in range(8) if (pred^truth)&(1<<i)]
            release=truth if wrong else pred
            arms[name]=dict(prediction=pred,queries=queries,exact=not wrong,
                            refuted_indices=wrong,certified_release=release)
        rows.append(dict(block=b,kind=kind,condition=condition,truth=truth,arms=arms))
    run.write(folder,"opening.json",rows)


def replay(runtime=None):
    for name in ("DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256","baseline.sha256"):
        verify.check_hashes(ROOT,HERE/name)
    t=perf_counter()
    verify.verify(ARCHIVE)
    times={"committed_certification":perf_counter()-t}
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for name in ("seed.txt","commitment.txt"):
            shutil.copyfile(ARCHIVE/name,folder/name)
        seed=(folder/"seed.txt").read_text().strip()
        for name,action in [("source",lambda:run.sources(folder,seed)),
                            ("schedule",lambda:run.schedules(folder,seed)),
                            ("opening",lambda:open_targets(folder)),
                            ("independent_audit",lambda:verify.verify(folder,write=True)),
                            ("controls",lambda:run.write(folder,"controls.json",controls.run(folder)))]:
            t=perf_counter()
            action()
            times[name]=perf_counter()-t
        actual={f.name for f in folder.iterdir()}
        if actual!={f.name for f in ARCHIVE.iterdir()}:
            raise ValueError("missing evidence file")
        for name in actual:
            if (folder/name).read_bytes()!=(ARCHIVE/name).read_bytes():
                raise ValueError("byte replay mismatch "+name)
    if runtime:
        runtime.write_text(json.dumps(dict(seconds=times,peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            max_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss),indent=2)+"\n")
    print("010A verified 16 source certificates, 96 target batches, 1,152 frozen policies and their invoices.")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--runtime",type=Path)
    replay(cli.parse_args().runtime)
