"""Independent scientific checker. No sender, broker or learner imports."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from experiments.distinction_006a.independent import (as_id, bits, canonical, labels,
                                                      require, storage, validate_lib)
from experiments.distinction_006a.verify import expanded, tree_check

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"distinction_006a"/"evidence"


def get(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_opening(opening):
    old = get(OLD/"opening.json")
    forbidden = set()
    for ep in old["episodes"]:
        forbidden.update(ep["source"])
        forbidden.update(ep["targets"])
    allowed = sorted(as_id(y) for y in canonical(()) if as_id(y) not in forbidden)
    seed = bytes.fromhex(opening["seed"])
    require(len(seed)==len(bytes.fromhex(opening["salt"]))==32,"bad seed or salt")
    require(opening["pool"]==allowed and len(allowed)>=32 and opening["status"]=="allocated","domain mismatch")
    require(len(opening["streams"])==8,"missing stream")
    for i,row in enumerate(opening["streams"]):
        ordered = sorted(allowed,key=lambda t:(sha256(seed+f"{i}\0{t}".encode()).hexdigest(),t))
        require(row==ordered[:32],"changed stream or repeated task")
    return allowed


def snapshots(stream,lib,rec,pool):
    validate_lib(lib)
    base,ext = canonical(()),canonical(lib)
    fee = storage(lib)-storage(())
    require(fee>0 and base.keys()==ext.keys(),"fee or closure inconsistent")
    require(rec["base_edges"]==10*len(base) and rec["ext_edges"]==(10+len(lib))*len(ext),"wrong planning work")
    benefit = {t:bits(len(base[labels(t)]))-bits(len(ext[labels(t)])) for t in pool}
    maximum = max(benefit.values())
    require(min(benefit.values())>=0,"subgrammar invariant")
    prefix = [0]
    for t in stream:
        prefix.append(prefix[-1]+benefit[t])
    install = next((n for n in range(1,len(prefix)) if prefix[n-1]>=fee),None)
    always = 2+fee
    never = online = 2
    capped = base_fits = ext_fits = ops = 0
    snapshots = []
    for j,(t,row) in enumerate(zip(stream,rec["rows"],strict=True),1):
        active = install is not None and j>=install
        purchased = j==install
        seq = labels(t)
        require(row["replies"]==list(seq),"corrupt observation")
        require(row["decision"]==dict(install=purchased,active=active,past_savings=prefix[j-1]),
                "decision used wrong history")
        bp,ep = base[seq],ext[seq]
        path = ep if active else bp
        b,e = bits(len(bp)),bits(len(ep))
        charged = row["submission"]
        require(charged==dict(program=list(path),base_bits=b,ext_bits=e,program_bits=bits(len(path))),
                "unverified price or predictor")
        body = expanded(path,lib if active else ())
        tree_check(t,body)
        ops += 8*len(body)
        capped += len(path)<=3
        base_fits += len(bp)<=3
        ext_fits += len(ep)<=3
        online += charged["program_bits"]+fee*int(purchased)
        never += b
        always += e
        best = min(never,always)
        require(0<=online-best<=fee+maximum-1,"prefix regret bound")
        snapshots.append(dict(horizon=j,online=online,never=never,always=always,hindsight=best,
                              regret=online-best,online_capped=capped,never_capped=base_fits,
                              always_capped=ext_fits,primitive_steps_on_probes=ops))
    return dict(fee=fee,max_saving=maximum,install_task=install,prefixes=snapshots)


def check_files(folder):
    require(get(folder/"commitment.json")==dict(opening_sha256=sha(folder/"opening.json"),
            source_sha256=sha(HERE/"SOURCE.sha256")),"opening or source commitment")
    require(get(folder/"freeze.json")==dict(submissions=sha(folder/"submissions.json"),
            commitment=sha(folder/"commitment.json")),"submission freeze")


def verify(folder):
    check_files(folder)
    data,records = get(folder/"opening.json"),get(folder/"submissions.json")
    pool = verify_opening(data)
    source = get(OLD/"train.json")
    details = []
    for prior,stream,rec in zip(source,data["streams"],records,strict=True):
        lib = tuple(map(tuple,prior["waves"][-1]["library"]))
        details.append(snapshots(stream,lib,rec,pool))
    aggregate = {}
    for h in (4,16,32):
        stats = Counter()
        for row in details:
            stats.update({k:v for k,v in row["prefixes"][h-1].items() if k!="horizon"})
        aggregate[str(h)] = dict(stats)
    return dict(streams=details,aggregate=aggregate,eligible=len(pool),
                distinct_targets=len(set().union(*map(set,data["streams"]))),
                observation_queries=sum(len(s)*8 for s in data["streams"]),
                precomputed_search_edges=sum(r["base_edges"]+r["ext_edges"] for r in records),
                counterfactual_price_pairs=sum(map(len,data["streams"])),
                all_tree_certificates=sum(map(len,data["streams"])),
                experimental_model_calls=0,paid_inference_calls=0)


def controls(folder):
    source = get(OLD/"train.json")[0]
    lib = tuple(map(tuple,source["waves"][-1]["library"]))
    data = get(folder/"opening.json")
    row = get(folder/"submissions.json")[0]
    def check_bad(fn,reason):
        try:
            fn()
        except ValueError as e:
            require(str(e)==reason,"unexpected failure")
            return str(e)
        raise AssertionError("invalid evidence accepted")
    def tamper(change,reason):
        changed = deepcopy(row)
        change(changed)
        return check_bad(lambda:snapshots(data["streams"][0],lib,changed,data["pool"]),reason)
    bad = {}
    bad["premature_install"] = tamper(lambda r:r["rows"][0]["decision"].update(install=True,active=True),
                                      "decision used wrong history")
    bad["incorrect_minimum"] = tamper(lambda r:r["rows"][0]["submission"].update(base_bits=0),
                                      "unverified price or predictor")
    bad["corrupt_observation"] = tamper(lambda r:r["rows"][0].update(replies=[]),"corrupt observation")
    bad["incomplete_search"] = tamper(lambda r:r.update(ext_edges=1),"wrong planning work")
    # Independently validate reported summaries against reconstructed prefixes.
    actual = verify(folder)
    def compare(summary):
        require(summary==actual,"false cost report")
    for name,delta in (("omitted_installation_fee",-1),("duplicated_installation_fee",1)):
        altered = deepcopy(actual)
        altered["aggregate"]["32"]["always"] += delta*actual["streams"][0]["fee"]
        bad[name] = check_bad(lambda:compare(altered),"false cost report")
    return bad
