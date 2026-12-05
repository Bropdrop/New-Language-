"""Verify the archive, regenerate frozen records in a temporary directory and compare."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .controls import controls
from .cost import invoices
from .design import freeze
from .run import execute
from .verify import audit
from .wire import HERE, ROOT, ORIG, digest, read, require, save


def results(folder):
    totals = audit(folder)
    save(folder,"audit.json",totals)
    save(folder,"invoices.json",invoices(folder,totals))
    save(folder,"controls.json",controls(folder))


def ledger(folder):
    totals = read(folder,"audit.json")
    return {"development_schedules":37,"paired_arms":8,"epochs":3,"changed_schedules":36,
            "source_syntax_aliases":[218,290],"prior_sensor":6,
            "outcomes":{k:{n:v.get(n,0) for n in ("witnessed","detectable","missed","invisible","delayed",
                 "queries","now_certified","next_certified","now_refused","next_refused","stale_wrong_now")}
                        for k,v in totals.items()},
            "incorrect_in_class_profiles":0,"unrestricted_future":"REFUSED",
            "independent_family_evaluation":"NOT_RUN","externally_allocated_families":0,
            "experimental_model_calls":0,"paid_inference_calls":0}


def check(base, name):
    seen = set()
    for line in (HERE/name).read_text().splitlines():
        h,path = line.split("  ",1)
        require(path not in seen and digest((base/path).read_bytes())==h, "manifest mismatch "+path)
        seen.add(path)
    return seen


def replay():
    prior = check(ROOT,"BASELINE.sha256")
    inventory = read(HERE,"preservation.json")
    require(len(prior)==inventory["unchanged"] and len(prior)+len(inventory["updated"])==inventory["total"],
            "incomplete preservation inventory")
    check(HERE,"PACKET.sha256")
    check(HERE,"SOURCE.sha256")
    evidence = check(HERE,"EVIDENCE.sha256")
    require(evidence=={"evidence/"+p.name for p in ORIG.iterdir()},"manifest scope")
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        freeze(folder)
        require((folder/"freeze.json").read_bytes()==(ORIG/"freeze.json").read_bytes(),"replanned public contract")
        execute(folder)
        require((folder/"submission-seal.json").read_bytes()==(ORIG/"submission-seal.json").read_bytes(),
                "submissions differ before scoring")
        results(folder)
        require({p.name for p in folder.iterdir()}=={p.name for p in ORIG.iterdir()},"evidence scope")
        for p in folder.iterdir():
            require(p.read_bytes()==(ORIG/p.name).read_bytes(),"regeneration mismatch "+p.name)
        require(ledger(folder)==read(HERE,"claim_ledger.json"),"claim ledger mismatch")
    print("011E verified 296 reset sessions, conditional stability, observed violations, refusals and costs.")


if __name__=="__main__":
    replay()
