"""Collect machine-specific views separately from reproducible logical charges."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import subprocess
import sys
import time
from tempfile import TemporaryDirectory

from .fleet import dump

CALLS = ("pread64","pwrite64","fsync","fdatasync","ftruncate")


def syscall_summary(path):
    pattern = re.compile(r"^\d+\s+(\w+)\(.*\)\s+=\s+(-?\d+)")
    calls,returned,errors = Counter(), Counter(), Counter()
    with path.open() as stream:
        for line in stream:
            match = pattern.match(line)
            if not match:
                if any(s+"(" in line for s in CALLS) or "resumed>" in line:
                    raise ValueError("unparsed traced operation")
                continue
            name,count = match[1],int(match[2])
            if name not in CALLS:
                continue
            calls[name] += 1
            if count < 0:
                errors[name] += 1
            elif name in ("pread64","pwrite64"):
                returned[name] += count
    if calls["fsync"]+calls["fdatasync"]==0 or not calls["pwrite64"]:
        raise ValueError("missing actual storage operations")
    return dict(calls=dict(calls),returned_bytes=dict(returned),errors=dict(errors))


def measured_child(cmd):
    # A new process for each run prevents a shell's exec optimization from carrying
    # earlier children's rusage into the final arm. wait4 includes waited worker children.
    start = time.perf_counter_ns()
    with subprocess.Popen(cmd) as child:
        _,status,usage = os.wait4(child.pid,0)
        child.returncode = os.waitstatus_to_exitcode(status)
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode,cmd)
    return dict(wall_ns=time.perf_counter_ns()-start,user_seconds=usage.ru_utime,
                system_seconds=usage.ru_stime,peak_kib=usage.ru_maxrss,
                block_inputs=usage.ru_inblock,block_outputs=usage.ru_oublock)


def measure(folder, *, have_untraced=False):
    folder.mkdir(exist_ok=True)
    for trial,order in (("first",("vce","wolf")),("second",("wolf","vce")),("traced",("vce","wolf"))):
        p = folder/trial
        p.mkdir(exist_ok=True)
        for arm in order:
            cmd = [sys.executable,"-m","experiments.distinction_008e.fleet",arm,str(p)]
            if trial!="traced":
                if not have_untraced:
                    dump(p/(arm+"-process.json"),measured_child(cmd))
            else:
                with TemporaryDirectory() as tmp:
                    trace = Path(tmp)/"syscalls"
                    # Suppress buffer contents. Collect syscall returns across all worker PIDs.
                    subprocess.run(["strace","-qq","-f","-s","0","-e","trace="+",".join(CALLS),
                                    "-o",str(trace),*cmd],check=True)
                    dump(p/(arm+"-syscalls.json"),syscall_summary(trace))
    panel = {trial:{arm:json.loads((folder/trial/(arm+"-runtime.json")).read_bytes()) for arm in ("vce","wolf")}
             for trial in ("first","second","traced")}
    for arm in ("vce","wolf"):
        for trial in ("first","second"):
            proc = folder/trial/(arm+"-process.json")
            if proc.exists():
                panel[trial][arm]["whole_process"] = json.loads(proc.read_bytes())
        panel["traced"][arm]["storage"] = json.loads((folder/"traced"/(arm+"-syscalls.json")).read_bytes())
        meters = [(folder/trial/(arm+"-meters.json")).read_bytes() for trial in panel]
        if len(set(meters))!=1:
            raise ValueError("invoice meters changed between trials")
    panel["host"] = dict(kernel=platform.release(),platform=platform.machine(),python=platform.python_version(),
                         sqlite=sqlite3.sqlite_version,filesystem=subprocess.check_output(
                         ["stat","-f","-c","%T","/tmp"],text=True).strip(),
                         strace=subprocess.check_output(["strace","-V"],text=True).splitlines()[0])
    dump(folder/"platform.json",panel)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--have-untraced",action="store_true")
    args=parser.parse_args()
    measure(args.folder,have_untraced=args.have_untraced)
