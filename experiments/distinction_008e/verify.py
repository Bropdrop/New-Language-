"""Independent signed-byte, chronological state, checkpoint and worker replay. No authority import."""
import gzip
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from experiments.distinction_008d import verify as prior
from .tariff import invoice

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sha = lambda data: hashlib.sha256(data).digest()
read = prior.read
need = prior.need
# The consumer encoding includes a newline; native WolfAlibi canonical JSON does not.
def canon(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def wire_image(wolf):
    frozen = read(HERE/"image_files.json")
    rows = []
    size = work = 0
    def H(n):
        return n+64*((n+72)//64)
    for prefix,base,names in (("",ROOT,frozen["worker"]),("profile/",HERE,
                ("PROTOCOL.md","image_files.json","profile.py","broker.py")),("wolf/",wolf,frozen["upstream"])):
        for n in names:
            raw = (base/n).read_bytes()
            rows.append(sha(raw).hex()+"  "+prefix+n+"\n")
            work += H(len(raw))
            if len(rows)>19:
                size += len(raw)
    legacy = "".join(rows[:19]).encode()
    need(legacy==(prior.OLD/"image.sha256").read_bytes(),"legacy measurement")
    manifest = "".join(rows).encode()
    return sha(manifest),len(rows),work+H(len(legacy))+H(len(manifest)),size


def load_run(folder,arm):
    return json.loads(gzip.decompress((folder/(arm+".json.gz")).read_bytes()))


class Journal:
    def __init__(self,policy,schema):
        self.policy,self.schema = policy,schema
        need(schema==SCHEMA,"unexpected native schema")
        self.rows = {}
        self.time = 0
        self.count = self.volume = self.work = 0

    def snapshot(self):
        start = ["QUORVANE_HISTORY_ACCESS_STATE_V1",self.policy,self.time]
        b = b"\n".join(map(canon,[start,*self.schema,*([*k,v] for k,v in sorted(self.rows.items()))]))
        self.count += 1
        self.volume += len(b)
        self.work += len(b)+64*((len(b)+72)//64)
        return sha(b).hex()

    def set_state(self,seq,epoch,disabled):
        self.rows["control","current"] = json.dumps([seq,self.time,epoch,0,disabled])


# Explicit upstream DDL and the profile view. SQLite also exposes the unique primary-key index.
SCHEMA = [
    ["main","index","sqlite_autoindex_decisions_1",None],
    ["main","table","configuration","CREATE TABLE configuration (id INTEGER PRIMARY KEY CHECK(id=1), policy TEXT NOT NULL, watermark INTEGER NOT NULL)"],
    ["main","table","decisions","CREATE TABLE decisions (kind TEXT NOT NULL, subject TEXT NOT NULL, binding TEXT NOT NULL, PRIMARY KEY(kind, subject))"],
    ["main","view","revoked","CREATE VIEW revoked AS SELECT subject AS grant_id FROM decisions WHERE kind='revoked'"],
    ["retained","table","head","CREATE TABLE head (id INTEGER PRIMARY KEY CHECK(id=1), signature TEXT NOT NULL)"],
]


def wolf_check(auth,meters,items,plan,traces,reference,wolf):
    image,nfiles,scan,code = wire_image(wolf)
    need(meters["approved"]==image.hex(),"image identity")
    keys = [bytes.fromhex(k) for k in auth["keys"]]
    need(len(keys)==len(set(keys))==3,"role separation")
    peer = dict(pid=1,uid=1000,gid=1000,start_ticks=1,boot_id="00000000-0000-0000-0000-000000000000",
                exe_sha256="01"*32,argv_sha256="02"*32,source_sha256="03"*32)
    policy = sha(b"W8E1"+b"".join(keys)+image+canon(peer)).hex()
    journal = Journal(policy,auth["schema"])
    journal.set_state(0,1,0)
    journal.snapshot()
    serials = {}
    seq,ep,off = 0,1,0
    counted = [0,0,0]
    def verify(role,wire,body):
        raw = bytes.fromhex(wire)
        need(len(raw)==len(body)+64 and raw[:-64]==body,"signed semantics")
        Ed25519PublicKey.from_public_bytes(keys[role]).verify(raw[-64:],body)
        counted[role] += 1
        return sha(raw)
    def command(op,value=0,sub=bytes(32)):
        nonlocal seq,ep,off
        journal.snapshot()
        seq += 1
        verify(1,auth["orders"][seq-1],b"W8EA\0"+struct.pack(">IBI",seq,op,value)+sub)
        if op==1:
            journal.time = value
        elif op==2:
            ep = value
        elif op==3:
            journal.rows["revoked",sub.hex()] = ""
        elif op==4:
            off = 1
        journal.set_state(seq,ep,off)
        journal.snapshot()
    need(len(auth["receipts"])==256 and auth["physical_traces"]==traces,"physical worker coverage")
    for job,it in enumerate(items):
        if job==128:
            for serial in serials.values():
                command(3,sub=serial)
            command(2,2)
        command(1,job)
        pin = it["pin"]
        if pin not in serials:
            entry = plan["packages"][pin]
            body = b"W8EG\0"+struct.pack(">HII",ep,128*(ep-1),128*ep)
            body += sha(bytes.fromhex(entry["contract"]))+sha(bytes.fromhex(entry["proof"]))+image
            serials[pin] = verify(0,auth["grants"][pin],body)
        pair = auth["receipts"][job]
        need(len(pair)==2,"missing protected decision")
        for phase,wire in enumerate(pair,1):
            result = bytes(32) if phase==1 else sha(prior.encode(traces[job]))
            body = b"W8ER\0"+struct.pack(">IBBHI",job,phase,it["active"],ep,job)+serials[pin]+result
            verify(2,wire,body)
            journal.snapshot()
            journal.rows[("dispatch","publish")[phase-1],str(job)] = wire
            journal.snapshot()
    for serial in list(serials.values())[4:]:
        command(3,sub=serial)
    command(4)
    need(seq==len(auth["orders"])==266 and set(serials)==set(auth["grants"]),"administrative completeness")
    need(counted==[8,266,512],"signature coverage")
    checkpoint=dict(state_hashes=journal.count,state_bytes=journal.volume,state_sha_ticks=journal.work)
    need(checkpoint==meters["checkpoint"],"state work")
    msg = b"quorvane/finance/history/access-state/v1\0"+canon(
        {"policy_sha256":policy,"state_sha256":journal.snapshot()})
    Ed25519PublicKey.from_public_bytes(keys[2]).verify(bytes.fromhex(auth["head_signature"]),msg)
    expected = dict(scans=1025,file_reads=1025*nfiles,sha_ticks=1025*scan)
    need(meters["image"]==expected,"runtime work")
    need(meters["reservations"]==[262144,262144],"journal capacity changed")
    return invoice(meters,meters["reservations"],list(map(prior.encode,traces)),items,reference,code,len(canon(peer)))


def audit(folder,wolf):
    population,items,_,_ = prior.reference.prior.public(prior.OLD)
    _,_,weights,paths,lengths,fees = population
    plan = read(prior.OLD/"schedule.json")
    seed = (prior.OLD/"seed.txt").read_text().strip()
    reference = read(prior.REF/"report.json")["economics"]
    traces = [t["shared"][1] for t in prior.reference.prior.old.read_gzip(prior.OLD/"sessions.json.gz")]
    q = released = 0
    for i,(trace,it) in enumerate(zip(traces,items,strict=True)):
        spec = dict(n=1,h=96,profile=prior.reference.prior.prior.PROFILES[(i//4)%6])
        truth = next(prior.reference.prior.old.truths(seed,i,spec,it["support"],weights))
        meter = prior.reference.prior.old.stream_invoice(trace,truth,it["active"],paths,lengths,fees)
        q += meter["target_queries"]
        released += meter["target_releases"]
    vce,w = (load_run(folder,a) for a in ("vce","wolf"))
    need(set(vce["keys"]).isdisjoint(w["keys"]),"authority keys overlap")
    need(vce["physical_traces"]==traces,"VCE task evidence")
    with TemporaryDirectory() as tmp:
        external = prior.reference.OpenSSL(Path(tmp),vce["keys"])
        need(prior.signed_run("1110",vce,items,plan,prior.public_image()[0],traces,external)==786,"VCE coverage")
    vm = read(folder/"vce-meters.json")
    ref = read(prior.HERE/"evidence/matrix.json")["rows"]["1110"]
    need(vm["invoice"]==ref["invoice"] and vm["measurement"]==ref["measurement"],"VCE tariff changed")
    winvoice = wolf_check(w,read(folder/"wolf-meters.json"),items,plan,traces,reference,wolf)
    return dict(vce=vm["invoice"],wolf=winvoice,price_only=reference["price_only"],sites_per_arm=256,
                releases_per_arm=released,target_queries_per_arm=q,public_statements_per_arm=786,
                wolf_verified_final_heads=1,independent_families=0,experimental_model_calls=0,paid_inference_calls=0)
