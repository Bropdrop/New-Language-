"""Offline qualification and paired deployment driver. The worker receives no allocation metadata."""
import hashlib
import json
import subprocess
import sys
from experiments.distinction_007b import experiment as base
from experiments.distinction_007b.world import catalogue
from experiments.distinction_007c.collect import archived
from experiments.distinction_007d.collect import regime
from .controller import admit, gate_cost
from .price_only import activate
from .receipts import HERE, PROFILES, provision

HISTORICAL = "896445f45d7225101b1ae830313276ea39b67bfb648e231fd082325776fd2325"
PRICES = (128, 8192)


def encode(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def freeze():
    packets, provisioning = provision(HISTORICAL)
    sites = []
    for i, packet in enumerate(packets):
        def choice(item, p):
            return admit(bytes.fromhex(item["receipt"]),bytes.fromhex(item["pin"]),p,32)
        sites.append({**packet,"choices":[choice(packet,p) for p in PRICES],
                      "matched":[choice(packets[(i+1)%6],p) for p in PRICES]})
    return {"history":HISTORICAL,"provisioning":provisioning,"gate_cost":gate_cost(),
            "prices":PRICES,"price_only":[activate(p) for p in PRICES],"sites":sites}


def target_programs(seed, site, pool, weights, programs):
    material = []
    for group in range(4):
        child = hashlib.sha256(f"{seed}/{group}".encode()).hexdigest()
        salt = hashlib.sha256(f"{child}/{site}".encode()).hexdigest()
        for i, initial in enumerate(base.order(salt)):
            terms = []
            for t in range(512):
                row = weights[regime(site,initial,t)]
                table, = base.draws(pool,row,1,base.Stream(child,f"{site}/{i}/t/{t}"))
                terms.append(programs[table].terms)
            material.append(json.dumps(terms,separators=(",",":")))
    return "\n".join(material)+"\n"


def execute(mode, packet, price, expected, material):
    args = [sys.executable,"-m","experiments.distinction_007e.worker",mode]
    if mode == "gate":
        args += ["--receipt",packet["receipt"],"--pin",packet["pin"],"--install-price",str(price)]
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as worker:
        try:
            header = json.loads(worker.stdout.readline())
            if header != {"purchased":expected,"optional_loaded":expected,"service_sheets":int(expected)}:
                raise ValueError("backend choice or lazy loading failure before task disclosure")
            records, _ = worker.communicate(material)
            if worker.returncode != 0:
                raise ValueError("incomplete deployment")
            return header, json.loads(records)
        finally:
            if worker.poll() is None:
                worker.kill()


def collect(seed, plan, directory):
    if len(bytes.fromhex(seed)) != 32:
        raise ValueError("invalid allocation")
    _,_,pool,weights = base.public()
    programs = catalogue()
    dispatch = []
    for i,site in enumerate(PROFILES):
        packet = plan["sites"][i]
        material = target_programs(seed,site,pool,weights,programs)
        anchors = {}
        for a in ("eager","adaptive"):
            header, streams = execute(a,packet,128,a=="adaptive",material)
            (directory/f"{site}-{a}.json.gz").write_bytes(archived(streams))
            anchors[a] = hashlib.sha256(encode(streams)).hexdigest()
        runs = []
        for price,purchase in zip(PRICES,packet["choices"],strict=True):
            header, streams = execute("gate",packet,price,purchase,material)
            digest = hashlib.sha256(encode(streams)).hexdigest()
            if digest != anchors["adaptive" if purchase else "eager"]:
                raise ValueError("gated decisions or releases differ from selected backend")
            runs.append({"launch":header,"trace_sha256":digest,"releases":sum(len(s["tasks"]) for s in streams)})
        dispatch.append(runs)
    (directory/"dispatch.json").write_bytes(encode(dispatch))
