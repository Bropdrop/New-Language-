"""Rebuild the stream and public transfer fixture and verify the committed evidence."""
from copy import deepcopy
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .experiment import HERE, allocate, bind, collect, digest, encoded, read
from .grid import collect_grid
from .grid_verify import check
from .verify import controls, verify


def save(folder,name,obj):
    (folder/(name+".json")).write_bytes(encoded(obj))


def freeze_grid_and_stream(e):
    return {k:digest(read(e/(k+".json"))) for k in ("commitment","freeze","grid")}


def score(e):
    if read(e/"both_freeze.json")!=freeze_grid_and_stream(e):
        raise ValueError("changed frozen study")
    grid = read(e/"grid.json")
    save(e,"stream_score",verify(e))
    save(e,"grid_score",check(grid))
    adverse = controls(e)
    for name,alter in (
        ("lifted_source_function",lambda g:g["tables"].__setitem__(0,0)),
        ("fabricated_grid_observation",lambda g:g["replies"][0].__setitem__(0,2)),
        ("false_grid_witness",lambda g:g["arms"][0]["memory"]["programs"][0].update(witness=[0,1])),
    ):
        copy = deepcopy(grid)
        alter(copy)
        try:
            check(copy)
        except ValueError as exc:
            adverse[name] = str(exc)
        else:
            raise ValueError(name+" passed")
    save(e,"controls",adverse)


def main():
    for manifest in ("baseline.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--quiet","-c",str(HERE/manifest)],cwd=HERE.parents[1],check=True)
    archive = HERE/"evidence"
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        opened = read(archive/"opening.json")
        fresh = allocate(opened["seed"],opened["salt"])
        save(out,"opening",fresh)
        commitment = bind(fresh)
        save(out,"commitment",commitment)
        submissions = collect(fresh,commitment)
        save(out,"submissions",submissions)
        save(out,"freeze",dict(submissions=digest(submissions),commitment=digest(commitment)))
        save(out,"grid",collect_grid())
        save(out,"both_freeze",freeze_grid_and_stream(out))
        score(out)
        if {f.name:f.read_bytes() for f in out.iterdir()}!={f.name:f.read_bytes() for f in archive.iterdir()}:
            raise ValueError("different evidence on replay")
    print("006B stream decisions, all prefixes, grid panel, independent certificates and controls passed.")


if __name__=="__main__":
    main()
