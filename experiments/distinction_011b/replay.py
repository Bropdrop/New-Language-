"""Verify preservation, regenerate all proposals and compare independently checked evidence."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import controls, pilot, source, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def manifest(root,path):
    names=[]
    for line in path.read_text().splitlines():
        digest,name=line.split("  ",1)
        if name in names or sha256((root/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("manifest mismatch: "+name)
        names.append(name)
    return names


def ledger(report,sub):
    scores={}
    for reverse in (False,True):
        panels=[p for p in report["panels"] if p["reverse"]==reverse]
        group="reversed" if reverse else "aligned"
        scores[group]={arm:sum(p["arms"][arm]["errors"]==0 for p in panels) for arm in report["memories"]}
    costs={c:{arm:report["invoices"][f"0/0/{arm}/{c}"]["ticks"] for arm in ("learned","catalogue","prior","dense")}
           for c in ("structural","unrestricted")}
    return dict(source="011A component-size fixed development control",source_graphs=len(sub["observations"]),
                witness=sub["runs"]["learned"]["witness"],fit_count=sub["runs"]["learned"]["fitting_descriptions"],
                primary_downstream_objectives=2,widths=[8,12,16,20],
                aligned_rows=sum(p["rows"] for p in report["panels"] if not p["reverse"]),
                whole_profiles=scores,cold_aligned_fleet_ticks=costs,
                independent_family_cei="NOT_RUN",external_families=0,experimental_model_calls=0,
                paid_inference_calls=0,open_claims=["experience advantage over population prior",
                "substrate invention","unassisted task adaptation","independent family transfer"])


def replay():
    manifest(HERE,HERE/"SOURCE.sha256")
    manifest(HERE,HERE/"DESIGN.sha256")
    manifest(HERE,HERE/"EVIDENCE.sha256")
    retained=manifest(ROOT,HERE/"BASELINE.sha256")
    inventory=json.loads((HERE/"preservation.json").read_bytes())
    if len(retained)!=inventory["unchanged"] or len(retained)+len(inventory["navigation_updates"])!=inventory["total"]:
        raise ValueError("preservation scope")
    original=HERE/"evidence"
    with TemporaryDirectory() as tmp:
        out=Path(tmp)
        source.freeze(out)
        if (original/"freeze.txt").read_bytes()!=(out/"freeze.txt").read_bytes():
            raise ValueError("regenerated source proposal differs before evaluation")
        pilot.score(out)
        report=verify.audit(out)
        (out/"controls.json").write_bytes(source.encode(controls.run(out)))
        if {p.name for p in original.iterdir()}!={p.name for p in out.iterdir()}:
            raise ValueError("regenerated file scope")
        for p in out.iterdir():
            if p.read_bytes()!=(original/p.name).read_bytes():
                raise ValueError("regenerated evidence mismatch: "+p.name)
        expected=ledger(report,json.loads((out/"submissions.json").read_bytes()))
        if json.loads((HERE/"claim_ledger.json").read_bytes())!=expected:
            raise ValueError("claim ledger mismatch")
    print("011B verified the source obstruction, synthesized operation, 16 exhaustive development panels, controls and both tariffs. Independent-family CEI: NOT_RUN.")


if __name__=="__main__":
    replay()
