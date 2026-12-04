"""Reproduce both 005C cohorts with every frozen decision and failure retained."""
import argparse
from filecmp import cmp
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from .reproduce import HERE,ROOT,replay as initial


def replay(only):
    if not only:
        initial(None)
    for manifest in ("baseline.sha256","SOURCE.sha256","CONFIRM_SOURCE.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest],cwd=ROOT,check=True)
    archive = HERE/"confirmation"
    def run(module,*args,out=None):
        subprocess.run([sys.executable,"-m","experiments.distinction_005c."+module,*args],
                       cwd=ROOT,stdout=out,check=True)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in ("allocation.json","commitment.json"):
            shutil.copyfile(archive/name,d/name)
        run("confirmation","collect",d/"allocation.json",d)
        for name in ("transcripts.jsonl","freeze.json","selections.jsonl","decision_freeze.json"):
            if not cmp(d/name,archive/name,shallow=False):
                raise ValueError("changed confirmation evidence: "+name)
        run("forecast",d/"transcripts.jsonl",d/"forecasts.bin")
        with (d/"verification.json").open("wb") as out:
            run("confirm_verify",d,d/"forecasts.bin",out=out)
        if not cmp(d/"verification.json",archive/"verification.json",shallow=False):
            raise ValueError("confirmation evaluation mismatch")
    print("005C fresh rank-policy confirmation reproduced with both paired decisions.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirmation-only",action="store_true")
    replay(parser.parse_args().confirmation_only)
