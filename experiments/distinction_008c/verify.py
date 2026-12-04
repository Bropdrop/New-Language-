"""Independent OpenSSL signature, chronology, workload, outcome and invoice verification."""
import gzip
import hashlib
import json
import struct
import subprocess
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_008b import verify as prior

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent/"distinction_008b/evidence"
need = prior.require
encode = prior.encode
def hash_bytes(data):
    return hashlib.sha256(data).digest()


def read(path):
    return json.loads(path.read_bytes())


def footprint():
    legacy = (OLD/"image.sha256").read_bytes()
    rows = list(legacy.decode().splitlines(keepends=True))
    for line in rows:
        expected,name = line.rstrip().split("  ",1)
        need(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,"legacy image")
    extra = []
    for n in ("PROTOCOL.md","statements.py","measurement.py","gate.py","bridge.py"):
        path = HERE/n
        extra.append(hashlib.sha256(path.read_bytes()).hexdigest()+"  "+str(path.relative_to(ROOT))+"\n")
    raw = legacy+"".join(extra).encode()
    def hashed(n):
        return n+64*((n+72)//64)
    sizes = [(ROOT/line.rstrip().split("  ",1)[1]).stat().st_size for line in rows+extra]
    return hash_bytes(raw),sum(map(hashed,sizes))+hashed(len(legacy))+hashed(len(raw))


class OpenSSL:
    def __init__(self,folder,keys):
        self.folder = folder
        self.checks = Counter()
        need(len(keys)==len(set(keys))==3,"role separation")
        for name,key in zip(("issuer","admin","gate"),keys):
            pub = bytes.fromhex(key)
            need(len(pub)==32,"public key width")
            (folder/name).write_bytes(bytes.fromhex("302a300506032b6570032100")+pub)

    def check(self,role,hex_blob,expected):
        blob = bytes.fromhex(hex_blob)
        need(len(blob)==len(expected)+64 and blob[:-64]==expected,"unearned "+role+" statement")
        message,signature = self.folder/"message",self.folder/"signature"
        message.write_bytes(expected)
        signature.write_bytes(blob[-64:])
        cmd = ["openssl","pkeyutl","-verify","-pubin","-inkey",str(self.folder/role),"-keyform","DER",
               "-rawin","-in",str(message),"-sigfile",str(signature)]
        need(subprocess.run(cmd,capture_output=True).returncode==0,"independent signature check")
        self.checks[role] += 1
        return hash_bytes(blob)


def account(items,traces,scan,history,params,order_count):
    # Tariff counts logical bytes and fixed-width primitives independent of key values.
    def H(n):
        return n+64*((n+72)//64)
    # Sizes independently obtained from the wire fields below.
    grant = 4+2+4+4+3*32+64
    command = 4+4+1+4+32+64
    receipt = 4+4+1+1+2+4+32+32+64
    n,k = len(items),len({x["pin"] for x in items})
    tx = 1+order_count+2*n
    signs = k+order_count+2*n
    verifies = order_count+4*n
    b = Counter()
    b["fleet_software"] = 8*sum((HERE/f).stat().st_size for f in
        ("statements.py","measurement.py","gate.py","bridge.py","PROTOCOL.md"))
    b["client_software"] = 8*n*(HERE/"bridge.py").stat().st_size
    b["role_generation_provision_retire"] = 3*4096+3*(8*32*3+256)
    b["signatures"] = 4096*(signs+verifies)
    b["runtime_measurement"] = (2*n+1)*scan
    b["db_reserved_storage_and_state"] = 8*(262144+512)
    b["journal_io_and_checks"] = tx*(2*4096+256)
    b["log_retention"] = sum(2*i*receipt+32*i+3*32 for i in range(1,n+1))
    signed_bytes = order_count*command+n*grant+2*n*receipt
    b["traffic"] = 8*signed_bytes
    b["buffers_parse"] = 10*signed_bytes
    b["retained_grants_and_admin_evidence"] = 8*(k*grant+order_count*command)
    b["message_hashing"] = sum(2*(H(x["descriptor"])+H(x["packet"])+H(grant))+2*H(grant)
                              +H(x["descriptor"])+H(x["packet"])+H(len(encode(t))) for x,t in zip(items,traces))
    b["message_hashing"] += H(96)+k*H(grant)
    distinct = {x["key"]:x for x in items}
    b["repeat_semantic_issuance"] = sum(prior.accounts.insertion(x,params)["semantic_verification"]+
                                        H(x["descriptor"])+H(x["packet"]) for x in distinct.values())
    initial = history["primary"]["shared_total"]
    base = history["primary"]["price_total"]
    return {"price_only":base,"original_shared":initial,"security":dict(b),"security_total":sum(b.values()),
            "protected_total":initial+sum(b.values()),"protected_minus_price":initial+sum(b.values())-base,
            "incremental_budget_to_tie":base-initial,"one_scan":scan,"scans":2*n+1,"transactions":tx,
            "signs":signs,"live_verifications":verifies,"signed_bytes_transmitted":signed_bytes,
            "zero_signature_and_two_generation_scans_minus_price":
                initial+sum(b.values())-b["signatures"]-(2*n-1)*scan-base}


def audit(folder):
    public,items,params,_ = prior.public(OLD)
    _,_,weights,paths,lens,fees = public
    history = read(OLD/"report.json")
    schedule = read(OLD/"schedule.json")
    signed = read(folder/"authenticated.json")
    traces = json.loads(gzip.decompress((folder/"sessions.json.gz").read_bytes()))
    need(len(traces)==len(signed["receipts"])==256 and set(signed["grants"])==set(schedule["packages"]),
         "fleet scope")
    system,scan = footprint()
    seed = (OLD/"seed.txt").read_text().strip()
    prev = prior.old.read_gzip(OLD/"sessions.json.gz")
    with TemporaryDirectory() as tmp:
        verifier = OpenSSL(Path(tmp),signed["public_keys"])
        serials,revoked = {},set()
        seq = queries = changed = 0
        zero = bytes(32)
        def order(op,val,sub=zero):
            nonlocal seq
            seq += 1
            verifier.check("admin",signed["orders"][seq-1],struct.pack(">4sIBI",b"V8CA",seq,op,val)+sub)
        for i,(it,row,trace) in enumerate(zip(items,signed["receipts"],traces,strict=True)):
            ep = 1+i//128
            if i==128:
                for s in serials.values():
                    order(3,0,s)
                    revoked.add(s)
                order(2,2)
            order(1,i)
            pin = it["pin"]
            if pin not in serials:
                bundle = schedule["packages"][pin]
                live,proof = bytes.fromhex(bundle["contract"]),bytes.fromhex(bundle["proof"])
                start = 128*(ep-1)
                payload = struct.pack(">4sHII",b"V8CG",ep,start,start+128)+hash_bytes(live)+hash_bytes(proof)+system
                serials[pin] = verifier.check("issuer",signed["grants"][pin],payload)
            serial = serials[pin]
            need(serial not in revoked and len(row)==2,"revoked release")
            profile = prior.prior.PROFILES[(i//4)%6]
            truth = next(prior.old.truths(seed,i,dict(profile=profile,n=1,h=96),it["support"],weights))
            need(trace==prev[i]["shared"][1],"backend diverged")
            meters = prior.old.stream_invoice(trace,truth,it["active"],paths,lens,fees)
            queries += meters["target_queries"]
            changed += it["active"]!=(it["tariff"]==8192)
            for phase,value in enumerate(row,1):
                body = struct.pack(">4sIBBHI",b"V8CR",i,phase,int(it["active"]),ep,i)+serial
                body += zero if phase==1 else hash_bytes(encode(trace))
                verifier.check("gate",value,body)
        for s in list(serials.values())[4:]:
            order(3,0,s)
        order(4,0)
        need(seq==len(signed["orders"]),"unaccounted administration")
        return {"sites":len(items),"target_releases":256*96,"target_queries":queries,"changes_from_price":changed,
                "output_errors":0,"independent_signatures":dict(verifier.checks),
                "order_count":seq,"economics":account(items,traces,scan,history,params,seq),
                "experimental_model_calls":0,"paid_inference_calls":0,"independently_held_out_families":0}
