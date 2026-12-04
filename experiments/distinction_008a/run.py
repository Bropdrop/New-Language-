"""Public certificates first, then paired private draws and isolated deployments."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from experiments.distinction_007b import experiment as base
from experiments.distinction_007c.collect import archived
from experiments.distinction_007e.price_only import activate
from .bounds import certificate, decide
from .permit import build

HERE = Path(__file__).resolve().parent
PROFILES = ("stable","single","returning","volatile","flicker","mixed")
PRICES = (128,8192)
QUOTES = (1,161803,48504194)


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def contracts():
    sites = [(p,32,512,False) for p in PROFILES]
    sites += [("stable",n,h,False) for n,h in ((1,16),(1,32),(1,48),(1,64),(1,96),(8,64),(32,128))]
    sites += [("stable",n,h,True) for n,h in ((1,32),(1,96),(32,512))]
    return sites


def grid():
    rows = []
    for locked in (False,True):
        for n in (1,8,32):
            for h in range(1,513):
                for p in PRICES:
                    cert = certificate(n,h,p,common_minimum=locked)
                    out = [decide(cert,activate(p),k) for k in QUOTES]
                    rows.append([locked,n,h,p,cert,out[0]["backend_verdict"],out[0]["adaptive"],
                                 out[0]["information_ceiling"],[v["information_verdict"] for v in out]])
    return rows


def freeze(directory):
    (directory/"grid.json.gz").write_bytes(archived(grid()))
    (directory/"permit.json").write_bytes(encode(build()))
    sites = []
    packets = None
    for i,(profile,n,h,locked) in enumerate(contracts()):
        options = []
        for p in PRICES:
            cert = certificate(n,h,p,common_minimum=locked)
            decision = decide(cert,activate(p),161803)
            study = i<6 and decision["information_verdict"]=="open"
            researched = decision["adaptive"]
            if study:
                from experiments.distinction_007e.receipts import provision
                from experiments.distinction_007e.controller import admit, gate_cost
                if packets is None:
                    packets,_ = provision("896445f45d7225101b1ae830313276ea39b67bfb648e231fd082325776fd2325")
                packet = packets[i]
                if gate_cost()!=161803:
                    raise ValueError("unexpected historical fee")
                researched = admit(bytes.fromhex(packet["receipt"]),bytes.fromhex(packet["pin"]),p,n)
            options.append({"price":p,"certificate":cert,"decision":decision,"study":study,
                            "researched":researched})
        sites.append({"profile":profile,"n":n,"h":h,"locked":locked,"options":options})
    (directory/"plan.json").write_bytes(encode(sites))


def draws(seed, i, site, pool, weights):
    from experiments.distinction_007d.collect import regime
    profile = site["profile"]
    sequences = []
    for j in range(site["n"]):
        child = hashlib.sha256(f"{seed}/{i}/{j//8}".encode()).hexdigest()
        start = base.order(hashlib.sha256(f"{child}/{profile}".encode()).hexdigest())[j%8]
        tasks = []
        for t in range(site["h"]):
            stream = base.Stream(child,f"{profile}/{j%8}/t/{t}")
            rule, = base.draws(pool,weights[regime(profile,start,t)],1,stream)
            tasks.append(rule)
        sequences.append(tasks)
    return "\n".join(json.dumps(s,separators=(",",":")) for s in sequences)+"\n"


def execute(mode, site, price, target_input, expected, study=False, packet=None):
    cmd = [sys.executable,"-m","experiments.distinction_008a.worker",mode,
           str(site["n"]),str(site["h"]),str(price)]
    if site["locked"]:
        cmd.append("--locked")
    if packet is not None:
        cmd += ["--receipt",packet["receipt"],"--pin",packet["pin"]]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
        try:
            launch = json.loads(child.stdout.readline())
            if launch != {"adaptive":expected,"study":study,"optional_loaded":expected,"monitor_loaded":study}:
                raise ValueError("launch differs from pre-allocation disposition")
            output,_ = child.communicate(target_input)
            if child.returncode:
                raise ValueError("uncertified execution")
            records = json.loads(output)
            return records, {"launch":launch,"digest":hashlib.sha256(encode(records)).hexdigest(),
                             "releases":sum(len(s["tasks"]) for s in records)}
        finally:
            if child.poll() is None:
                child.kill()


def collect(directory):
    from experiments.distinction_007e.receipts import provision
    seed = (directory/"seed.txt").read_text().strip()
    if len(bytes.fromhex(seed))!=32:
        raise ValueError("invalid seed")
    sites = json.loads((directory/"plan.json").read_bytes())
    permit = json.loads((directory/"permit.json").read_bytes())
    _,_,pool,weights = base.public()
    permitted = [row[0] for row in permit["rows"]]
    packets = None
    dispatch = []
    for i,site in enumerate(sites):
        material = draws(seed,i,site,permitted if site["locked"] else pool,weights)
        ref = {}
        for a in ("eager","adaptive"):
            traces,run = execute(a,site,128,material,a=="adaptive")
            (directory/f"site-{i:02}-{a}.json.gz").write_bytes(archived(traces))
            ref[a=="adaptive"] = run["digest"]
        prices = []
        for o in site["options"]:
            runs = {}
            for mode in (("price","proof","investigate") if i<6 else ("price","proof")):
                study = mode=="investigate" and o["study"]
                choice = {"price":activate(o["price"]),"proof":o["decision"]["adaptive"],
                          "investigate":o["researched"]}[mode]
                if study and packets is None:
                    packets,_ = provision("896445f45d7225101b1ae830313276ea39b67bfb648e231fd082325776fd2325")
                _,run = execute(mode,site,o["price"],material,choice,study,packets[i] if study else None)
                if run["digest"]!=ref[choice]:
                    raise ValueError("prediction or chronology mismatch")
                runs[mode] = run
            prices.append(runs)
        dispatch.append(prices)
    (directory/"dispatch.json").write_bytes(encode(dispatch))
