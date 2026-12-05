"""Check immutable files, repeat the registered experiment and compare deterministic bytes."""
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks.validation_optimizer import regression
from . import run
from .allocation import EVID, HERE, ROOT, allocate, digest, need, read, save
from .answers import certificates
from .controls import controls
from .evaluate import assess
from .novelty import diagnose
from .results import summarize
from .verify import verify


def manifest(root, name):
    seen = set()
    for line in (HERE/name).read_text().splitlines():
        expected, path = line.split("  ",1)
        need(path not in seen and digest((root/path).read_bytes())==expected,"manifest mismatch "+path)
        seen.add(path)
    return seen


def ledger(stats):
    return dict(milestone="DISTINCTION-012E",reference="fixed_validation_optimizer/v1",sources=8,targets=24,
                target_groups=["ordinary","reset","product"],completed=stats["completed"],
                economical_approximation=stats["economical_approximation"],
                attributed_economic_improvement=stats["attributed_economic_improvement"],
                full_costs={k:v["total"]["1"] for k,v in stats["groups"]["all"]["arms"].items()},
                experimental_model_calls=0,paid_inference_calls=0,independently_withheld_family_CEI="NOT_RUN",
                independent_administration="NOT_RUN")


def replay():
    old = manifest(ROOT,"BASELINE.sha256")
    inv = read(HERE,"preservation.json")
    need(len(old)==inv["unchanged"] and len(old)+len(inv["updated"])==inv["total"],"inventory")
    run.check_design()
    manifest(HERE,"SOURCE.sha256")
    files = manifest(HERE,"EVIDENCE.sha256")
    need(files=={"evidence/"+p.name for p in EVID.iterdir()},"unlisted evidence")
    need(regression()==12,"reference regression")
    verify(EVID)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)/"records"
        store = Path(tmp)/"tables"
        folder.mkdir()
        store.mkdir()
        def frozen(name):
            need((folder/name).read_bytes()==(EVID/name).read_bytes(),"freeze mismatch "+name)
        allocate(folder)
        frozen("allocation.json")
        run.learn(folder,store)
        frozen("model-seal.json")
        run.select(folder,store)
        frozen("selection-seal.json")
        assess(folder,store)
        verify(folder)
        stats = summarize(folder)
        save(folder,"comparison.json",stats)
        save(folder,"answers.json",certificates(folder,store))
        save(folder,"novelty.json",diagnose(folder,store))
        save(folder,"controls.json",controls(folder,store))
        need(ledger(stats)==read(HERE,"claim_ledger.json"),"claim ledger")
        need({p.name for p in folder.iterdir()}=={p.name for p in EVID.iterdir()},"evidence scope")
        for p in folder.iterdir():
            frozen(p.name)
    print("012E verified 12 archived reference receipts, 8 sources, 24 fresh targets, "
          "120 decisions, full solver catalogues and all complete invoices.")


if __name__=="__main__":
    replay()
