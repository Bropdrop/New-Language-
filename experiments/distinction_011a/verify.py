"""Independent finite audit, including observed evidence, elimination work and release scope."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from .certifier import check, independent_library, require
from .independent import prior, reconstruct, target
from .tariff import quote

HERE = Path(__file__).resolve().parent
ORDER = sorted(range(64), key=lambda x:sha256(("011A/row/"+str(x)).encode()).digest())


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def verify_seal(folder, name, files):
    lines = [sha256((folder/n).read_bytes()).hexdigest()+"  "+n for n in files]
    require((folder/name).read_text().splitlines()==lines,"submission seal")


def work_audit(lib,rows,s):
    work = Counter()
    answered = {}
    for x,y in rows:
        work["old_fibre_tests"] += 1
        k = x.bit_count()
        if k in answered and answered[k][1] != y:
            require(s["old_collision"] == [answered[k][0], x],"witness selection")
            break
        answered.setdefault(k,(x,y))
    for family, report in zip(lib,s["families"],strict=True):
        work["candidate_tests"] += sum(len(tabs) for _,tabs in family)
        if report["fits"]:
            continue
        live = {t for _,tabs in family for t in tabs}
        for claimed in report["exclusion"]:
            scores = {x:sum(((t>>x)&1)!=y for t in live) for x,y in rows}
            x = min(scores,key=lambda k:(-scores[k],k))
            require(x==claimed and scores[x]>0, "non-greedy exclusion")
            work["exclusion_tests"] += (len(rows)+1)*len(live)
            y = dict(rows)[x]
            live = {t for t in live if t>>x&1==y}
        require(not live,"incomplete exclusion")
    if s["old_collision"] is not None and s["program"] is None:
        for f in (2,3,1):
            for m,(v,_) in enumerate(lib[f]):
                groups = set()
                for x,y in rows:
                    work["fibre_tests"] += 1
                    k = (x.bit_count(),v[x])
                    if (k,1-y) in groups:
                        break
                    groups.add((k,y))
                else:
                    require(s["measurement"]==[f,m],"measurement ordering")
                    require(dict(work)==s["work"],"search invoice")
                    return
    require(dict(work)==s["work"],"search invoice")


def build_counts(lib):
    return dict(count_inputs=6*64, transitions=729*64*6, edge_decodes=720*64*6,
                edge_tests=720*3*192, subset_updates=729*192, job_tests=729*64*6,
                load_extractions=729*64, profile_cells=sum(len(f) for f in lib)*64,
                readout_class_tests=sum(len(set(vals))*len(tabs) for f in lib for vals,tabs in f))


def audit(folder):
    seed = (folder/"seed.txt").read_text().strip()
    require(len(bytes.fromhex(seed))==32 and sha256(bytes.fromhex(seed)).hexdigest()==
            (folder/"commitment.txt").read_text().strip(),"development seed commitment")
    verify_seal(folder,"partial.sha256",["design.json","sessions32.json"])
    verify_seal(folder,"full.sha256",["design.json","sessions64.json"])
    tasks = reconstruct(seed)
    targets = [sum(target(task,x)<<x for x in range(64)) for task in tasks]
    require(read(folder,"opening.json")==[dict(task=task,table=t) for task,t in zip(tasks,targets)],
            "private allocation and outcomes")
    lib = independent_library()
    packed = encode(lib)
    ref = prior(lib,ORDER[32:])
    design = read(folder,"design.json")
    require(design==dict(prior=ref,library_bytes=len(packed),library_sha256=sha256(packed).hexdigest(),
                         library_work=build_counts(lib)), "public index or source-free reference")
    outcomes = []
    invoices = {}
    reserved = sum(1<<x for x in ORDER[32:])
    for cap in (32,64):
        sessions = read(folder,f"sessions{cap}.json")
        receipts = []
        for i,(session,t) in enumerate(zip(sessions,targets,strict=True)):
            rows = session["rows"]
            s = session["submission"]
            require(all(type(x) is int and 0<=x<64 and y==(t>>x&1) for x,y in rows),"false observation")
            receipt = check(lib,rows,s,cap,ORDER)
            work_audit(lib,rows,s)
            p = s["program"]
            m = s["measurement"]
            pair = s["old_collision"]
            witness = None if pair is None else dict(rows=pair, weight=pair[0].bit_count(),
                      labels=[(t>>x)&1 for x in pair],
                      new_values=None if m is None else [lib[m[0]][m[1]][0][x] for x in pair])
            outcome = dict(slot=i,cohort="fresh" if i<16 else "control",kind=tasks[i][0],cap=cap,
                           **receipt, witness=witness,measurement=m, program=p,
                           family_fits=[f["fits"] for f in s["families"]],search=s["work"])
            if cap==32:
                outcome["reserved_vector"] = {label:guess is not None and (guess^t)&reserved==0
                          for label,guess in (("learner",s["forecast"]),("raw_zero",0),("prior",ref["forecast"]))}
                outcome["abstained_forecast"] = p is None
            outcomes.append(outcome)
            receipts.append(receipt)
        if cap==64:
            for group,cut in (("fresh",slice(0,16)),("control",slice(16,None))):
                invoices[group] = {arm:quote(arm,design,sessions[cut],receipts[cut]) for arm in
                                   ("portfolio","fallback","raw")}
    return dict(outcomes=outcomes,invoices=invoices,queries={"fresh32":512,"fresh64":1024,
                "control32":128,"control64":256},experimental_model_calls=0,paid_inference_calls=0,
                independent_family_evaluation="NOT_RUN",external_families=0)
