"""Reopen the same allocation, replay the staged investigator and compare deterministic evidence."""
import filecmp
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE/"evidence"


def run(module,*args,out=None):
    subprocess.run([sys.executable,"-m","experiments.distinction_004a."+module,*args],
                   check=True,cwd=ROOT,stdout=out)


def compare(d,name):
    if not filecmp.cmp(d/name,ARCHIVE/name,shallow=False):
        raise ValueError("replay mismatch: "+name)


def main():
    for manifest in ("baseline.sha256","SHA256SUMS.txt"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest],check=True,cwd=ROOT)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in ("commitment.json","allocation.json"):
            shutil.copyfile(ARCHIVE/name,d/name)
        run("plan",d/"plan.json")
        compare(d,"plan.json")
        run("collect",d/"allocation.json",d,d)
        for name in ("transcripts.jsonl","freeze.json"):
            compare(d,name)
        run("forecast",d/"transcripts.jsonl",d/"forecasts.bin")
        with (d/"verification.json").open("wb") as out:
            run("verify",d,d/"forecasts.bin",out=out)
        with (d/"controls.json").open("wb") as out:
            run("controls",d,out=out)
        for name in ("verification.json","controls.json"):
            compare(d,name)
    print("004A allocation, query plan, 11 terminal submissions, exhaustive certifications and controls verified.")


if __name__=="__main__":
    main()
