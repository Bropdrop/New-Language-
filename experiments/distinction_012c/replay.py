"""Rebuild the pre-evaluation commitments, sealed selections and independent cost accounts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from .allocation import allocate
from .controls import controls
from .report import ledger,summarize
from .study import select,assess
from .verify import audit
from .wire import EVIDENCE,HERE,ROOT,digest,encode,read,require,save,source


def certify(folder):
    ss,aa=audit(folder)
    report=summarize(ss,aa,source())
    save(folder,"comparison.json",report)
    save(folder,"controls.json",controls(folder))
    return ledger(report)


def hashes(base,name):
    seen=set()
    for line in (HERE/name).read_text().splitlines():
        h,file=line.split("  ",1)
        content=(base/file).read_bytes()
        if name=="DESIGN.sha256" and base/file==HERE/"PROTOCOL.md":
            original=read(HERE,"preregistered-protocol.json")["text"].encode()
            require(content==original.replace(b"ranked unused rule. \n3.",b"ranked unused rule.\n\n3.",1),
                    "changed displayed protocol")
            content=original
        require(file not in seen and digest(content)==h,"manifest mismatch "+file)
        seen.add(file)
    return seen


def replay():
    prior=hashes(ROOT,"BASELINE.sha256")
    inv=read(HERE,"preservation.json")
    require(len(prior)==inv["unchanged"] and len(prior)+len(inv["updated"])==inv["total"],"inventory")
    hashes(ROOT,"DESIGN.sha256")
    hashes(HERE,"SOURCE.sha256")
    evidence=hashes(HERE,"EVIDENCE.sha256")
    require(evidence=={"evidence/"+p.name for p in EVIDENCE.iterdir()},"incomplete evidence manifest")
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        allocate(p)
        for name in ("workload-commitment.json","workloads.json"):
            require((p/name).read_bytes()==(EVIDENCE/name).read_bytes(),"workload differed before selection")
        select(p)
        require((p/"selection-seal.json").read_bytes()==(EVIDENCE/"selection-seal.json").read_bytes(),
                "selection differed before scoring")
        assess(p)
        require(certify(p)==read(HERE,"claim_ledger.json"),"ledger differs")
        require({f.name for f in p.iterdir()}=={f.name for f in EVIDENCE.iterdir()},"missing record")
        for f in p.iterdir():
            require(f.read_bytes()==(EVIDENCE/f.name).read_bytes(),"regeneration mismatch "+f.name)
    print("012C verified three generations, 180 budgeted searches, matched inheritance forks and reserved gains.")


if __name__=="__main__":
    replay()
