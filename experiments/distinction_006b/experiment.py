"""Private allocation and ordered broker. The sender only receives its library and individual replies."""
from hashlib import sha256
import json
from pathlib import Path
from secrets import token_bytes
import sys
import subprocess
import tempfile
import shutil

from experiments.distinction_006a.allocation import encoded
from experiments.distinction_006a.collect import observe
from experiments.distinction_006a.learner import catalogue

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"distinction_006a"/"evidence"


def read(path):
    return json.loads(path.read_bytes())


def digest(obj):
    return sha256(encoded(obj)).hexdigest()


def allocate(seed,salt):
    old = read(OLD/"opening.json")
    used = {t for row in old["episodes"] for t in row["source"]+row["targets"]}
    eligible = sorted(catalogue()[0].keys()-used)
    streams = []
    if len(eligible)>=32:
        for i in range(8):
            prefix = bytes.fromhex(seed)+str(i).encode()+b"\0"
            streams.append(sorted(eligible,key=lambda t:(sha256(prefix+str(t).encode()).digest(),t))[:32])
    return dict(seed=seed,salt=salt,pool=eligible,streams=streams,
                status="allocated" if streams else "insufficient_pool")


def bind(allocation):
    return dict(opening_sha256=digest(allocation),source_sha256=sha256((HERE/"SOURCE.sha256").read_bytes()).hexdigest())


def collect(allocation,commitment):
    if commitment!=bind(allocation):
        raise ValueError("commitment mismatch")
    training = read(OLD/"train.json")
    submissions = []
    for history,stream in zip(training,allocation["streams"],strict=True):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            module = work/"experiments"/"distinction_006a"
            module.mkdir(parents=True)
            shutil.copyfile(OLD.parent/"learner.py",module/"learner.py")
            shutil.copyfile(HERE/"policy.py",work/"policy.py")
            command = [sys.executable,"-I","-S","-B","-c",
                       "import sys,runpy;sys.path.insert(0,'.');runpy.run_path('policy.py',run_name='__main__')"]
            with subprocess.Popen(command,cwd=work,text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
                def exchange(message):
                    child.stdin.write(json.dumps(message)+"\n")
                    child.stdin.flush()
                    return json.loads(child.stdout.readline())
                record = exchange(dict(library=history["waves"][-1]["library"]))
                rows = []
                for table in stream:
                    decision = exchange("next")
                    replies = observe(table,"tree")
                    rows.append(dict(decision=decision,replies=replies,submission=exchange(replies)))
                child.stdin.close()
                if child.wait()!=0:
                    raise RuntimeError("sender failed")
                submissions.append(dict(record,rows=rows))
    return submissions


if __name__=="__main__":
    phase,private,output = sys.argv[1:]
    out = Path(output)
    if phase=="allocate":
        data = allocate(token_bytes(32).hex(),token_bytes(32).hex())
        with Path(private).open("xb") as f:
            f.write(encoded(data))
        with (out/"commitment.json").open("xb") as f:
            f.write(encoded(bind(data)))
    elif phase=="collect":
        data = read(Path(private))
        result = collect(data,read(out/"commitment.json"))
        (out/"submissions.json").write_bytes(encoded(result))
        (out/"freeze.json").write_bytes(encoded(dict(submissions=digest(result),commitment=digest(bind(data)))))
    else:
        raise ValueError("unknown phase")
