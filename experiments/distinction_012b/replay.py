"""Verify original signed receipts and repeat all stages under fresh development keys."""
from copy import deepcopy
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from .acknowledge import inspect,issue
from .lab import EVIDENCE,OPS,phase,provision,signed_bundle
from .public import HERE,ROOT,data,check,hashbytes
from .receipts import verify
from .tests import controls


def read(p):
    return json.loads(p.read_bytes())


def summary(folder):
    assessed=read(folder/"assess.json")
    published=read(folder/"publish.json")
    dispatch=read(folder/"dispatch.json")
    stats={}
    for arm in assessed[0]:
        fields=("attempts","admitted","meta_changes","work","baseline","validation_search","proof_work")
        stats[arm]={k:sum(a[arm][k] for a in assessed) for k in fields}
        stats[arm]["resolved"]=sum(w is not None for a in assessed for w in a[arm]["answers"])
        stats[arm]["excluded"]=112-stats[arm]["resolved"]
    check(len(published)==len(dispatch)==4 and
          all((v is None and answers is None and a["archive"]["work"]>=a["archive"]["baseline"]) or (v==a["archive"]["winner"] and
              a["archive"]["work"]<a["archive"]["baseline"] and answers==a["archive"]["answers"])
              for v,answers,a in zip(published,dispatch,assessed)),"wrong protected output")
    return {"arms":stats,"development_devices":4,"reserved_requests_per_arm":112,
        "source_cells_reused":96,"validation_components_per_arm":240,"reserved_components_per_arm":672,
        "primary_publications":sum(x is not None for x in published),"protected_outputs":sum(len(x) for x in dispatch if x),
        "terminal_receipt_signatures":2,"signed_stages":4,"signatures_on_success_path":5,"effect_bytes":{op:(folder/(op+".json")).stat().st_size for op in OPS},
        "signed_bundle_bytes":(EVIDENCE/"development-signatures.json").stat().st_size,
        "independent_governance_deployment":"NOT_RUN","independent_family_CEI":"NOT_RUN",
        "experimental_model_calls":0,"paid_inference_calls":0}


def anti_controls(work,out):
    archive=read(out/"evolve.json")
    logs=controls(work,archive)
    signed=deepcopy(read(EVIDENCE/"development-signatures.json"))
    signed["receipts"][2]["signatures"]["auditor"]="ff"*64
    try:
        verify(out,signed)
    except ValueError as err:
        logs["altered_signed_release"]=str(err)
    else:
        raise ValueError("accepted altered signature")
    return logs


def hashes(base,name):
    seen=set()
    for line in (HERE/name).read_text().splitlines():
        h,p=line.split("  ",1)
        check(p not in seen and hashbytes((base/p).read_bytes())==h,"manifest mismatch "+p)
        seen.add(p)
    return seen


def replay():
    previous=hashes(ROOT,"BASELINE.sha256")
    inv=read(HERE/"preservation.json")
    check(len(previous)==inv["unchanged"] and len(previous)+len(inv["updated"])==inv["total"],"inventory")
    hashes(ROOT,"DESIGN.sha256")
    hashes(HERE,"SOURCE.sha256")
    evidence=hashes(HERE,"EVIDENCE.sha256")
    check(evidence=={"evidence/"+p.name for p in EVIDENCE.iterdir()},"evidence scope")
    inspect(EVIDENCE,read(EVIDENCE/"development-signatures.json"),read(EVIDENCE/"development-acknowledgement.json"))
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        out=work/"results"
        out.mkdir()
        provision(work)
        for op in OPS:
            phase(work,op,out)
            check((out/(op+".json")).read_bytes()==(EVIDENCE/(op+".json")).read_bytes(),"replayed "+op)
        inspect(out,signed_bundle(work),issue(work,out))
        check(summary(out)==read(HERE/"claim_ledger.json"),"incorrect ledger")
        check(anti_controls(work,out)==read(EVIDENCE/"controls.json"),"incorrect control record")
    print("012B verified both levels of mutation, all reserved results, signed effects, revocation and refusals.")


if __name__=="__main__":
    replay()
