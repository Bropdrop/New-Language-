"""Posted cold-fleet tariff; no status, correctness or fit decisions are made here."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def size(obj):
    return len((json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode())


def cold(arm, submitted):
    names = {"tariff.py","specs.py","dense.py"}
    if arm!="dense":
        names.update(("adapters.py","proof.py","execution.py","catalogue.py","machine.py"))
    observes = arm not in ("dense","prior")
    if observes:
        names.update(("source.py","source_audit.py","worker.py"))
    reference = "learned" if arm=="alternate" else arm
    run = submitted["runs"].get(reference,{})
    work = sum(run.get("work",{}).values())
    return dict(code=sum((HERE/n).stat().st_size for n in names),
                source_observations=64*43 if observes else 0,
                source_search=work, source_certification=(work+128 if observes else 0),
                source_receipt=size(run) if observes else 0)


def installation(memory):
    # Actual canonical JSON definition bytes, not just a name.
    return 8*size(memory)


def panel(arm,contract,memory,width,exact,authorized,proof_ops,oracle_work,batch_work,service_ops):
    cells = 1<<width
    symbolic = arm!="dense"
    use_proof = symbolic and contract=="structural"
    finite = not (use_proof and authorized)
    raw = not symbolic or not exact
    if not finite and not exact:
        raise ValueError("false structural release")
    return dict(target_queries=(cells*(width+33) if finite and (contract=="unrestricted" or symbolic) else 0),
                target_spec=oracle_work if finite else 0,
                finite_comparison=(cells+batch_work if finite and symbolic else 0),
                structural_certificate=(proof_ops+64+32 if use_proof else 0),
                installed_raw=cells if raw else 0,
                pack_and_verify_raw=2*cells if raw else 0,
                delivery=1, service_io=256*(width+1),
                service_compute=(256 if raw else service_ops))


def quote(arm,contract,memory,submitted,panels):
    result = cold(arm,submitted)
    result["installed_operation"] = 0 if memory is None else installation(memory)
    for data in panels:
        line = panel(arm,contract,memory,**data)
        for k,v in line.items():
            result[k] = result.get(k,0)+v
    return {"charges":result,"ticks":sum(result.values()),"panels":len(panels)}
