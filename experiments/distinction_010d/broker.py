"""The trusted observation broker keeps service receipts separate from investigator submissions."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from collections import Counter

from . import world,baselines

HERE=Path(__file__).resolve().parent
CAPS=(9,15,16)


def encode(v):
    return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()


def save(folder,name,v):
    (folder/name).write_bytes(encode(v))


def load(folder,name):
    return json.loads((folder/name).read_bytes())


def collect(script,cap,t,session_id):
    rows=[]
    with subprocess.Popen([sys.executable,"-I","-B",str(script)],cwd=script.parent,env={},
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        proc.stdin.write(encode(cap))
        proc.stdin.flush()
        while True:
            msg=json.loads(proc.stdout.readline(131072))
            if set(msg)=={"submission"}:
                if len(rows)!=cap or proc.wait(timeout=15):
                    raise ValueError("unfinished session")
                return {"id":session_id,"rows":rows},{"id":session_id,"payload":msg["submission"]}
            x=msg.get("ask")
            if set(msg)!={"ask"} or type(x) is not int or x!=len(rows) or not 0<=x<cap:
                proc.kill()
                raise ValueError("observation contract exceeded")
            y=(t>>x)&1
            rows.append([x,y])
            proc.stdin.write(encode(y))
            proc.stdin.flush()


def freeze(folder,seed):
    receipts,subs,refs=[],[],[]
    with TemporaryDirectory() as tmp:
        script=Path(tmp)/"learner.py"
        shutil.copyfile(HERE/"learner.py",script)
        for i,(_,t) in enumerate(world.allocate(seed)):
            for cap in CAPS:
                sid=f"{i}/{cap}"
                rec,sub=collect(script,cap,t,sid)
                receipts.append(rec)
                subs.append(sub)
            reference={}
            for arm in ("raw","catalogue"):
                work=Counter()
                pg=baselines.fit(rec["rows"],arm,work)
                reference[arm]=dict(program=pg,work=dict(work))
            refs.append(reference)
    for name,values in (("receipts.json",receipts),("submissions.json",subs),("comparators.json",refs)):
        save(folder,name,values)
    (folder/"freeze.sha256").write_text("".join(sha256((folder/n).read_bytes()).hexdigest()+"  "+n+"\n"
                        for n in ("receipts.json","submissions.json","comparators.json")))


def open_tasks(folder,seed):
    for line in (folder/"freeze.sha256").read_text().splitlines():
        h,n=line.split("  ")
        if sha256((folder/n).read_bytes()).hexdigest()!=h:
            raise ValueError("changed frozen source")
    save(folder,"opening.json",world.allocate(seed))


if __name__=="__main__":
    _,phase,folder,key=sys.argv
    {"freeze":freeze,"open":open_tasks}[phase](Path(folder),Path(key).read_text().strip())
