"""Matched, fresh-key, single-tenant deployment. Metering is outside the authorization predicate."""
import argparse
from collections import Counter
from contextlib import contextmanager
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import sqlite3
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace
from unittest.mock import patch

from experiments.distinction_008d import run as old
from experiments.distinction_008d.gate import Gate
from . import broker

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"distinction_008b/evidence"
ROOT = HERE.parents[1]


def dump(path, value):
    path.write_bytes(old.encode(value))


@contextmanager
def latency(cls, times):
    protect = cls.protect
    def timed(self, job, live, packet, grant, output=None):
        start = time.perf_counter_ns()
        raw = protect(self, job, live, packet, grant, output)
        times["dispatch" if output is None else "publish"].append(time.perf_counter_ns()-start)
        return raw
    with patch.object(cls, "protect", timed):
        yield


@contextmanager
def checkpoint_meter():
    # Delegate every update and digest to real SHA-256; count the bytes presented by upstream.
    from wolfalibi import history_authority as native
    from .profile import priced
    meter = Counter()
    class Hash:
        def __init__(self, data=b""):
            self.inner = hashlib.sha256(data)
            self.size = len(data)
        def update(self, data):
            self.inner.update(data)
            self.size += len(data)
        def hexdigest(self):
            meter["state_hashes"] += 1
            meter["state_bytes"] += self.size
            meter["state_sha_ticks"] += priced(self.size)
            return self.inner.hexdigest()
    with patch.object(native, "hashlib", SimpleNamespace(sha256=Hash)):
        yield meter


def wolf_fleet(directory, root):
    import alibi
    from .profile import Image, Store
    plan = json.loads((OLD/"schedule.json").read_bytes())
    baseline = json.loads(gzip.decompress((OLD/"sessions.json.gz").read_bytes()))
    issuer, admin, recorder = (alibi.Signer() for _ in range(3))
    keys = [k.pub.hex() for k in (issuer,admin,recorder)]
    public = dict(keys=keys,orders=[],grants={},receipts=[],physical_traces=[])
    grants = {}
    image = Image(root)
    approved = image.measure()
    gate = Store(directory,root,issuer.pub,admin.pub,recorder,approved[1],create=True)
    def order(op, value=0, subject=broker.ZERO):
        raw = broker.sign(admin,b"W8EA",broker.ORDER,len(public["orders"])+1,op,value,subject)
        gate.apply(raw)
        public["orders"].append(raw.hex())
    for i,(pin,_,active) in enumerate(plan["visits"]):
        if i==128:
            for g in grants.values():
                order(3,subject=broker.digest(g))
            order(2,2)
        order(1,i)
        bundle = plan["packages"][pin]
        live,proof = (bytes.fromhex(bundle[k]) for k in ("contract","proof"))
        if pin not in grants:
            start = i//128*128
            grants[pin] = broker.grant(issuer,live,proof,approved,start,start+128)
            public["grants"][pin] = grants[pin].hex()
        targets = [r[1] for r in baseline[i]["price"][1]["tasks"]]
        a,b,trace = broker.serve(gate,i,live,proof,grants[pin],targets)
        if trace != baseline[i]["shared"][1]:
            raise ValueError("different worker result")
        public["receipts"].append([a.hex(),b.hex()])
        public["physical_traces"].append(trace)
    for g in list(grants.values())[4:]:
        order(3,subject=broker.digest(g))
    order(4)
    # Read-only evidence collection after retirement. Authenticate the final state independently.
    with sqlite3.connect(gate._db.as_uri()+"?mode=ro",uri=True) as db:
        saved = list(db.execute("SELECT kind,subject,binding FROM decisions WHERE kind IN ('dispatch','publish')"))
    if len(saved)!=512 or any(public["receipts"][int(job)][int(kind=="publish")]!=wire for kind,job,wire in saved):
        raise ValueError("durable receipts differ from delivered receipts")
    schema = []
    for label,path in (("main",gate._db),("retained",gate._head)):
        with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as db:
            schema.extend([label,*item] for item in db.execute("SELECT type,name,sql FROM sqlite_schema ORDER BY type,name"))
            if label=="retained":
                public["head_signature"] = db.execute("SELECT signature FROM head WHERE id=1").fetchone()[0]
    public["schema"] = schema
    sizes = [p.stat().st_size for p in (gate._db,gate._head)]
    return public, dict(image=image.meter+gate.image.meter,approved=approved[1].hex(),
                        reservations=[(s+262143)//262144*262144 for s in sizes]),sizes


def io():
    return {k:int(v) for line in Path("/proc/self/io").read_text().splitlines() for k,v in [line.split(":")]}


def run(arm, folder):
    # Includes fleet initialization, provisioning, authority, real workers and retirement.
    # Evidence file compression and offline evaluators are outside the deployment interval.
    times = dict(dispatch=[],publish=[])
    start = time.perf_counter_ns()
    before = io()
    if arm == "vce":
        plan = json.loads((OLD/"schedule.json").read_bytes())
        baseline = json.loads(gzip.decompress((OLD/"sessions.json.gz").read_bytes()))
        with TemporaryDirectory() as tmp, TemporaryDirectory(dir="/dev/shm") as img, latency(Gate,times):
            root,path = Path(img),Path(tmp)/"fleet.db"
            old.copy_image(root)
            tenant = old.Tenant(path,root,"1110")
            tenant.setup()
            for i,(pin,_,action) in enumerate(plan["visits"]):
                bundle = plan["packages"][pin]
                live,proof = (bytes.fromhex(bundle[k]) for k in ("contract","proof"))
                targets = [r[1] for r in baseline[i]["price"][1]["tasks"]]
                def stage(active):
                    if active!=action:
                        raise ValueError("dispatch action")
                    return old.execute(root,live,proof,targets,active)
                trace = tenant.visit(i,pin,live,proof,stage)
                if trace!=baseline[i]["shared"][1]:
                    raise ValueError("worker trace")
                tenant.public.setdefault("physical_traces",[]).append(trace)
            tenant.finish()
            for job,pair in enumerate(tenant.public["receipts"]):
                if [raw[-64:].hex() for raw in tenant.gate.history(job)]!=[raw[-128:] for raw in pair]:
                    raise ValueError("durable receipts")
            public = tenant.public
            sizes = [path.stat().st_size]
            meter = dict(tenant.gate.image.meter)
            ref = json.loads((HERE.parent/"distinction_008c/evidence/report.json").read_bytes())["economics"]
            auth = dict(tenant.gate.meter,retained_claim_sites=tenant.retained)
            bill = old.invoice("1110",meter,auth,262144*((sizes[0]+262143)//262144),ref)
            meters = {"invoice":bill,"measurement":meter}
            tenant.gate.close()
    else:
        from .profile import Store
        with TemporaryDirectory() as tmp, TemporaryDirectory(dir="/dev/shm") as img:
            root = Path(img)
            old.copy_image(root)
            with latency(Store,times), checkpoint_meter() as meter:
                public,meters,sizes = wolf_fleet(Path(tmp),root)
            meters["checkpoint"] = dict(meter)
    elapsed = time.perf_counter_ns()-start
    after = io()
    usage = [resource.getrusage(w) for w in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    metrics = dict(wall_ns=elapsed, boundary_ns=times, database_bytes=sizes,
                   cpu_seconds=[u.ru_utime+u.ru_stime for u in usage],
                   peak_kib=[u.ru_maxrss for u in usage], proc_io={k:after[k]-v for k,v in before.items()})
    old.archive(folder/(arm+".json.gz"),public)
    dump(folder/(arm+"-meters.json"),meters)
    dump(folder/(arm+"-runtime.json"),metrics)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm",choices=("vce","wolf"))
    parser.add_argument("folder",type=Path)
    args = parser.parse_args()
    run(args.arm,args.folder)
