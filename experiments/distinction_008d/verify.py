"""Replay the matrix without importing the candidate gate, measurement, receipts, runner or tariff."""
import gzip
import hashlib
import itertools
import json
import struct
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from experiments.distinction_008c import verify as reference

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = HERE.parent/"distinction_008b/evidence"
REF = HERE.parent/"distinction_008c/evidence"
PROFILES = tuple("".join(v) for v in itertools.product("01",repeat=4))
need = reference.need
encode = reference.encode
read = reference.read
H = reference.hash_bytes


def public_image():
    legacy = (OLD/"image.sha256").read_bytes()
    old = [line.split("  ")[1] for line in legacy.decode().splitlines()]
    old += ["experiments/distinction_008c/"+n for n in ("PROTOCOL.md","statements.py","measurement.py","gate.py","bridge.py")]
    old += ["experiments/distinction_"+n for n in ("007b/experiment.py","007c/collect.py","008a/run.py",
                                                    "008b/run.py","008c/qualified.py")]
    old += ["experiments/distinction_008d/"+n for n in ("PROTOCOL.md","image.py","gate.py","receipt.py","worker.py")]
    material = b"".join((hashlib.sha256((ROOT/n).read_bytes()).hexdigest()+"  "+n+"\n").encode() for n in old)
    need(material.startswith(legacy),"wrong legacy tree")
    def priced(n):
        return n+64*((n+72)//64)
    return H(material),len(old),sum(priced((ROOT/n).stat().st_size) for n in old),priced(len(legacy))+priced(len(material))


def signed_run(p,auth,items,schedule,image,traces,external=None):
    need(len(auth["keys"])==len(set(auth["keys"]))==3 and len(auth["receipts"])==256,"roles or coverage")
    keys = [Ed25519PublicKey.from_public_bytes(bytes.fromhex(k)) for k in auth["keys"]]
    checked = 0
    def check(role,wire,body,detached=False):
        nonlocal checked
        raw = bytes.fromhex(wire)
        expected = body[9:16] if detached else body
        need(len(raw)==64+len(expected) and raw[:-64]==expected,"incorrect statement semantics")
        keys[role].verify(raw[-64:],body)
        full = body+raw[-64:]
        if external:
            external.check(("issuer","admin","gate")[role],full.hex(),body)
        checked += 1
        return H(full)
    seq = 0
    serials = {}
    def order(op,val,subject=bytes(32)):
        nonlocal seq
        seq += 1
        check(1,auth["orders"][seq-1],struct.pack(">4sIBI32s",b"V8CA",seq,op,val,subject))
    for i,it in enumerate(items):
        epoch = 1+i//128
        if i==128:
            for s in serials.values():
                order(3,0,s)
            order(2,2)
        order(1,i)
        pin = it["pin"]
        if pin not in serials:
            blob = schedule["packages"][pin]
            msg = struct.pack(">4sHII",b"V8CG",epoch,128*(epoch-1),128*epoch)
            msg += H(bytes.fromhex(blob["contract"]))+H(bytes.fromhex(blob["proof"]))+image
            serials[pin] = check(0,auth["grants"][pin],msg)
        row = auth["receipts"][i]
        need(len(row)==2,"missing protected phase")
        for phase,wire in enumerate(row,1):
            msg = struct.pack(">4sIBBHI",b"V8CR",i,phase,it["active"],epoch,i)+serials[pin]
            msg += bytes(32) if phase==1 else H(encode(traces[i]))
            check(2,wire,msg,p[2]=="1")
    for s in list(serials.values())[4:]:
        order(3,0,s)
    order(4,0)
    need(seq==len(auth["orders"])==266 and set(serials)==set(auth["grants"]),"wrong administration")
    return checked


def check_bill(p,row,items,ref,nfiles,work,manifests):
    events,cache,compact,shared = [int(c) for c in p]
    scans = 513
    passes = 1 if events else scans
    m = dict(file_hash_work=passes*work,file_reads=passes*nfiles,manifest_work=scans*manifests,
             measurements=scans,held_at_check=events*scans*nfiles)
    if events:
        m.update(lease_checks=512*nfiles,lease_attempts=nfiles)
    need(m==row["measurement"],"unearned image continuity")
    claims = sum(len({v["pin"] for v in items[:i]}) for i in range(1,257))*cache
    auth = dict(grant_verifies=8 if cache else 512,retained_claim_sites=claims)
    if cache:
        auth["hits"] = 504
    need(auth==row["auth"],"unearned reusable attestation")
    width = 71 if compact else 144
    bill = row["invoice"]
    r = row["reservation"]
    need(r in (262144,524288) and (shared or r==262144),"unexpected journal reservation")
    cost = ref["security"].copy()
    cost["fleet_software"] += 8*sum((HERE/f).stat().st_size for f in ("PROTOCOL.md","image.py","gate.py","receipt.py","worker.py"))
    cost["client_software"] += 2048*((HERE/"worker.py").stat().st_size+(HERE/"receipt.py").stat().st_size)
    cost.update(runtime_measurement=passes*work+513*manifests,
                lease_service=events*nfiles*(96+512*32+513*8),
                lease_state_setup_and_close=events*nfiles*640,namespace=768+64*779,
                db_reserved_storage_and_state=4096+8*r//(1+shared),
                signatures=ref["security"]["signatures"]-cache*504*4096,
                attestation_service=cache*(512*128+8*(174*8+256)+174*claims),
                context_reconstruction=compact*512*256)
    traffic = 266*109+256*174+512*width
    cost.update(traffic=traffic*8,buffers_parse=traffic*10,
                log_retention=(2*width+64+32*compact)*sum(range(1,257))+96*256)
    need(cost==bill["charges"] and bill["signed_bytes"]==traffic,"incorrect charge category")
    total = sum(cost.values())
    need(bill["security"]==total and bill["total"]==ref["original_shared"]+total and
         bill["minus_price"]==total-ref["incremental_budget_to_tie"] and
         bill["cold_owner_security"]==total+4*r*shared,"incorrect economic result")


def audit(folder):
    matrix = read(folder/"matrix.json")
    data = json.loads(gzip.decompress((folder/"signed.json.gz").read_bytes()))
    ref = read(REF/"report.json")["economics"]
    population,items,_,_ = reference.prior.public(OLD)
    schedule = read(OLD/"schedule.json")
    old = reference.prior.old.read_gzip(OLD/"sessions.json.gz")
    traces = [x["shared"][1] for x in old]
    system,nfiles,work,manifests = public_image()
    need(set(matrix["rows"])==set(data["matrix"])==set(PROFILES),"incomplete search")
    tests = read(folder/"controls.json")
    before = read(REF/"faults.json")["lifecycle"]
    eligible,all_keys,counts = [],set(),Counter()
    for p in PROFILES:
        c = tests["profiles"][p]
        need(c["orderings"]==before["event_order_panel"] and c["special"]=="passed"
             and c["crashes"]==[0,1,1,2] and c["races"]==before["presentations_and_boundaries"]["duplicate_races"],
             "protected semantics diverged")
        eligible.append(p)
        row = matrix["rows"][p]
        need(row["profile"]==p,"profile mismatch")
        check_bill(p,row,items,ref,nfiles,work,manifests)
        tenants = data["matrix"][p]
        need(len(tenants)==1+int(p[-1]),"unoccupied journal share")
        for tenant in tenants:
            need(not all_keys.intersection(tenant["keys"]),"reused namespace keys")
            all_keys.update(tenant["keys"])
            counts["matrix_signatures"] += signed_run(p,tenant,items,schedule,system,traces)
    winner = min(eligible,key=lambda p:(matrix["rows"][p]["invoice"]["security"],p))
    need(matrix["winner"]==winner and matrix["eligible"]==eligible,"unearned optimum")
    need(len(data["physical"])==1+int(winner[-1]),"winner coverage")
    for j,t in enumerate(data["physical"]):
        need(not all_keys.intersection(t["keys"]),"reused physical namespace")
        all_keys.update(t["keys"])
        with TemporaryDirectory() as tmp:
            checker = reference.OpenSSL(Path(tmp),t["keys"]) if j==0 else None
            counts["repeat_signatures"] += signed_run(winner,t,items,schedule,system,traces,checker)
        if j==0:
            need(t["physical_traces"]==traces,"different physical worker results")
            _,_,weights,paths,lengths,fees = population
            seed = (OLD/"seed.txt").read_text().strip()
            for i,(trace,it) in enumerate(zip(t["physical_traces"],items,strict=True)):
                spec = dict(n=1,h=96,profile=reference.prior.prior.PROFILES[(i//4)%6])
                truth = next(reference.prior.old.truths(seed,i,spec,it["support"],weights))
                meter = reference.prior.old.stream_invoice(trace,truth,it["active"],paths,lengths,fees)
                counts["winner_queries"] += meter["target_queries"]
                counts["winner_releases"] += meter["target_releases"]
    summary = {p:matrix["rows"][p]["invoice"]["security"] for p in PROFILES}
    savings = {}
    for bit,name in enumerate(("measurement","attestation","receipt","journal")):
        pairs = [summary[p]-summary[p[:bit]+"1"+p[bit+1:]] for p in PROFILES if p[bit]=="0"]
        savings[name] = {"paired_savings":pairs,"min":min(pairs),"max":max(pairs)}
    return {"winner":winner,"security_costs":summary,"matched_comparisons":savings,"checks":dict(counts),
            "synchronous_commit_floor":512*8448,"receipt_operation_floor":512*8192,
            "joint_conditional_floor":512*(8448+8192),"break_even_allowance":2945414,
            "protected_sites":256,"independent_families":0,"experimental_model_calls":0,"paid_inference_calls":0}
