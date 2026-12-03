"""Reproduce the public design, private-oracle collection and independent certification."""
import filecmp
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(name, *args, output=None):
    subprocess.run([sys.executable, "-m", "experiments.distinction_003d."+name, *args],
                   cwd=ROOT, stdout=output, check=True)


def compare(original, new):
    if not filecmp.cmp(original, new, shallow=False):
        raise ValueError("byte mismatch for "+original.name)


def main():
    archive = HERE/"evidence"
    for manifest in ("baseline.sha256", "SHA256SUMS.txt"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest], cwd=ROOT, check=True)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        run("plan", d/"plan.json")
        compare(archive/"plan.json", d/"plan.json")
        run("collect", d/"plan.json", d)
        for file in ("freeze.json","submissions.bin"):
            compare(archive/file, d/file)
        run("forecast", d/"submissions.bin", d/"forecasts.bin")
        with (d/"verification.json").open("wb") as output:
            run("verify", d, d/"forecasts.bin", output=output)
        with (d/"controls.json").open("wb") as output:
            run("controls", d, output=output)
        for file in ("verification.json","controls.json"):
            compare(archive/file, d/file)
    print("003D public plan, 65,536 frozen transcripts, all forecasts, independent coefficients and controls verified.")


if __name__ == "__main__":
    main()
