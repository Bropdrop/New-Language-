"""Check archives, replan before opening the broker, then independently audit every release."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import controls, pilot, verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def hashes(root,path):
    names=set()
    for line in path.read_text().splitlines():
        digest,name=line.split("  ",1)
        if name in names or sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("manifest mismatch: "+name)
        names.add(name)
    return names


def write(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")


def claims(audit):
    scores={}
    for arm in verify.ARMS:
        scores[arm]={field:sum(lane["scores"][arm].get(field,0) for lane in audit.values())
                     for field in ("sessions","correct","wrong","refused","queries","observation_price")}
    return dict(decisions={name:data["decisions"] for name,data in audit.items()},
                compatible={name:data["compatible"] for name,data in audit.items()},scores=scores,
                domain="Fixed 011B description grammar and the predeclared target adapters",
                economy="Minimum posted price for guaranteed resolution by at most one permitted observation",
                independent_family_evaluation="NOT_RUN",external_families=0,
                experimental_model_calls=0,paid_inference_calls=0)


def replay():
    for name in ("DESIGN","SOURCE","EVIDENCE"):
        hashes(HERE,HERE/(name+".sha256"))
    prior=hashes(ROOT,HERE/"BASELINE.sha256")
    inventory=json.loads((HERE/"preservation.json").read_bytes())
    if len(prior)!=inventory["unchanged"] or len(prior)+len(inventory["updated"])!=inventory["total"]:
        raise ValueError("preservation scope")
    orig=HERE/"evidence"
    with TemporaryDirectory() as temp:
        out=Path(temp)
        pilot.freeze(out)
        if (out/"freeze.txt").read_bytes()!=(orig/"freeze.txt").read_bytes():
            raise ValueError("plan differs before broker execution")
        pilot.execute(out)
        report=verify.audit(out)
        write(out/"audit.json",report)
        write(out/"controls.json",controls.controls(out))
        if {f.name for f in orig.iterdir()}!={f.name for f in out.iterdir()}:
            raise ValueError("evidence scope")
        for f in out.iterdir():
            if (orig/f.name).read_bytes()!=f.read_bytes():
                raise ValueError("evidence did not reproduce: "+f.name)
        verify.same(json.loads((HERE/"claim_ledger.json").read_bytes()),claims(report),"claim ledger")
    print("011C reproduced both source lanes, all query partitions, frozen choices and counterfactual releases.")


if __name__=="__main__":
    replay()
