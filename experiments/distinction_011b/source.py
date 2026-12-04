"""Broker for the archived public control. No target definitions in the worker package."""
import json
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"distinction_011a"/"evidence"


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def archived():
    receipt = json.loads((OLD/"verification.json").read_bytes())["outcomes"]
    case = next(x for x in receipt if x["slot"]==18 and x["cap"]==64)
    if case["measurement"]!=[2,0] or case["exact_program"] or not case["qualified_representation"]:
        raise ValueError("source precondition")
    rows = json.loads((OLD/"sessions64.json").read_bytes())[18]["rows"]
    result = []
    for x,y in sorted(rows):
        reached = {0}
        for _ in range(3):
            for bit,(a,b) in enumerate(combinations(range(4),2)):
                if (x>>bit)&1 and (a in reached or b in reached):
                    reached.update((a,b))
        result.append([x,sum(1<<i for i in reached),y])
    return result


def proposals():
    rows = archived()
    with TemporaryDirectory() as tmp:
        for name in ("worker.py","catalogue.py","machine.py"):
            shutil.copyfile(HERE/name,Path(tmp)/name)
        def run(mode,data):
            packet = encode(dict(mode=mode,rows=data))
            output = subprocess.check_output([sys.executable,"-E","-s","-S","-B","worker.py"],
                                            input=packet,cwd=tmp,env={},timeout=20)
            return json.loads(output)
        foil = [[x,m,m.bit_count()%2] for x,m,_ in rows]
        runs = {key:run(mode,data) for key,mode,data in (
            ("learned","synthesize",rows),("catalogue","catalogue",rows),
            ("matched_parity","synthesize",foil),("raw_source","raw_source",rows))}
        # The label-free macro has no source I/O or fitted parameters.
        runs["prior"] = {"status":"source-free","macro":2,"work":{}}
        damaged = [row[:] for row in rows]
        twin = next(i for i in range(1,64) if damaged[i][1]==damaged[0][1])
        damaged[twin][2] ^= 1
        controls = {"partial":run("synthesize",rows[:-1]),"mixed_fibre":run("synthesize",damaged),
                    "already_sufficient":run("synthesize",[[x,m,int(bool(m&8))] for x,m,_ in rows])}
    return {"observations":rows,"runs":runs,"controls":controls}


def memories(submitted):
    s = submitted["runs"]
    def op(program):
        return None if program is None else ["fold",program["definition"]]
    return {"learned":op(s["learned"]["program"]),"alternate":op(s["learned"]["alternate"]),
            "matched_parity":op(s["matched_parity"]["program"]),
            "catalogue":["macro",s["catalogue"]["program"]["definition"]],
            "prior":["macro",s["prior"]["macro"]],"raw_source":["cache",s["raw_source"]["cache"]]}


def freeze(folder):
    data = encode(proposals())
    (folder/"submissions.json").write_bytes(data)
    (folder/"freeze.txt").write_text(sha256(data).hexdigest()+"\n")
