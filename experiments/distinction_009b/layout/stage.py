"""Trusted observation broker for retrospective source tasks, separate allocation for new graphs."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from .. import broker, worlds

HERE=Path(__file__).resolve().parent


def phase(folder):
    archive=json.loads((folder/"sources.json").read_bytes())
    words=[w for w,_ in archive[0]["observed"][:341]]
    tasks=[r["observed"][:341] for r in archive[:12]]
    tasks += [[[w,1] for w in words],[[w,int(all(c=="0" for c in w))] for w in words],archive[-1]["observed"][:341]]
    results=[]
    for observations in tasks:
        with TemporaryDirectory() as sandbox:
            script=Path(sandbox)/"learner.py"
            shutil.copyfile(HERE/"learner.py",script)
            raw=subprocess.run([sys.executable,"-I","-B",str(script)],input=broker.encode(observations),
                               env={},cwd=sandbox,capture_output=True,check=True,timeout=180)
        results.append(dict(observations=observations,submission=json.loads(raw.stdout)))
    broker.store(folder,"layouts.json",results)
    broker.freeze(folder,"layout",["layouts.json"])


if __name__=="__main__":
    phase(Path(sys.argv[1]))

