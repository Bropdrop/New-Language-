"""One-command deterministic reproduction including a validation-only selection replay."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from . import experiment
from .allocate import allocate
from .audit import validate
from .controls import controls
from .report import claims,compare
from .roster import verify_roster
from .stages import check_design
from .wire import EVID,HERE,ROOT,digest,read,save,need


def certify(folder):
    verify_roster(read(folder,"cohort.json"))
    validate(folder)
    result = compare(folder)
    save(folder,"comparison.json",result)
    save(folder,"controls.json",controls(folder))
    return claims(result)


def hashes(base,name):
    found=set()
    for line in (HERE/name).read_text().splitlines():
        h,p=line.split("  ",1)
        need(p not in found and digest((base/p).read_bytes())==h,"manifest mismatch "+p)
        found.add(p)
    return found


def replay():
    prior=hashes(ROOT,"BASELINE.sha256")
    inv=read(HERE,"preservation.json")
    need(len(prior)==inv["unchanged"] and len(prior)+len(inv["updated"])==inv["total"],"preservation inventory")
    hashes(HERE,"SOURCE.sha256")
    check_design()
    evidence=hashes(HERE,"EVIDENCE.sha256")
    need(evidence=={"evidence/"+p.name for p in EVID.iterdir()},"incomplete records")
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)/"evidence"
        store=Path(tmp)/"tables"
        folder.mkdir()
        store.mkdir()
        def same(name):
            need((folder/name).read_bytes()==(EVID/name).read_bytes(),"changed "+name)
        allocate(folder)
        same("allocation.json")
        verify_roster(experiment.inputs(folder))
        experiment.train(folder,store)
        same("inheritance.json")
        roster=experiment.inputs(folder)
        visible={"target":[{k:rec[k] for k in ("id","rows","val")} for rec in roster["target"]]}
        with patch.object(experiment,"inputs",return_value=visible):
            experiment.select(folder,store)
        same("selection-seal.json")
        experiment.assess(folder,store)
        need(certify(folder)==read(HERE,"claim_ledger.json"),"claim ledger differs")
        need({p.name for p in folder.iterdir()}=={p.name for p in EVID.iterdir()},"evidence scope")
        for p in folder.iterdir():
            same(p.name)
    print("012D verified 8 source devices, 12 frozen target pairs, 6 arms, every paid solver and both public handoffs.")


if __name__=="__main__":
    replay()
