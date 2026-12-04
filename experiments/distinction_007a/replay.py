"""One-command replay of the predeclared primary study and both correction studies."""
import gzip
import subprocess

from experiments.distinction_006c.wire import encoded,read,require
from .reproduce import main as primary
from .design import HERE
from .deployment.collect import collect
from .deployment.checker import verify
from .deployment.controls import checks as deployment_controls
from .calibration.experiment import allocate,lock,train
from .calibration.checker import score
from .calibration.controls import checks as calibration_controls


def main():
    primary()
    for filename in ("deployment/SOURCE.sha256","calibration/SOURCE.sha256","calibration/FROZEN_SELECTION.sha256"):
        subprocess.run(["sha256sum","--quiet","-c",str(HERE/filename)],cwd=HERE.parents[1],check=True)
    d = HERE/"deployment"/"evidence"
    sessions = collect()
    require(encoded(sessions)==gzip.decompress((d/"sessions.json.gz").read_bytes()),"deployment transcript mismatch")
    require(encoded(verify(sessions))==(d/"report.json").read_bytes(),"deployment verification mismatch")
    require(encoded(deployment_controls())==(d/"controls.json").read_bytes(),"release gate failure")
    print("Verified every deployment revision, price and release.")
    d = HERE/"calibration"/"evidence"
    frozen = lock()
    require(encoded(frozen)==(d/"freeze.json").read_bytes(),"calibration policy mismatch")
    allocation = allocate(read(d/"allocation.json")["seed"])
    require(encoded(allocation)==(d/"allocation.json").read_bytes(),"allocation mismatch")
    selected = train(allocation["calibration"],frozen) if allocation["status"]=="allocated" else allocation
    require(encoded(selected)==(d/"selection.json").read_bytes(),"trained selection mismatch")
    require(encoded(score(allocation,frozen,selected))==(d/"report.json").read_bytes(),"unreproduced memory outcome")
    require(encoded(calibration_controls())==(d/"controls.json").read_bytes(),"combined session mismatch")
    print("Verified same-budget learned choice, equal-menu ablation, leakage controls and combined interface.")


if __name__=="__main__":
    main()
