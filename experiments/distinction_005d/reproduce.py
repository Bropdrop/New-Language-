"""Replay scientific outputs from scratch and optionally record volatile phase costs on Linux."""
import argparse
from filecmp import cmp
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def replay(runtime=None):
    for manifest in ("baseline.sha256","SOURCE.sha256","evidence/FREEZE.sha256","EVIDENCE.sha256"):
        subprocess.run(["sha256sum","--check","--quiet",HERE/manifest],cwd=ROOT,check=True)
    phases = {}
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        stages = [
            ("panel",[d],["panel.json","observations.json"]),
            ("search",[d/"observations.json",d/"catalogue.json"],["catalogue.json"]),
            ("verify",[d,d/"verification.json"],["verification.json"]),
            ("controls",[d,d/"controls.json"],["controls.json"]),
            ("tables",[d],["worlds.csv","registries.csv"])]
        for module,args,outputs in stages:
            command = [sys.executable,"-m","experiments.distinction_005d."+module,*args]
            if runtime is None:
                subprocess.run(command,cwd=ROOT,check=True)
            else:
                start = monotonic()
                with subprocess.Popen(command,cwd=ROOT) as proc:
                    _,status,usage = os.wait4(proc.pid,0)
                    proc.returncode = os.waitstatus_to_exitcode(status)
                    if proc.returncode:
                        raise subprocess.CalledProcessError(proc.returncode,command)
                phases[module] = dict(wall_seconds=monotonic()-start,user_cpu_seconds=usage.ru_utime,
                                      system_cpu_seconds=usage.ru_stime,linux_peak_rss_kib=usage.ru_maxrss)
            for name in outputs:
                if not cmp(d/name,HERE/"evidence"/name,shallow=False):
                    raise ValueError("regenerated evidence mismatch: "+name)
    if runtime:
        runtime.write_text(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),
                                           phases=phases),indent=2)+"\n")
    print("005D population labels, complete catalogue, independent minima, all-length certificates and controls verified.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path)
    replay(parser.parse_args().runtime)
