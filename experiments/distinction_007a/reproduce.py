"""Reconstruct target-blind policies, independently score all response functions, exercise the portable client."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from experiments.distinction_006c.wire import encoded, read, require
from .controls import checks
from .design import HERE, freeze
from .verify import verify


def main():
    start = monotonic()
    for name in ("baseline.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--quiet","-c",str(HERE/name)],cwd=HERE.parents[1],check=True)
    evidence = HERE/"evidence"
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        policy = freeze()
        for name,data in (("freeze",policy),("report",verify(policy)),("controls",checks())):
            actual = directory/(name+".json")
            actual.write_bytes(encoded(data))
            require(actual.read_bytes()==(evidence/actual.name).read_bytes(),"different "+name+" evidence")
    print(f"007A adaptive trees, full-domain coverage, historical scores and interactive controls passed ({monotonic()-start:.2f}s).")


if __name__=="__main__":
    main()
