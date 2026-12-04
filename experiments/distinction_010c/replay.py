"""Deterministic regeneration and independent audit of DISTINCTION-010C."""
import argparse
from pathlib import Path
import json
import resource
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter
from . import broker, controls, verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=HERE/"evidence"


def certify(folder):
    broker.save(folder,"report.json",verify.audit(folder))
    broker.save(folder,"controls.json",controls.run(folder))


def replay(runtime=None):
    for name in ("BASELINE.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        verify.inventory(ROOT,HERE/name)
    times={}
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        for n in ("seed.txt","commitment.txt"):
            shutil.copyfile(ARCHIVE/n,out/n)
        seed=(out/"seed.txt").read_text().strip()
        for name,action in (("acquire_and_freeze",lambda:broker.freeze(out,seed)),
                            ("open",lambda:broker.open_targets(out,seed)),
                            ("independent_verify",lambda:certify(out))):
            start=perf_counter()
            action()
            times[name]=perf_counter()-start
        verify.check(sorted(f.name for f in out.iterdir()),sorted(f.name for f in ARCHIVE.iterdir()),"evidence scope")
        for f in out.iterdir():
            verify.check(f.read_bytes(),(ARCHIVE/f.name).read_bytes(),"byte replay "+f.name)
    if runtime is not None:
        runtime.write_text(json.dumps(dict(seconds=times,peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            max_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss),indent=2)+"\n")
    print("010C verified adaptive observations, bounded exclusions, guarded releases, paired transfer and invoices.")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--runtime",type=Path)
    replay(cli.parse_args().runtime)
