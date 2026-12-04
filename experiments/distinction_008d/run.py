"""Execute real authority operations for the factorial, with matched independent load for shared storage."""
import gzip
import itertools
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_008a.run import encode
from experiments.distinction_008c.statements import CLOCK,DISABLE,EPOCH,REVOKE,ZERO,digest,issue,keygen,order,public
from .accounts import invoice
from .gate import Gate
from .image import FILES,ROOT
from .worker import execute,serve

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"distinction_008b/evidence"
PROFILES = tuple("".join(v) for v in itertools.product("01",repeat=4))


def copy_image(root):
    for name in FILES:
        dst = root/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/name,dst)


def archive(path,data):
    import io
    buf = io.BytesIO()
    with gzip.GzipFile(filename="",fileobj=buf,mode="wb",mtime=0) as f:
        f.write(encode(data))
    path.write_bytes(buf.getvalue())


class Tenant:
    def __init__(self,db,root,profile):
        self.keys = [keygen() for _ in range(3)]
        pubs = [public(k) for k in self.keys]
        self.gate = Gate(db,pubs[:2],self.keys[2],root,profile)
        self.public = {"keys":[k.hex() for k in pubs],"orders":[],"grants":{},"receipts":[]}
        self.grants = {}
        self.retained = 0

    def setup(self):
        self.image = self.gate.image.measure()
        self.gate.setup(self.image[1])

    def command(self,op,val=0,subject=ZERO):
        raw = order(self.keys[1],len(self.public["orders"])+1,op,val,subject)
        self.gate.apply(raw)
        self.public["orders"].append(raw.hex())

    def visit(self,i,pin,live,packet,stage):
        if i==128:
            for g in self.grants.values():
                self.command(REVOKE,subject=digest(g))
            self.command(EPOCH,2)
        self.command(CLOCK,i)
        if pin not in self.grants:
            start = (i//128)*128
            raw = issue(self.keys[0],live,packet,self.image,start,start+128)
            self.public["grants"][pin] = raw.hex()
            self.grants[pin] = raw
        x,y,trace = serve(self.gate,i,live,packet,self.grants[pin],stage)
        self.public["receipts"].append([x.hex(),y.hex()])
        self.retained += self.gate.db.execute("SELECT count(*) FROM claims WHERE ns=?",(self.gate.ns,)).fetchone()[0]
        return trace

    def finish(self):
        for g in list(self.grants.values())[4:]:
            self.command(REVOKE,subject=digest(g))
        self.command(DISABLE)


def exercise(profile,physical=False):
    schedule = json.loads((OLD/"schedule.json").read_bytes())
    baseline = json.loads(gzip.decompress((OLD/"sessions.json.gz").read_bytes()))
    economics = json.loads((HERE.parent/"distinction_008c/evidence/report.json").read_bytes())["economics"]
    with TemporaryDirectory(dir="/dev/shm") as tmp, TemporaryDirectory() as storage:
        root = Path(tmp)
        copy_image(root)
        path = Path(storage)/"fleet.db"
        tenants = [Tenant(path,root,profile) for _ in range(1+int(profile[3]))]
        tenants.sort(key=lambda t:t.gate.ns)
        for t in tenants:
            t.setup()
        for i,(pin,_,action) in enumerate(schedule["visits"]):
            entry = schedule["packages"][pin]
            live,packet = (bytes.fromhex(entry[k]) for k in ("contract","proof"))
            expected = baseline[i]["shared"][1]
            targets = [r[1] for r in baseline[i]["price"][1]["tasks"]]
            for j,t in enumerate(tenants):
                def stage(active):
                    if active!=action:
                        raise ValueError("incorrect dispatch")
                    return execute(root,live,packet,targets,active) if physical and j==0 else expected
                produced = t.visit(i,pin,live,packet,stage)
                if physical and j==0:
                    t.public.setdefault("physical_traces",[]).append(produced)
                if produced!=expected:
                    raise ValueError("private worker evidence differs")
        for t in tenants:
            t.finish()
            for job,recorded in enumerate(t.public["receipts"]):
                opened,closed = t.gate.history(job)
                # Fully reconstructed receipts are checked independently from the wire below.
                trace = baseline[job]["shared"][1]
                g = t.grants[schedule["visits"][job][0]]
                from experiments.distinction_008c.bridge import read_receipt
                for phase,full in enumerate((opened,closed),1):
                    checked = read_receipt(full,t.gate.receipt_public,job,phase,g,
                                           ZERO if phase==1 else digest(encode(trace)))
                    if checked!=schedule["visits"][job][2]:
                        raise ValueError("historical action mismatch")
                if any(not full.endswith(bytes.fromhex(raw)[-64:]) for full,raw in zip((opened,closed),recorded)):
                    raise ValueError("journal history mismatch")
        target = tenants[0]
        counts = dict(target.gate.meter,retained_claim_sites=target.retained)
        meter = dict(target.gate.image.meter)
        page = target.gate.db.execute("PRAGMA page_size").fetchone()[0]
        size = path.stat().st_size
        if page!=4096:
            raise ValueError("unpriced journal page size")
        reservation = 262144*((size+262143)//262144)
        bill = invoice(profile,meter,counts,reservation,economics)
        for t in tenants:
            t.gate.close()
        return ({"profile":profile,"measurement":meter,"auth":counts,"reservation":reservation,"invoice":bill},
                [t.public for t in tenants],size)


def matrix(folder,eligible):
    if not eligible:
        raise ValueError("no qualified candidates")
    records,auth,sizes = {},{},{}
    for p in PROFILES:
        records[p],auth[p],sizes[p] = exercise(p)
    winner = min(eligible,key=lambda p:(records[p]["invoice"]["security"],p))
    winner_row,physical,physical_size = exercise(winner,physical=True)
    if winner_row!=records[winner]:
        raise ValueError("physical winner invoice mismatch")
    archive(folder/"signed.json.gz",{"matrix":auth,"physical":physical})
    (folder/"matrix.json").write_bytes(encode({"rows":records,"eligible":sorted(eligible),"winner":winner}))
    return sizes,physical_size
