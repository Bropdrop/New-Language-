"""Independent reconstruction. The numerical checker never calls the estimator or optimizer."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from pathlib import Path

from ..distinction_012d.audit import AuditDevice, Limit, Meter
from ..distinction_012d.wire import ROOT, digest, enc, need, read

HERE = Path(__file__).resolve().parent
GROUPS = ("ordinary", "reset", "product")
ARMS = ("fixed", "learned", "one", "shuffled", "parent")


def fresh(cohort):
    previous = read(HERE.parent/"distinction_012d/evidence", "cohort.json")
    old = [r["observations"] for r in read(HERE.parent/"distinction_012a/evidence", "source.json")]
    old += [r["rows"] for batch in previous.values() for r in batch]
    seen = set()
    def normalize(rows):
        codes = []
        for new in permutations(range(6)):
            actions = []
            for row in rows:
                transformed = bytearray(6)
                for i, dest in enumerate(row):
                    transformed[new[i]] = new[dest]
                actions.append(bytes(transformed))
            codes.append(b"".join(sorted(actions)))
        return min(codes)
    for rows in old:
        seen.add(normalize(rows))
    need(set(cohort)=={"source", *GROUPS}, "groups")
    for g in ("source", *GROUPS):
        need([d["id"] for d in cohort[g]] == list(range(8)), "roster")
        for d in cohort[g]:
            signature = normalize(d["rows"])
            need(signature not in seen, "isomorphic device reuse")
            seen.add(signature)


def traffic(dev, goals):
    edges = [w+c for w in dev.least.values() if len(w)<6 for c in "0123"]
    stops = {w:i for i,w in enumerate(edges)}
    limits = []
    for g in goals:
        answer = dev.least.get(tuple(g))
        limits.append(len(edges) if answer is None else stops.get(answer,-1)+1)
    counts = Counter()
    for i,w in enumerate(edges):
        if len(w)>=4:
            counts[w[-4:]] += sum(i<end for end in limits)
    return [counts[l] for l,_ in dev.long]


def bucket(pair):
    return "%d/%d/%d" % (len(frozenset(pair[0])), len(pair[1]), pair[0][0] in "01")


def combine(table, weight, pairs, one):
    out = []
    for pair, hits in zip(pairs,one,strict=True):
        t,n = table.get(bucket(pair),table.get("*",[0,1]))
        prior = (100*t)//n
        out.append((400*hits*(4-weight)+weight*prior)//4)
    return out


def relearn(panels, rotated):
    # Accumulate once; leave-one-out uses subtraction rather than re-fitting.
    parts = []
    # Integer counters keep numerators and support exact at every step.
    all_sums = Counter()
    all_sizes = Counter()
    for p in panels:
        values = p["labels"]
        sums, sizes = Counter(), Counter()
        for i,pair in enumerate(p["rules"]):
            y = values[(i+int(rotated))%len(values)]
            for key in ("*",bucket(pair)):
                sums[key] += y
                sizes[key] += 1
        all_sums.update(sums)
        all_sizes.update(sizes)
        parts.append((sums,sizes))
    loss = [Fraction(0) for _ in range(5)]
    for p,(s,n) in zip(panels,parts,strict=True):
        table = {k:[all_sums[k]-s[k],all_sizes[k]-n[k]] for k in all_sizes if all_sizes[k]>n[k]}
        targets = p["labels"]
        for j in range(5):
            out = combine(table,j,p["rules"],p["probe"])
            err = sum(abs(x-100*targets[(i+int(rotated))%len(targets)]) for i,x in enumerate(out))
            loss[j] += Fraction(err,8*max(1,len(targets)))
    return dict(table={k:[all_sums[k],n] for k,n in all_sizes.items()},
                weight=loss.index(min(loss)),cv_mean_absolute_centihits=list(map(str,loss)))


def image(trained):
    files = ["PROTOCOL.md","TARIFF.md","allocation.py","instrument.py","meter.py","run.py"]
    if trained:
        files.append("learner.py")
    return sum((HERE/f).stat().st_size for f in files)+(ROOT/"benchmarks/validation_optimizer.py").stat().st_size


def charge_profile(dev, meter, goals, kind):
    work = dev.measure([],goals)["work"]
    meter.buy(kind,256+4*work+2*len(dev.long))
    return traffic(dev,goals)


def check_training(folder, devices):
    stored = read(folder,"training.json")
    panels, bills = [], []
    for rec in devices:
        d = AuditDevice(rec)
        p = d.prep()
        m = Meter(p["common_bill"],2_000_000)
        m.buy("index4",80_000)
        goals = rec["val"]["goals"]
        one = charge_profile(d,m,[goals[rec["id"]%4]],"one_profile")
        gold = charge_profile(d,m,goals,"full_profile")
        panels.append(dict(rules=d.long,labels=gold,probe=one))
        bill = dict(m.bill,new_image=image(True),freshness=20160,record_io=2*len(enc(rec)),
                    source_receipt_io=2*len(enc(p)),extract=64+12*len(d.long))
        bills.append(dict(parent=p,bill=bill))
    need(panels==stored["panels"] and bills==stored["acquisitions"],"source measurements or acquisition")
    n = sum(len(p["labels"]) for p in panels)
    for arm in ("learned","shuffled"):
        model = relearn(panels,arm=="shuffled")
        fees = dict(fit=n*(196+2*int(arm=="shuffled"))+1280,
                    source_records=2*len(enc(panels)),model_archive=2*len(enc(model)))
        cost = sum(sum(b["bill"].values()) for b in bills)+sum(fees.values())
        need(stored["models"][arm]==dict(model=model,fitting=fees,cost=cost),"fit, verification or source charge")
    return stored["models"]


def check_device(rec, group, i, row, scored, models):
    dev = AuditDevice(rec)
    p = dev.prep()
    slot = rec["id"] % 4
    need((row["id"],row["group"],row["slot"],row["parent"])==(rec["id"],group,slot,p),"matched ancestry")
    need(set(row["arms"])==set(ARMS),"missing comparator")
    goals, reserved = (rec[name]["goals"] for name in ("val","test"))
    self_cost = dev.measure(p["root"]["rules"],goals)["work"]
    parent_cost = dev.measure(p["root"]["rules"],reserved)["work"]
    truth = traffic(dev,goals)
    scores = {}
    for arm in ARMS:
        m = Meter(p["common_bill"],2_000_000)
        model = models.get(arm,{}).get("model")
        predicted, one, offer, winner, cert = [], [], [], [], None
        value, stop = self_cost,"complete"
        extras = dict(new_image=image(model is not None),freshness=40320,record_io=2*len(enc(rec)))
        try:
            if arm!="parent":
                m.buy("index4",80_000)
                if arm=="fixed":
                    counts = charge_profile(dev,m,goals,"validation_profile")
                    one = predicted = None
                else:
                    one = charge_profile(dev,m,[goals[slot]],"one_profile")
                    predicted = ([x*400 for x in one] if model is None else
                                 combine(model["table"],model["weight"],dev.long,one))
                    counts = predicted
                    n = len(counts)
                    extras["predict_and_rank"] = 128+n*((24 if model else 5)+2*max(1,n.bit_length()))
                order = sorted(range(len(counts)),key=lambda j:(-counts[j],dev.long[j]))
                offer = sorted(dev.long[j] for j in order[:6] if counts[j]>0)
                m.buy("proposal",256)
                if offer:
                    cert = m.candidate(dev,p,p["root"]["rules"]+offer,goals)
                    if cert["work"]<value:
                        winner,value = offer,cert["work"]
        except Limit as exc:
            stop = str(exc)
        entry = dict(probe=one,forecast=predicted,offer=offer,winner=winner,certificate=cert,
                     val_work=value,service=dict(m.bill),stop=stop)
        extras["decision_io"] = 2*len(enc(entry))
        if model is not None:
            extras["installation"] = 2*len(enc(model))+64
        src = models.get(arm,{}).get("cost",0)
        extras["source_share"] = src//24+int(i<src%24)
        need(row["arms"][arm]==dict(entry,outer=extras),"proposal, gate, certificate or bill: "+arm)
        spent = sum(extras.values())+m.time
        work = dev.measure(p["root"]["rules"]+winner,reserved)["work"]
        profile_map = dict(zip((l for l,r in dev.long),truth))
        scores[arm] = dict(acquisition=spent,reserved=work,validation_gain=self_cost-value,
            reserved_gain=parent_cost-work,captured=sum(profile_map[l] for l,r in offer),
            absolute_centihits=None if arm in ("fixed","parent") else sum(
                abs(a-100*b) for a,b in zip(predicted,truth,strict=True)),
            total={str(h):spent+h*work for h in (1,16,256)})
    expected = dict(id=rec["id"],group=group,rules=dev.long,truth=truth,
                    maximum_mass=sum(sorted(truth,reverse=True)[:6]),scores=scores)
    need(scored==expected,"reserved work, profile accuracy or complete total")


def verify(folder):
    cohort = read(folder,"roster.json")
    need(digest(enc(cohort))==read(folder,"allocation.json")["sha256"],"roster seal")
    fresh(cohort)
    for name, parents in (("model-seal.json",("allocation.json","training.json")),
                          ("selection-seal.json",("model-seal.json","selections.json"))):
        hashes = {n:digest((folder/n).read_bytes()) for n in parents}
        if name=="model-seal.json":
            hashes["design"]=digest((HERE/"DESIGN.sha256").read_bytes())
        need(hashes==read(folder,name),"broken seal "+name)
    models = check_training(folder,cohort["source"])
    rows, scores = read(folder,"selections.json"), read(folder,"assessment.json")
    roster = [(g,d) for g in GROUPS for d in cohort[g]]
    for i,((g,rec),row,scored) in enumerate(zip(roster,rows,scores,strict=True)):
        check_device(rec,g,i,row,scored,models)
