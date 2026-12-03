"""Rebuild deterministic geometry, classification and controls from the repository root."""
from filecmp import cmp
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(module,*args,out=None):
    subprocess.run([sys.executable,"-m","experiments.distinction_004b."+module,*args],
                   check=True,cwd=ROOT,stdout=out)


def main():
    for manifest in ("baseline.sha256","SHA256SUMS.txt"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest],cwd=ROOT,check=True)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        run("basis",d/"basis.json")
        run("family",d/"basis.json",d/"family.json")
        for module,name in (("verify","verification.json"),("controls","controls.json")):
            with (d/name).open("wb") as out:
                run(module,d,out=out)
        for name in ("basis.json","family.json","verification.json","controls.json"):
            if not cmp(d/name,HERE/"evidence"/name,shallow=False):
                raise ValueError("regenerated evidence mismatch: "+name)
    print("004B full-key ranks, finite endpoints, universal bound, Boolean-table counts and controls verified.")


if __name__=="__main__":
    main()
