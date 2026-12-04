"""Re-run the versioned source receipt on known inputs and audit both ordered events."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from experiments.distinction_009b.layout.audit import census
from .audit import Support, WORDS, require, strict_json
from .counterexample import target
from .development import HERE, PREVIOUS, old
from .score import digest, encoded


def run():
    archived=old("layouts.json")
    labels=[r["observations"] for r in archived]+[[[w,target(w)] for w in WORDS]]
    result=[]
    for i,records in enumerate(labels):
        raw=encoded(records)
        with TemporaryDirectory() as directory:
            start=Path(directory)
            for source in (HERE/"diagnosis.py",PREVIOUS/"layout/learner.py"):
                shutil.copyfile(source,start/source.name)
            p=subprocess.run([sys.executable,"-E","-s","-S","-B","diagnosis.py"],cwd=start,env={},
                             input=raw,capture_output=True,check=True,timeout=180)
        diagnosis,proposal=map(strict_json,p.stdout.splitlines())
        support=Support(records)
        (rank,body),counts,_=census(records)
        require(diagnosis==dict(event="diagnosis",source_sha256=digest(raw),observations=341,
                  status="observed_count_collision" if support.witness else "no_observed_count_collision",
                  witness=support.witness),"false source receipt")
        issued=proposal["submission"]
        require(issued.get("program")==body and issued["status"]==("fitted" if body else "excluded") and
                sum(counts)==sum(support.by_arity) and rank==issued["work"]["systems"],"incorrect source proposal")
        require(proposal==dict(event="submission",source_sha256=digest(raw),submission=issued,
                install=bool(body and support.witness)),"invalid installation")
        if i<len(archived):
            require(issued==archived[i]["submission"],"source wrapper changed the original fit")
        result.append([diagnosis,proposal])
    return result
