"""Counterfactual source and transfer failures. Controls are separate from the trial scores."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import proof
from .source_audit import certify
from .verify import audit


def run(folder):
    sub=json.loads((folder/"submissions.json").read_bytes())
    report=json.loads((folder/"report.json").read_bytes())
    refusals={}
    def reject(label,fn):
        try:
            fn()
        except ValueError as error:
            refusals[label]=str(error)
        else:
            raise ValueError("accepted tampering: "+label)
    def source_case(key,field,val):
        s=deepcopy(sub)
        s["runs"]["learned"][field]=val
        reject(key,lambda:certify(s))
    source_case("false collision","witness",[1,1])
    source_case("oracle instruction","program",{"definition":[0,5,0,1],"head":[0,2]})
    source_case("wrong head on a useful reducer","program",{"definition":[0,0,0,1],"head":[0,3]})
    s=deepcopy(sub)
    s["observations"][8][2]^=1
    reject("false archived label",lambda:certify(s))

    def invalid(receipts,label,edit_source=False):
        with TemporaryDirectory() as tmp:
            where=Path(tmp)
            source=(folder/"submissions.json").read_bytes()
            (where/"submissions.json").write_bytes(source+(b" " if edit_source else b""))
            (where/"freeze.txt").write_text(sha256(source).hexdigest()+"\n")
            (where/"report.json").write_text(json.dumps(receipts))
            reject(label,lambda:audit(where))
    invalid(report,"broken freeze",True)
    changed=deepcopy(report)
    changed["panels"].pop()
    invalid(changed,"omitted larger domain")
    changed=deepcopy(report)
    changed["panels"][0]["arms"]["alternate"]["errors"]=0
    invalid(changed,"false perfect transfer")
    changed=deepcopy(report)
    changed["panels"][0]["arms"]["alternate"]["tariff_inputs"]["authorized"]=True
    invalid(changed,"unauthorized invariant")
    for label,mem,reverse,digest in (
            ("changed adapter",report["memories"]["learned"],False,"0"*64),
            ("changed semantics",report["memories"]["learned"],True,proof.installed_digest()),
            ("source-equivalent offset",report["memories"]["alternate"],False,proof.installed_digest())):
        permitted,_=proof.authorize(mem,"queues",20,reverse,digest)
        if permitted:
            raise ValueError("accepted "+label)
        refusals[label]="structural authority declined"
    return {"refusals":refusals,"worker_controls":{k:v["status"] for k,v in sub["controls"].items()}}
