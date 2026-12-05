"""Audit the scientific quantities from raw syntax; no imports from generator or service engine."""
from collections import Counter, defaultdict
from itertools import permutations
from math import perm

from .reference import certify, enumerate_raw
from .wire import HERE, ROOT, digest, enc, need, read

ARMS = ("carry", "reset", "order_only", "fixed_literal", "fixed_batch", "fixed_opt")
CAP = 2_000_000


def shape(pair):
    keys = list(dict.fromkeys("".join(pair)))
    return "/".join("".join(chr(97 + keys.index(c)) for c in w) for w in pair)


def grouped(pairs):
    buckets = defaultdict(list)
    for pair in pairs:
        buckets[shape(pair)].append(pair)
    return sorted(buckets.items(), key=lambda item: (-len(item[1]), item[0]))


class AuditDevice:
    def __init__(self, rec):
        self.rec = rec
        self.raw, self.least = enumerate_raw(rec["rows"])
        self.short, self.long = [], []
        for word, profile in self.raw.items():
            if len(word) > 4:
                break
            canonical = self.least[profile]
            if canonical != word and all(lhs not in word for lhs, _ in self.short):
                (self.long if len(word) == 4 else self.short).append([word, canonical])
        self.cache = {}

    def proof(self, rules):
        key = tuple(map(tuple, rules))
        if key not in self.cache:
            index, sweep, proof = certify(self.raw, self.least, key)
            blob = bytearray(sweep.to_bytes(4, "big"))
            for vec, (word, ticks) in index.items():
                blob.extend(bytes(vec) + bytes([len(word)]) + word.encode().ljust(6, b"\x00")
                            + ticks.to_bytes(4, "big"))
            n = len(index)
            receipt = dict(rules=rules, size=n, sweep=sweep, proof=proof, table=digest(blob),
                           price=2048 + 40*n + 2*(sweep+proof))
            self.cache[key] = index, receipt
        return self.cache[key]

    def measure(self, rules, goals):
        index, receipt = self.proof(rules)
        cost = sum(index[tuple(g)][1] if tuple(g) in index else receipt["sweep"] for g in goals)
        return dict(receipt, work=cost)

    def bind(self, template):
        lhs, rhs = template.split("/")
        variables = sorted(set(lhs+rhs))
        distinct, count = {}, Counter()
        for symbols in permutations("0123", len(variables)):
            sub = dict(zip(variables, symbols))
            words = ["".join(sub[c] for c in w) for w in (lhs, rhs)]
            high, low = sorted(words, key=lambda w: (len(w), w), reverse=True)
            if len(high) != 4 or high == low or any(s in high for s, _ in self.short):
                count["ineligible"] += 1
            elif self.raw[high] != self.raw[low]:
                count["false"] += 1
            elif high in distinct:
                count["duplicate"] += 1
            else:
                distinct[high] = low
                count["proven"] += 1
        return [[x,distinct[x]] for x in sorted(distinct)], dict(count)

    def optimizer(self, goals):
        # A hit stops at the first edge producing its canonical word; a miss visits all edges.
        edges = [w+c for w in self.least.values() if len(w)<6 for c in "0123"]
        pos = {w:i+1 for i,w in enumerate(edges)}
        counts = Counter()
        for goal in goals:
            word = self.least.get(tuple(goal))
            limit = len(edges) if word is None else pos.get(word, 0)
            counts.update(w[-4:] for w in edges[:limit] if len(w)>=4)
        ranked = sorted(self.long, key=lambda p: (-counts[p[0]], p))
        return [p for p in ranked if counts[p[0]]][:6]

    def prep(self):
        rec = self.rec
        goals = rec["cal"]["goals"]
        empty = self.measure([], goals)
        opt = self.measure(self.short[:1], goals) if self.short else None
        root = opt if opt and opt["work"] < empty["work"] else empty
        acquisition = 72
        for name in ("cal", "val", "train", "test"):
            if name in rec:
                draws = rec[name]["draws"]
                acquisition += sum(18 + d*(43 if i < len(draws)*3//4 else 7) for i,d in enumerate(draws))
        image = sum((ROOT/l.split("  ")[1]).stat().st_size for l in (HERE/"DESIGN.sha256").read_text().splitlines())
        bill = dict(image_bytes=image, device_and_workload_bytes=len(enc(rec)), acquisition=acquisition,
                    raw_census=sum(1+6*len(w) for w in self.raw), admin_slots=16384, index3=20000,
                    certificates=empty["price"]+(opt["price"] if opt else 0))
        return dict(short=self.short, empty=empty, option=opt, root=root, common_bill=bill)


class Limit(Exception):
    pass


class Meter:
    def __init__(self, initial, cap):
        self.bill = Counter(initial)
        self.time = sum(self.bill.values())
        self.cap = cap

    def buy(self, name, fee):
        if self.time+fee > self.cap:
            raise Limit(name)
        self.bill[name] += fee
        self.time += fee

    def candidate(self, dev, p, rules, goals):
        checks = sum(340 + 6*(1+len(lhs)+len(rhs)) for lhs, rhs in rules)
        n = len(dev.least)
        escrow = 2048 + 40*n + 2*(p["empty"]["sweep"]+n+checks)
        if self.time+escrow > self.cap:
            raise Limit("certificates")
        receipt = dev.measure(rules, goals)
        need(receipt["price"] <= escrow, "overdraft")
        self.buy("certificates", receipt["price"])
        return receipt


def source_audit(cohort):
    scores = defaultdict(lambda: [0,0,0])
    records = []
    for rec in cohort:
        dev = AuditDevice(rec)
        parent = dev.prep()
        meter = Meter(parent["common_bill"], 1_000_000)
        root = parent["root"]["rules"]
        goals = rec["train"]["goals"]
        base = dev.measure(root, goals)["work"]
        trials, pending, stop = [], None, "complete"
        try:
            meter.buy("index4",80000)
            for template, group in grouped(dev.long)[:6]:
                pending = template
                meter.buy("generate",512)
                cert = meter.candidate(dev,parent,root+group[:6],goals)
                gain = base-cert["work"]
                slots = scores[template]
                slots[0] += gain>0 and 100*gain>=base
                slots[1] += gain
                slots[2] += 1
                trials.append(dict(pattern=template,certificate=cert,gain=gain))
        except Limit as err:
            stop = "insufficient_"+str(err)
        records.append(dict(parent=parent,base=base,trials=trials,stop=stop,
                            denied_pattern=None if stop=="complete" else pending,
                            bill=dict(meter.bill),spent=meter.time))
    ranked = sorted((name for name in scores if scores[name][1]>0),
                    key=lambda name:(-scores[name][0],-scores[name][1],name))
    return dict(devices=records,scores=dict(scores),library=ranked[:4],spent=sum(r["spent"] for r in records))


def audit_arm(dev, parent, arm, share, library, observed, scored):
    meter = Meter(parent["common_bill"], CAP)
    if arm in ARMS[:3]:
        meter.buy("source_history",share)
    start = meter.time
    goals = dev.rec["val"]["goals"]
    root = parent["root"]["rules"]
    val = dev.measure(root,goals)["work"]
    events, trials, selected = [], [], []
    seen = {()}
    best = val

    def test(batch, origin):
        nonlocal best, selected
        meter.buy("proposal",256)
        merged = dict(selected)
        for a,b in batch:
            if a not in merged and len(merged)<6:
                merged[a] = b
        key = tuple(sorted(merged))
        policy = [[k,merged[k]] for k in key]
        if key in seen:
            events.append([origin,"duplicate",meter.time])
            return
        seen.add(key)
        try:
            cert = meter.candidate(dev,parent,root+policy,goals)
        except Limit:
            events.append([origin,"unfunded_certificate",policy,meter.time])
            raise
        trials.append(dict(origin=origin,from_lhs=[a for a,b in selected],added=policy,receipt=cert,time=meter.time))
        if cert["work"] < best:
            selected, best = policy, cert["work"]
        if len(trials)==32:
            raise Limit("trial_cap")

    stop = "complete"
    try:
        if arm in ("carry","order_only"):
            for template in library:
                lhs,rhs = template.split("/")
                limit = perm(4,len(set(lhs+rhs)))
                meter.buy("template_binding",512+2*limit*(6*(len(lhs)+len(rhs)+1)+4*len(dev.short)+16))
                batch,counts = dev.bind(template)
                events.append([template,counts,meter.time])
                if arm=="carry":
                    test(batch,template)
                else:
                    for eq in batch:
                        test([eq],template)
        meter.buy("index4",80000)
        if arm=="fixed_opt":
            empty = dev.measure([],goals)
            meter.buy("validation_profile",256+4*empty["work"]+2*len(dev.long))
            test(dev.optimizer(goals),"exact_validation_optimum")
        else:
            if arm=="fixed_batch":
                for tmpl,batch in grouped(dev.long):
                    test(batch,tmpl)
            for eq in dev.long:
                test([eq],"literal")
    except Limit as err:
        stop = str(err)
    expected = dict(root=parent["root"]["table"],root_val=val,start=start,events=events,
                    trials=trials,winner=selected,val_work=best,spent=meter.time,
                    bill=dict(meter.bill),unspent=CAP-meter.time,stop=stop)
    need(observed==expected,"generator path, ancestry, frozen decision or invoice "+arm)
    # Open the reserved panel only after reconstructing the decision.
    goals = dev.rec["test"]["goals"]
    base = dev.measure(root,goals)["work"]
    stream = []
    for t in trials:
        ticks = dev.measure(root+t["added"],goals)["work"]
        vg = val-t["receipt"]["work"]
        gain = base-ticks
        pos = min(gain,vg)>0
        stream.append(dict(work=ticks,gain=gain,positive=pos,material=pos and 100*gain>=base and 100*vg>=val))
    expected = dict(parent=base,stream=stream,selected_work=dev.measure(root+selected,goals)["work"])
    need(scored==expected,"reserved scope or score "+arm)


def validate(folder):
    cohort = read(folder,"cohort.json")
    need(len(cohort["source"])==8 and len(cohort["target"])==12,"cohort size")
    need(read(folder,"allocation.json")==dict(devices=[8,12],sha256=digest(enc(cohort))),"changed allocation")
    for seal, files in (("inheritance.json",("source.json","parents.json","allocation.json")),
                        ("selection-seal.json",("inheritance.json","selections.json"))):
        hashes = {f:digest((folder/f).read_bytes()) for f in files}
        if seal=="inheritance.json":
            hashes["design"] = digest((HERE/"DESIGN.sha256").read_bytes())
        need(read(folder,seal)==hashes,"broken freeze "+seal)
    memory = source_audit(cohort["source"])
    need(memory==read(folder,"source.json"),"source learning, support or fees")
    q,r = divmod(memory["spent"],12)
    for i,(rec,p,observed,scored) in enumerate(zip(cohort["target"],read(folder,"parents.json"),
            read(folder,"selections.json"),read(folder,"assessment.json"),strict=True)):
        dev = AuditDevice(rec)
        need(rec["id"]==i and dev.prep()==p,"changed inherited solver")
        need(set(observed)==set(scored)==set(ARMS),"missing control")
        for arm in ARMS:
            audit_arm(dev,p,arm,q+int(i<r),memory["library"],observed[arm],scored[arm])
