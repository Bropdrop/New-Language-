"""Adversarial checks outside both study denominators."""
from copy import deepcopy
import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import investigator, verify
from .check_graph import cases, score_one
from .check_source import MATCH, WORDS, check_one, require
from .layout import learner
from .layout.execute import matrix


def run(folder):
    source=verify.read(folder,"sources.json")
    graphs=verify.read(folder,"graphs.json")
    memories=verify.read(folder,"memory.json")
    seed=(folder/"seed.txt").read_text().strip()
    case=next(cases(seed))
    rejected=[]
    def reject(name,fn):
        try:
            fn()
        except (ValueError,KeyError):
            rejected.append(name)
            return
        raise ValueError("accepted corrupted "+name)
    def Source(name,edit):
        copy=deepcopy(source[0])
        edit(copy)
        reject(name,lambda:check_one(MATCH[0],copy))
    Source("false label",lambda r:r["observed"][0].__setitem__(1,0))
    Source("false contradiction",lambda r:r["submission"].update(witness=["","0"]))
    Source("omitted suffix observation",lambda r:r["observed"].pop())
    Source("fabricated exclusion",lambda r:r["submission"].update(status="excluded"))
    Source("fabricated fourth distinct row",lambda r:r["submission"]["rectangle"]["rows"].__setitem__(0,[1,1,1]))
    Source("wrong recursive operator",lambda r:r["submission"]["clauses"].__setitem__(1,"02R"))
    row=deepcopy(graphs[0])
    row["observations"][0][2]^=1
    reject("false graph label",lambda:score_one(row,case,memories))
    row=deepcopy(graphs[0])
    del row["arms"]["prior"]
    reject("omitted source-free control",lambda:score_one(row,case,memories))
    row=deepcopy(graphs[0])
    row["arms"]["learned"]["readout"]="use-oracle"
    reject("unsubmitted graph predictor",lambda:score_one(row,case,memories))
    small=investigator.source(dict(source[0]["observed"]).__getitem__,cap=0)
    labels=source[0]["observed"][:len(WORDS)]
    capped=learner.search(labels,limit=2)
    require(small["status"]==capped["status"]=="exhausted","cutoff mislabeled")
    bad=dict(arity=2,starts=[0,1],goal=[2,3],moves=[[1,9]])
    reject("forbidden layout instruction",lambda:matrix(case[3],bad))
    # Fits both labels on the contradiction but loses the longer valid nested word.
    decoy=["02"]
    from .check_source import entailed, INDEX
    bits=entailed(decoy)
    require((bits>>INDEX["02"])&1 and not (bits>>INDEX["20"])&1 and not (bits>>INDEX["0022"])&1,
            "false witness-only predictor control")
    imports={}
    for path in ("investigator.py","layout/learner.py"):
        tree=ast.parse((verify.HERE/path).read_text())
        names=sorted({a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names} |
                     {n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)})
        require(set(names)<={"collections","functools","itertools","json","sys"},"investigator dependencies")
        imports[path]=names
    with TemporaryDirectory() as temp:
        for name in ("execute.py","predict.py"):
            shutil.copyfile(verify.HERE/"layout"/name,Path(temp)/name)
        packet=dict(graph={"n":3,"edges":[[0,0,1],[2,1,2]]},program=dict(bad,moves=[[1,7],[2,8]]))
        result=subprocess.run([sys.executable,"-E","-s","-S","-B","predict.py"],cwd=temp,env={},
            input=json.dumps(packet).encode(),capture_output=True,check=True,timeout=10)
        require(json.loads(result.stdout)["matrix"]==[5,2,4],"standalone layout deployment")
    return dict(standalone_matrix=[5,2,4],frozen_investigator_imports=imports,rejected=rejected,clause_cutoff=small,layout_cutoff=capped,
                witness_only_refuted=dict(program=decoy,word="0022",truth=1,prediction=0))

