"""Verify manifests and replay every experiment record, including source and transfer failures."""
import argparse
import json
from pathlib import Path
import resource
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter

from . import experiment as e,verify as v,controls

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=HERE/"evidence"


def certify(folder):
    report=v.audit(folder)
    e.save(folder,"report.json",report)
    e.save(folder,"controls.json",controls.run(folder))


def replay(runtime=None):
    for name in ("BASELINE.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        v.inventory(ROOT,HERE/name)
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        for name in ("seed.txt","commitment.txt"):
            shutil.copyfile(ARCHIVE/name,folder/name)
        seed=(folder/"seed.txt").read_text().strip()
        times={}
        for phase,job in (("acquire_and_freeze",lambda:e.freeze(folder,seed)),
                          ("open",lambda:e.open_tasks(folder,seed)),
                          ("independent_certification",lambda:certify(folder))):
            start=perf_counter()
            job()
            times[phase]=perf_counter()-start
        v.equal(sorted(q.name for q in folder.iterdir()),sorted(q.name for q in ARCHIVE.iterdir()),"evidence scope")
        for path in folder.iterdir():
            v.equal(path.read_bytes(),(ARCHIVE/path.name).read_bytes(),"regeneration "+path.name)
    if runtime:
        runtime.write_text(json.dumps(dict(seconds=times,peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            max_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss),indent=2)+"\n")
    print("010B reproduced the frozen searches, finite tests, primary and supplemental proofs, profiles and invoices.")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--runtime",type=Path)
    replay(cli.parse_args().runtime)
