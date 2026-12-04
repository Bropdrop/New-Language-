"""Trusted offline broker. Workers receive their own answers over a bounded line protocol."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from . import learner, family, panels

HERE = Path(__file__).resolve().parent
ARMS = ("learner","permuted","catalogue","raw_full","raw_matched","source_free")


def encode(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def save(folder,name,value):
    (folder/name).write_bytes(encode(value))


def load(folder,name):
    return json.loads((folder/name).read_bytes())


def interact(library, table, mode):
    with TemporaryDirectory() as tmp:
        script = Path(tmp)/"learner.py"
        shutil.copyfile(HERE/"learner.py",script)
        (Path(tmp)/"public.json").write_bytes(library)
        with subprocess.Popen([sys.executable,"-I","-B",str(script),mode],cwd=tmp,env={},
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE) as process:
            disclosed = []
            while True:
                msg = json.loads(process.stdout.readline(100000))
                if set(msg)=={"result"}:
                    if msg["result"]["log"] != disclosed or process.wait(timeout=15):
                        raise ValueError("unreconciled source transcript")
                    return msg["result"]
                x = msg.get("row")
                if set(msg)!={"row"} or type(x)!=int or not 0<=x<16 or any(x==j for j,_ in disclosed):
                    process.kill()
                    raise ValueError("invalid query")
                y = (table >> x) & 1
                disclosed.append([x,y])
                process.stdin.write(encode(y))
                process.stdin.flush()


def materialize(p, permute=False):
    s,l,h,u,v = p
    table, work = 0, Counter()
    for x in range(16):
        z = ((x << 1) & 15) + (x >> 3) if permute else x
        if permute:
            work["remap_cells"] += 4
        wires = 1 + 2*(z & 3)
        if s:
            wires += 8*((s & (z >> 2)).bit_count() & 1)
            work["measurement_bits"] += s.bit_count()
        y = (l & wires).bit_count() & 1
        work["affine_bits"] += 3 + bool(s)
        if h >= 0:
            a,b = (m & wires for m in (u,v))
            y ^= h >> ((a.bit_count() & 1) + 2*(b.bit_count() & 1)) & 1
            work["call_and_arguments"] += 2*(3+bool(s))+2
        table |= y << x
    return table,dict(work)


def freeze(folder,seed):
    candidates,build = learner.compile_library()
    dist = family.population()
    mass = family.prior(dist)
    lib = encode(candidates)
    cat = encode([[t,t,[1,0,0,0]] for t in sorted(mass)])
    spec = panels.panels()
    boards,shared = panels.addresses(spec)
    modal,prior_cost = panels.mode(mass,boards)
    save(folder,"public.json",dict(panels=spec,grammar_classes=build,functions=len(candidates),
        library_sha256=sha256(lib).hexdigest(),library_bits=len(lib)*8,catalogue_bits=len(cat)*8,
        catalogue_functions=len(mass),catalogue_descriptions=sum(map(len,dist)),board_work=shared,
        mode_work=prior_cost,mode=modal))
    packets = []
    for _,table in family.allocation(seed):
        observed = interact(lib,table,"learner")
        known = interact(cat,table,"catalogue")
        outputs = {}
        for arm in ARMS:
            session = known if arm=="catalogue" else observed
            work = Counter()
            installed = 0
            queries = []
            t = None
            if arm=="source_free":
                forecast = modal
            else:
                queries = session["log"] if arm!="raw_full" else [[x,(table>>x)&1] for x in range(16)]
                if arm in ("raw_matched","raw_full"):
                    t = sum(y << x for x,y in queries)
                    installed = 16
                    work["cache_initialization_and_writes"] += 16+len(queries)
                elif arm=="catalogue":
                    t = known["table"]
                    installed = 16 if t is not None else 0
                elif observed["program"] is not None:
                    p = observed["program"]
                    t,units = materialize(p,arm=="permuted")
                    installed = learner.wire_bits(p) + 8*(arm=="permuted") + 16
                    work.update(units)
                forecast = None if t is None else {k:panels.profile(t,k,boards,work) for k in panels.KINDS}
            outputs[arm] = dict(profile=forecast,table=t,installed_bits=installed,queries=queries,work=dict(work))
        packets.append(dict(learner=observed,catalogue=known,forecasts=outputs))
    save(folder,"submissions.json",packets)
    (folder/"freeze.sha256").write_text("".join(sha256((folder/n).read_bytes()).hexdigest()+"  "+n+"\n"
                                                for n in ("public.json","submissions.json")))


def open_targets(folder,seed):
    for line in (folder/"freeze.sha256").read_text().splitlines():
        h,n=line.split("  ")
        if sha256((folder/n).read_bytes()).hexdigest()!=h:
            raise ValueError("changed frozen forecast")
    boards,_ = panels.addresses(panels.panels())
    out = []
    for i,(group,t) in enumerate(family.allocation(seed)):
        truths = {}
        for k in panels.KINDS:
            alt = family.redraw(seed,i,k)
            truths[k] = {name:dict(table=tb,profile=panels.profile(tb,k,boards,Counter()))
                         for name,tb in (("shared",t),("redrawn",alt))}
        out.append(dict(group=group,source=t,target=truths))
    save(folder,"opening.json",out)


if __name__=="__main__":
    _,phase,folder,key=sys.argv
    {"freeze":freeze,"open":open_targets}[phase](Path(folder),Path(key).read_text().strip())
