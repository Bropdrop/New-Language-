"""Public development broker. Load the truth only here, across the machine's ask/observe interface."""
import gzip
from hashlib import sha256
from pathlib import Path
import sys

from experiments.distinction_006c.wire import digest, encoded, read, require
from ..design import HERE, artifact, hypotheses, library
from .machine import Machine


def collect():
    grid = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"]
    rest = set(range(65536))-set(grid)
    def order(t):
        return sha256(f"VCE-007A-deployment/{t}".encode()).digest(),t
    worlds = grid+sorted(rest,key=order)[:64]
    results = {}
    for arm in ("restart","learned","control0"):
        lib = library(0,arm)
        space = hypotheses(lib)
        design = artifact(lib,"joint")
        require(digest(design)==read(HERE/"evidence"/"freeze.json")["checkpoints"][0][arm]["joint"],"policy changed")
        records = []
        for table in worlds:
            machine = Machine(space,design["policy"],lib)
            snapshots = []
            for n in range(1,17):
                q = machine.ask()
                machine.observe(q,(table>>q)&1)
                if n in (8,12,16):
                    snapshots.append(machine.result())
            require(machine.certified_program()==snapshots[-1]["program"],"release mismatch")
            records.append(dict(transcript=machine.facts,revisions=machine.revisions,stages=snapshots,work=machine.work))
        results[arm] = records
    return dict(worlds=worlds,arms=results)


def archive(path,data):
    # Empty file name and zero mtime keep the gzip header portable across regeneration paths.
    with path.open("wb") as out, gzip.GzipFile(fileobj=out,filename="",mode="wb",mtime=0,compresslevel=6) as compressed:
        compressed.write(encoded(data))


if __name__=="__main__":
    archive(Path(sys.argv[1]),collect())
