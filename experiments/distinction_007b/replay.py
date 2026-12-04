"""Verify manifests, regenerate the frozen stages, audit the records and exercise controls."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .audit import census, check
from .controls import run
from .experiment import HERE, freeze, train, evaluate, save, read
from .verify import report
from .conformance import exercise


def manifests():
    root = HERE.parents[1]
    for name in ("baseline.sha256","DESIGN.sha256","SELECTION.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (HERE/name).read_text().splitlines():
            expected, path = line.split("  ",1)
            check(hashlib.sha256((root/path).read_bytes()).hexdigest() == expected, "digest mismatch: "+path)


def main():
    manifests()
    archive = HERE/"evidence"
    check(json.loads(json.dumps(report(archive))) == read(archive/"report.json"), "committed report mismatch")
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        frozen = freeze()
        save(d/"design.json", frozen)
        selected = train(read(archive/"selection.json")["source_seed"], frozen)
        save(d/"selection.json", selected)
        seed_file = "target-seed.txt"
        (d/seed_file).write_bytes((archive/seed_file).read_bytes())
        sessions = evaluate((d/seed_file).read_text().strip(), frozen, selected)
        save(d/"sessions.json", sessions)
        checked = report(d)
        (d/"report.json").write_text(json.dumps(checked,sort_keys=True,indent=2)+"\n")
        setup, _ = census(frozen)
        checked_api = exercise(frozen, setup)
        save(d/"conformance.json", checked_api)
        checks = run(frozen,selected,sessions,setup)
        (d/"controls.json").write_text(json.dumps(checks,sort_keys=True,indent=2)+"\n")
        check({p.name for p in archive.iterdir()} == {p.name for p in d.iterdir()}, "file coverage")
        for p in d.iterdir():
            check(p.read_bytes() == (archive/p.name).read_bytes(), "replay mismatch: "+p.name)
    print("007B passed. All restricted releases, workload comparisons and controls reproduced.")


if __name__ == "__main__":
    main()
