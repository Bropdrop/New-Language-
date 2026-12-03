"""Replay the deterministic evidence. Optionally measure the phases separately on Linux."""
import argparse
from filecmp import cmp
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = HERE/"evidence"


def replay(runtime):
    timings = {}
    def run(module,*args,out=None):
        command = [sys.executable,"-m","experiments.distinction_004c."+module,*args]
        if runtime is None:
            subprocess.run(command,cwd=ROOT,check=True,stdout=out)
            return
        start = time.monotonic()
        with subprocess.Popen(command,cwd=ROOT,stdout=out) as child:
            _,status,usage = os.wait4(child.pid,0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode:
                raise subprocess.CalledProcessError(child.returncode,command)
        timings[module] = dict(wall_seconds=time.monotonic()-start,user_cpu_seconds=usage.ru_utime,
                               system_cpu_seconds=usage.ru_stime,linux_maxrss_kib=usage.ru_maxrss)
    for manifest in ("baseline.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest],cwd=ROOT,check=True)
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in ("allocation.json","commitment.json"):
            shutil.copyfile(ARCHIVE/name,d/name)
        run("plan",d/"plan.json")
        run("alternatives",d/"plan.json",d/"alternatives.json")
        run("collect",d/"allocation.json",d,d)
        for name in ("plan.json","alternatives.json","freeze.json","transcripts.jsonl"):
            if not cmp(d/name,ARCHIVE/name,shallow=False):
                raise ValueError("regeneration mismatch: "+name)
        run("forecast",d/"transcripts.jsonl",d/"forecasts.bin")
        for module,name in (("verify","verification.json"),("controls","controls.json")):
            with (d/name).open("wb") as out:
                run(module,d,d/"forecasts.bin",out=out) if module=="verify" else run(module,d,out=out)
            if not cmp(d/name,ARCHIVE/name,shallow=False):
                raise ValueError("independent report mismatch: "+name)
    if runtime is not None:
        runtime.write_text(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),
                                           phases=timings),indent=2)+"\n")
    print("004C allocation, observations, coefficients, executed predictors, universal identities and controls verified.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path,help="write separate volatile Linux timing/RSS sample")
    replay(parser.parse_args().runtime)
