"""Run from repository root. Reconstruct deterministic evidence outside the archive."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from .allocation import HERE, allocate, commitment, save
from .collect import collect
from .controls import controls
from .verify import read, replay


def main():
    start = monotonic()
    root = HERE.parents[1]
    for name in ("baseline","SOURCE","EVIDENCE"):
        subprocess.run(["sha256sum","--quiet","-c",str(HERE/(name+".sha256"))],cwd=root,check=True)
    archive = HERE/"evidence"
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        opened = read(archive,"opening.json")
        regenerated = allocate(opened["seed"],opened["salt"])
        save(out/"opening.json",regenerated)
        save(out/"commitment.json",commitment(regenerated))
        for phase in ("train","transfer"):
            collect(phase,regenerated,out)
        save(out/"score.json",replay(out))
        save(out/"controls.json",controls(out))
        for file in out.iterdir():
            if file.read_bytes()!=(archive/file.name).read_bytes():
                raise ValueError("different regenerated evidence "+file.name)
        if {p.name for p in archive.iterdir()}!={p.name for p in out.iterdir()}:
            raise ValueError("evidence coverage")
    print(f"006A allocation, source induction, frozen transfer, recursive certificates and controls passed ({monotonic()-start:.2f}s).")


if __name__=="__main__":
    main()
