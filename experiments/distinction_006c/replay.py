"""Byte-for-byte replay of development and custody controls. Final family material is never required."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .controls import checks
from .freeze import build
from .run import develop
from .wire import HERE, ROOT, encoded, frozen_design, read


def main():
    for manifest in ("baseline.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--quiet","-c",str(HERE/manifest)],cwd=ROOT,check=True)
    freeze_id = frozen_design()
    archive = HERE/"evidence"
    if encoded(build())!=(archive/"policy.json").read_bytes():
        raise ValueError("target-blind policy generation differs")
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        for stage in ("submit","score"):
            develop(stage,out)
        for name in ("submissions.json","development.json"):
            if (out/name).read_bytes()!=(archive/name).read_bytes():
                raise ValueError("development replay differs: "+name)
    if encoded(checks())!=(archive/"controls.json").read_bytes():
        raise ValueError("custody or adverse control differs")
    status = read(archive/"final_status.json")
    if status!={"scope":"independent_family_transfer","status":"awaiting_external_provenance",
                "families_evaluated":0,"primary_endpoint":None,"design_sha256":freeze_id}:
        raise ValueError("incorrect final-trial disposition")
    print("006C policy, paired development comparison, oracle, costs and custody controls passed.")
    print("Independent-family primary endpoint: unmeasured.")


if __name__=="__main__":
    main()
