"""Independent finite certification. No monitor, design, broker or fitting imports."""
from collections import Counter
from itertools import product
import json
from .wire import HERE, digest, encode, read, require


def changed_mode(h, epoch):
    if not h:
        return None
    duration_index, effect = divmod(h-1,9)
    start = (1,1,2,2)[duration_index]
    if epoch < start or (duration_index in (1,3) and epoch != start):
        return None
    return effect


def measure(word, effect):
    base = word.count(1)+word.count(2)
    if effect is None:
        return base
    if effect == 8:
        return base+1
    if effect < 4:
        occurrences, symbol = word.count(effect), effect
    else:
        symbol = (0,1,2,3)[effect-4]
        previous = (symbol+1) % 4
        occurrences = sum(a == previous and b == symbol for a,b in zip(word,word[1:]))
    return base + (1 if symbol in (0,3) else -1)*occurrences


def coverage(words, permitted):
    seen = set()
    todo = list(permitted)
    result = []
    while todo:
        choices = []
        for q in todo:
            w = words[q]
            signature = {(x,) for x in w} | {w[j:j+2] for j in range(len(w)-1)}
            choices.append((-len(signature-seen),len(w),q,signature))
        _,_,q,signature = min(choices)
        seen |= signature
        result.append(q)
        todo.remove(q)
    return result


def reference(folder):
    p = read(folder,"public.json")
    frozen = read(folder,"freeze.json")
    require(digest(encode(p)) == frozen["public"] and
            all(digest((HERE/s).read_bytes()) == h for s,h in frozen["files"].items()), "design seal")
    archive = HERE.parent/"distinction_011d/evidence"
    cold, = [s[-1] for s,_ in read(archive,"sessions3.json") if s[:4]==[6,"bridge","open",False]]
    old = read(archive,"model.json")
    possible = [i for i in range(64) if all(old["probes"][q]["answers"][i]==v for q,v,_ in cold["path"])]
    prior = p["prior"]
    require(prior["joint"] == [old["worlds"][i] for i in possible] == [[218,6],[290,6]]
            and prior["receipt_hash"] == digest(encode(cold)) and prior["observations"] ==
            [[old["probes"][q]["stream"],v,c] for q,v,c in cold["path"]] == [[[0],0,4],[[1],1,4],[[2,3,3],1,6]],
            "inherited calibration")
    words = [w for n in range(1,4) for w in product(range(4),repeat=n)]
    target = list(product(range(4), repeat=4))
    permissions = {"open": list(range(len(words))),
                   "ordered": [i for i,w in enumerate(words) if all(a<=b for a,b in zip(w,w[1:]))]}
    order = {k:coverage(words, ids) for k,ids in permissions.items()}
    require(p["orders"] == order and p["words"]==list(map(list,words)), "fixture authority or order")
    names = [[0,"stable",-1]]+[[s,d,e] for s,d,e in product([1,2],["persistent","pulse"],range(9))]
    require(p["names"]==names, "omitted explanation")
    profiles, readings, active = [], [], []
    for epoch in range(1,4):
        modes = [changed_mode(h,epoch) for h in range(37)]
        matrix = [[measure(w,m) for m in modes] for w in words]
        flags = [any(row[i]!=row[0] for row in matrix) for i in range(37)]
        vectors = [sum((measure(w,m)<=2) << i for i,w in enumerate(target)) for m in modes]
        readings.append(matrix)
        profiles.append(vectors)
        active.append(flags)
    require(readings==p["readings"] and active==p["changed"] and
            [[format(v,"064x") for v in row] for row in profiles]==p["profiles"], "public semantics")
    model_work = 3*37*(sum(map(len,words))+4*256)
    coverage_work = sum(n*(n+1)//2 for n in map(len,order.values()))
    require(frozen["work"]==dict(model_symbols=model_work,coverage_candidates=coverage_work),"planning cost")
    return words, order, readings, profiles, active


def check_profile(declared, vectors, live):
    if not live:
        require(declared == {"status":"outside_model"}, "unsupported release")
        return
    first = live[0]
    alternatives = [i for i in live if vectors[i]!=vectors[first]]
    if not alternatives:
        require(declared == {"status":"certified","profile":format(vectors[first],"064x")},
                "unanimous profile")
    else:
        other = alternatives[0]
        bit = next(j for j in range(256) if (vectors[first]^vectors[other]) >> j & 1)
        require(declared=={"status":"refused","pair":[first,other],"address":bit},"refusal witness")


def check_session(ref, policy, access, cap, h, report):
    words, order, readings, profiles, active = ref
    allowed = order[access]
    live = list(range(37))
    first = None
    screen = filtered = decisions = 0
    metrics = Counter(sessions=1, actual_changed=int(h!=0))
    require(len(report["epochs"])==3 and report["unrestricted_future"]=="refused","horizon")
    possible_epochs = []
    for t,(rows,ep) in enumerate(zip(readings,report["epochs"])):
        opportunities = [q for q in allowed if rows[q][h]!=rows[q][0]]
        if opportunities:
            possible_epochs.append(t+1)
        # Independent replay of the information available just before each purchase.
        taken = set()
        observations = ep["history"]
        for step in range(cap):
            best = None
            for pos,q in enumerate(allowed):
                if q in taken:
                    continue
                frequencies = {}
                for i in live:
                    v = rows[q][i]
                    frequencies[v] = frequencies.get(v,0)+1
                screen += len(live)
                if len(frequencies)<2:
                    continue
                if policy == "coverage":
                    best = (pos,q)
                    break
                compatible = frequencies.get(rows[q][0],0) if 0 in live else 0
                key = (compatible, sum(n*n for n in frequencies.values()),len(words[q]),q)
                if best is None or key<best:
                    best = key
            if best is None:
                break
            q = best[-1]
            require(step<len(observations) and observations[step]["q"]==q,"unauthorized or missing purchase")
            actual = rows[q][h]
            filtered += len(live)
            live = [i for i in live if rows[q][i]==actual]
            old = rows[q][0]
            price = len(words[q])+3
            require(observations[step]==dict(q=q,read=actual,old=old,price=price,live=live), "receipt or posterior")
            metrics["queries"] += 1
            metrics["instrument_ticks"] += price
            if actual!=old and first is None:
                first = [t+1,q,old,actual]
            taken.add(q)
        require(len(observations)==len(taken) and ep["live"]==live and ep["first_violation"]==first,
                "coverage or historical witness")
        flags = {active[t][h2] for h2 in live}
        law = "undetermined" if len(flags)>1 else "changed" if True in flags else "stable"
        require(ep["law"]==law and h in live,"current law")
        metrics[law+"_epochs"] += 1
        metrics["stale_wrong_now"] += profiles[t][h]!=profiles[t][0]
        decisions += len(live)
        keys = ["now","next"] if t<2 else ["now"]
        require(("next" in ep)==(t<2),"forecast scope")
        for j,key in enumerate(keys,t):
            check_profile(ep[key],profiles[j],live)
            correct = format(profiles[j][h],"064x")
            status = ep[key]["status"]
            require(status!="certified" or ep[key]["profile"]==correct,"wrong prediction")
            metrics[key+"_"+status] += 1
            metrics["profile_addresses_checked"] += 256
            decisions += len(live)
    metrics["detectable"] = int(bool(possible_epochs))
    metrics["witnessed"] = int(first is not None)
    metrics["invisible"] = int(h!=0 and not possible_epochs)
    metrics["missed"] = int(bool(possible_epochs) and first is None)
    metrics["delayed"] = int(first is not None and first[0]>possible_epochs[0])
    require(report["work"] == dict(screen=screen,filter=filtered,decisions=decisions),"policy cost")
    metrics.update(report["work"])
    metrics["checker_partition_cells"] = screen
    metrics["checker_receipt_cells"] = filtered
    metrics["authority_comparisons"] = 3*len(allowed)
    return metrics


def audit(folder):
    ref = reference(folder)
    payload = (folder/"submissions.jsonl").read_bytes()
    require(read(folder,"submission-seal.json")=={"submissions.jsonl":digest(payload)},"submission seal")
    expected = list(product(("active","coverage"),("open","ordered"),(1,8),range(37)))
    lines = payload.splitlines(keepends=True)
    require(len(lines)==len(expected),"incomplete sessions")
    totals = {}
    for key,line in zip(expected,lines):
        *identity,report = json.loads(line)
        require(tuple(identity)==key, "missing or duplicated session")
        metrics = check_session(ref,*key,report)
        arm = "/".join(map(str,key[:3]))
        metrics["receipt_bytes"] = len(line)
        totals.setdefault(arm,Counter()).update(metrics)
    return {key:dict(v) for key,v in totals.items()}
