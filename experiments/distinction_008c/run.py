"""Key-bearing offline run. No private key is serialized or included in an artifact."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_007c.collect import archived
from experiments.distinction_008a.run import encode
from experiments.distinction_008b.run import HERE as PREVIOUS
from . import bridge
from .gate import Gate
from .measurement import ROOT, measure
from .statements import CLOCK, DISABLE, EPOCH, REVOKE, ZERO, digest, issue, keygen, order, public

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((PREVIOUS/"evidence"/name).read_bytes())


def collect(folder):
    signer,admin,recorder = (keygen() for _ in range(3))
    plan = read("schedule.json")
    import gzip
    baseline = json.loads(gzip.decompress((PREVIOUS/"evidence/sessions.json.gz").read_bytes()))
    keys = [public(k) for k in (signer,admin,recorder)]
    measurements = measure()
    signed = {"public_keys":[k.hex() for k in keys],"grants":{},"orders":[],"receipts":[]}
    traces = []
    with TemporaryDirectory() as tmp:
        db = Path(tmp)/"state.db"
        gate = Gate(db,keys[:2],recorder,ROOT)
        gate.setup(measurements[1])
        grants = {}
        def change(op,value=0,subject=ZERO):
            command = order(admin,len(signed["orders"])+1,op,value,subject)
            gate.apply(command)
            signed["orders"].append(command.hex())
        for i,(pin,first,_) in enumerate(plan["visits"]):
            if i==128:
                for previous in grants.values():
                    change(REVOKE,subject=digest(previous))
                change(EPOCH,2)
            change(CLOCK,i)
            bundle = plan["packages"][pin]
            live,packet = bytes.fromhex(bundle["contract"]),bytes.fromhex(bundle["proof"])
            if first:
                start = i//128*128
                grants[pin] = issue(signer,live,packet,measurements,start,start+128)
                signed["grants"][pin] = grants[pin].hex()
            targets = [row[1] for row in baseline[i]["price"][1]["tasks"]]
            opened,closed,trace = bridge.serve(gate,i,live,packet,grants[pin],targets)
            if trace!=baseline[i]["shared"][1] or gate.history(i)!=(opened,closed):
                raise ValueError("signed deployment mismatch")
            traces.append(trace)
            signed["receipts"].append([opened.hex(),closed.hex()])
        for pin,grant in grants.items():
            if pin in {v[0] for v in plan["visits"][128:]}:
                change(REVOKE,subject=digest(grant))
        change(DISABLE)
        gate.db.close()
        # File allocation can vary across SQLite builds. Retain it as a machine
        # observation. The portable tariff separately reserves a fixed bounded file.
        observed = db.stat().st_size
        if observed>262144:
            raise ValueError("journal store exceeded reserved capacity")
    (folder/"authenticated.json").write_bytes(encode(signed))
    (folder/"sessions.json.gz").write_bytes(archived(traces))
    return observed
