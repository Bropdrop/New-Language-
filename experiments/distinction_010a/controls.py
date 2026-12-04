"""Falsification checks against the same validators used in the replay."""
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys

from . import independent as v, verify as audit


def run(folder):
    read=lambda name:json.loads((folder/name).read_bytes())
    row=next(r for r in read("sources.json") if r["submission"]["witness"])
    original=row["submission"]
    record={}
    def reject(name,action):
        try:
            action()
        except ValueError as e:
            record[name]=str(e)
        else:
            raise AssertionError("accepted "+name)
    def invalid_source(name,change):
        bad=deepcopy(original)
        change(bad)
        reject(name,lambda:v.audit_source(row["labels"],bad))
    invalid_source("unobserved source distinction",lambda s:s["witness"]["values"].reverse())
    invalid_source("merge distinguishable objects",lambda s:s.update(classes=[0]*8))
    invalid_source("missing lower bound witness",lambda s:s["distinctions"].pop())
    invalid_source("invented wire suffix",lambda s:s.update(encoder=s["encoder"]+"0"))
    tre={"ask":0,"branches":[{"guess":0},{"ask":1,"branches":[{"guess":0},
         {"ask":2,"branches":[{"guess":0},{"guess":1}]}]}]}
    reject("third target observation",lambda:v.observe(tre,7))
    report=read("report.json")
    scored=deepcopy(report["results"][0])
    scored["arms"]["learned"]["certified_release"]^=1
    reject("incorrect certified release",lambda:v.eq(scored,report["results"][0],"decision receipt mismatch"))
    schedule=read("schedules.json")["batches"][0]
    seed=(folder/"seed.txt").read_text().strip()
    src=read("sources.json")[0]["submission"]
    _,_,condition,rel=next(v.tasks(seed,0,src["classes"]))
    perms=read("memory.json")[0]["permutations"]
    for name,mutation in [
        ("undercharged decision search",lambda s:s["arms"]["learned"]["work"].update(posterior_states=0)),
        ("fabricated optimal source-free plan",lambda s:s["arms"]["source_free"].update(tree={"guess":256}))]:
        bad=deepcopy(schedule)
        mutation(bad)
        reject(name,lambda:audit.check_batch(bad,rel,condition,src,perms))
    packet=[{"encoder":original["encoder"]},"route",[],[],{},0]
    worker=subprocess.run([sys.executable,"-E","-s","-S","-B","target.py","source_free"],
                          cwd=Path(__file__).parent,input=json.dumps(packet)+"\n",capture_output=True,text=True)
    if not worker.returncode or "source-free policy received memory" not in worker.stderr:
        raise AssertionError("unexpected memory access")
    record["unauthorized source disclosure"]="worker rejected nonempty source-free memory"
    return record
