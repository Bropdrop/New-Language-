"""Staged broker, predictions and finite evaluator. The learner has no evaluator imports."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import learner, worlds

HERE=Path(__file__).resolve().parent
ARMS=("rewrite","permuted","dfa","raw","source_free","catalogue_fit")


def data(folder,name):
    return json.loads((folder/name).read_bytes())


def save(folder,name,obj):
    (folder/name).write_text(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def execute(prog,word,work):
    state=learner.reduce_word(word,prog["rules"],work)
    work["readouts"]+=1
    return (learner.readmask(state)>>prog["read"])&1


def regular(prog,word,work):
    table,mask=prog
    q=0
    for s in word:
        q=table>>(4*q+int(s))&1
    work["cell_visits"]+=len(word)+1
    return mask>>q&1


def public_inputs():
    circuits=list(worlds.circuits())
    words=[worlds.expand(c) for c in circuits]
    cost=sum(len(word)+len(c) for word,c in zip(words,circuits))
    return words,cost


def profiles(fit,labels):
    xs,expand_cost=public_inputs()
    src=list(worlds.words(0,4))
    results={}
    for arm in ARMS:
        work=Counter()
        work["circuit_expansion"]=expand_cost
        install=0
        prediction=None
        if arm in ("rewrite","permuted","dfa"):
            desc=fit["dfa" if arm=="dfa" else "rewrite"]
            work["construction"]=sum(desc["work"].values())+fit["diagnostic_keys"]
            prog=desc["program"]
            if prog is not None:
                install=10 if arm=="dfa" else prog["bits"]
                if arm=="permuted":
                    install+=8
                prediction=[]
                for x in xs:
                    if arm=="permuted":
                        x=x.translate(str.maketrans("0123","1230"))
                        work["remap"]=work["remap"]+len(x)
                    fn=regular if arm=="dfa" else execute
                    prediction.append(fn(prog,x,work))
        elif arm=="raw":
            install=len(labels)
            table=dict(zip(src,labels))
            work["construction"]=len(table)
            prediction=[table.get(x,0) for x in xs]
            work["cache_accesses"]=len(xs)
        else:
            hist=Counter()
            for kind,perm in product(worlds.FAMILIES,worlds.PERMS):
                if arm=="catalogue_fit":
                    match=True
                    for x,y in zip(src,labels):
                        work["catalogue_filter"]+=len(x)+1
                        if worlds.outcome(kind,perm,x)!=y:
                            match=False
                            break
                    if not match:
                        continue
                profile=tuple(worlds.outcome(kind,perm,x) for x in xs)
                work["catalogue_profile"]+=sum(len(x)+1 for x in xs)
                hist[profile]+=1
            if hist:
                prediction=list(min(hist,key=lambda x:(-hist[x],x)))
                install=len(xs)
        results[arm]=dict(prediction=prediction,installed_bits=install,work=dict(work))
    return results


def freeze(folder,seed):
    submissions=[]
    with TemporaryDirectory() as tmp:
        script=Path(tmp)/"learner.py"
        shutil.copyfile(HERE/"learner.py",script)
        for kind,perm in worlds.allocate(seed):
            ys=[worlds.outcome(kind,perm,x) for x in worlds.words(0,4)]
            job=subprocess.run([sys.executable,"-I","-B",str(script)],cwd=tmp,env={},
                input=json.dumps(ys),capture_output=True,text=True,timeout=90,check=True)
            fit=json.loads(job.stdout)
            submissions.append(dict(labels=ys,fit=fit,profiles=profiles(fit,ys)))
    save(folder,"submissions.json",submissions)
    (folder/"freeze.sha256").write_text(digest(folder/"submissions.json")+"  submissions.json\n")


def finite(prog,kind,perm,fn):
    if prog is None:
        return None
    fp=fn_count=seen=0
    first=None
    work=Counter()
    for word in worlds.words(5,7):
        y=worlds.outcome(kind,perm,word)
        pred=fn(prog,word,work)
        if pred!=y:
            if first is None:
                first=[word,pred,y]
            fp+=int(pred==1)
            fn_count+=int(pred==0)
        seen+=1
    return dict(cases=seen,false_positive=fp,false_negative=fn_count,first=first,work=dict(work))


def open_tasks(folder,seed):
    if (folder/"freeze.sha256").read_text()!=digest(folder/"submissions.json")+"  submissions.json\n":
        raise ValueError("changed frozen submissions")
    out=[]
    for sub,(kind,perm) in zip(data(folder,"submissions.json"),worlds.allocate(seed),strict=True):
        xs,_=public_inputs()
        truth=[worlds.outcome(kind,perm,x) for x in xs]
        out.append(dict(kind=kind,perm=perm,truth=truth,
            rewrite=finite(sub["fit"]["rewrite"]["program"],kind,perm,execute),
            dfa=finite(sub["fit"]["dfa"]["program"],kind,perm,regular)))
    save(folder,"opening.json",out)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("freeze","open"))
    parser.add_argument("folder",type=Path)
    parser.add_argument("seed",type=Path)
    args=parser.parse_args()
    (freeze if args.phase=="freeze" else open_tasks)(args.folder,args.seed.read_text().strip())
