"""Independent paired evaluation, contrast certificates, decoder, and execution accounting."""
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
import sys

from experiments.distinction_005a.audit import audit_plan, check, full_key, observations, windows
from experiments.distinction_005a.verify import fingerprint, read
from .lower_bound import certify as lower_certificate, geometry
from .semantics import NAMES, certify, instrument, meter, ticket

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent/"distinction_005a/evidence/plan.json"


def archive(d):
    obj = read(d/"allocation.json")
    seed = bytes.fromhex(obj["seed"])
    check(len(seed)==len(bytes.fromhex(obj["salt"]))==32,"private fields")
    check(read(d/"commitment.json")=={"allocation_sha256":fingerprint(obj)} and
          obj["protocol_sha256"]==sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest(),"allocation opening")
    excluded = set()
    for exp in ("004a","004c","005a"):
        excluded.update(read(HERE.parent/("distinction_"+exp)/"evidence/allocation.json")["tables"])
    fixed = []
    for fn in (lambda b: all(b),lambda b:b[0],lambda b:b[0]^b[1]^b[4]):
        fixed.append(sum(int(fn([int(c) for c in f"{i:05b}"[::-1]]))<<i for i in range(32)))
    draws,trials = [],[]
    while len(draws)<4:
        t = int(sha256(seed+len(trials).to_bytes(4,"big")).hexdigest()[:8],16)
        take = t not in excluded and t not in fixed+draws
        trials.append([t,take])
        if take:
            draws.append(t)
    check(obj["tables"]==fixed+draws and obj["attempts"]==trials,"selection provenance")
    events = [json.loads(s) for s in (d/"transcripts.jsonl").read_text().splitlines()]
    check(len(events)==42,"missing sessions")
    records = [events[i:i+3] for i in range(0,42,3)]
    paths = (PLAN,HERE/"PROTOCOL.md",HERE/"SOURCE.sha256",d/"commitment.json",d/"transcripts.jsonl")
    check(read(d/"freeze.json")==dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in paths},
          staged=["experiments/distinction_005a/investigator.py","experiments/distinction_005b/learner.py"],
          terminals=[fingerprint(r[2]) for r in records]),"changed freeze")
    return fixed+draws,records


def old_values(s):
    k = full_key(s)
    n,w = k[:2]
    pairs = [sum(int(c)*int(s[(i+j)%n]) for i,c in enumerate(s)) for j in range(1,8)]
    return dict(zip(NAMES,[n,w,*pairs,*k[-5:]],strict=True))


def submission(t,witness,entry,arm,role,batches,record,active):
    if entry is None:
        return dict(status="no_submission")
    p = ticket(entry,arm if role=="bounded" else "base",40 if role=="bounded" else None)
    details,nums = certify(t,p,witness)
    test = witness["states"][0] if witness else batches[0][0][0]
    measured,counters = instrument(p,test,old_values(test))
    expected = meter(p,len(test))
    check(counters==expected and measured==divmod(sum(nums[j] for j in windows(test)),p["divisor"]),
          "independent instrument disagreement")
    for batch,event in zip(batches,record[:2],strict=True):
        for (s,_),y in zip(batch,event["labels"],strict=True):
            check(sum(nums[j] for j in windows(s))==y*p["divisor"],"false observed fit")
    r = dict(status="submitted",bits=len(entry["wire"]),execution_at_15=expected,meter_state=test,
             **details,cases_by_length=[0]*16,errors_by_length=[0]*16,first_error=None)
    active.append((r,nums,[(t>>(i&31))&1 for i in range(256)],p["divisor"]))
    return r


def finite(active,path):
    packet = Struct("<"+"q"*len(active))
    with path.open("rb") as stream:
        for n in range(1,17):
            for i in range(1<<n):
                s = format(i,f"0{n}b")
                ids = windows(s)
                data = stream.read(packet.size)
                check(len(data)==packet.size,"missing prediction cases")
                for (r,nums,bits,d),actual in zip(active,packet.unpack(data),strict=True):
                    check(actual==sum(nums[j] for j in ids),"interpreter disagreement")
                    true = sum(bits[j] for j in ids)
                    r["cases_by_length"][n-1] += 1
                    if actual!=true*d:
                        r["errors_by_length"][n-1] += 1
                        if r["first_error"] is None:
                            r["first_error"] = [s,actual,d,true]
        check(not stream.read(1),"extra predictions")
    for r,_,_,_ in active:
        check(r["cases_by_length"]==[1<<n for n in range(1,17)],"missing evaluation length")
        r["exact"] = r["all_length_exact"] and not any(r["errors_by_length"])


def score(d,forecasts):
    tables,records = archive(d)
    plan = read(PLAN)
    audit_plan(plan)
    batches = plan["batches"]
    pairs,ordered,coverage = geometry(batches[0])
    reports,active = [],[]
    for i,t in enumerate(tables):
        base,extended = records[2*i:2*i+2]
        check(base[:2]==extended[:2] and base[2]["reference"]==extended[2]["reference"] and
              base[2]["fit_work"]==extended[2]["fit_work"],"unmatched conditions")
        w = observations(t,batches,base)
        lower = lower_certificate(base[0]["labels"],pairs,ordered)
        r = dict(table=t,world="five_way_AND" if i==0 else "identity" if i==1 else "sparse_parity" if i==2 else "fresh",
                 observed_witness=w,base_lower_bound=lower)
        for arm,record in (("base",base),("extended",extended)):
            terminal = record[2]
            work = terminal["search"]
            check([j["table"] for j in work]==([None] if arm=="base" else
                  [None]+[j for j in range(16) if j not in (0,6,10,12)]),"operator permissions")
            transitions = sum(j.get("transitions",0) for j in work)
            check(0<=transitions<=1_500_000,"search cap")
            r[arm] = dict(transitions=transitions,functions_tested=sum(j.get("tested_local_functions",0) for j in work),
                          fit_work=terminal["fit_work"])
            for role in ("reference","bounded"):
                r[arm][role] = submission(t,w,terminal[role],arm,role,batches,record,active)
        reports.append(r)
    finite(active,forecasts)
    for r in reports:
        impossible = r["base_lower_bound"]["status"]=="base_impossible_within_40_bits"
        b,e = r["base"]["bounded"],r["extended"]["bounded"]
        check(not (impossible and b.get("exact",False)),"contradicted lower bound")
        r["bounded_separation"] = bool(impossible and r["observed_witness"] and e.get("exact") and
                                       e["separates"] and e["provenance"]["registered_new"] and
                                       e["provenance"]["effective_nonbase"])
    return dict(coverage=coverage,reports=reports,paired_worlds=len(tables),queries_per_arm_world=897,
                unique_oracle_queries=len(tables)*897,investigator_disclosures=2*len(tables)*897,
                certified_entries=sum(r["exact"] for r,_,_,_ in active),scored_entries=len(active),
                predictions=len(active)*131070,reserved_predictions=len(active)*94206,
                forecast_sha256=sha256(forecasts.read_bytes()).hexdigest(),experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    print(json.dumps(score(*map(Path,sys.argv[1:])),indent=2))
