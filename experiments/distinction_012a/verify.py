"""Independent from-scratch behavior census and static accounting of search prefixes."""
from hashlib import sha256
from itertools import product
from .wire import HERE, digest, encode, need, read, stamp


def number(*fields):
    key = "VCE-012A-v1/" + "/".join(str(k) for k in fields)
    return int(sha256(key.encode()).hexdigest(),16)


def allocation(lab):
    rows = []
    for action in range(4):
        pairs = [(number("cell",lab,action,state),state) for state in range(6)]
        rows.append([s for _,s in sorted(pairs)] if lab<=1 else [key%6 for key,_ in pairs])
    return rows


def behavior(rows,word):
    result = []
    for start in range(len(rows[0])):
        state = start
        for c in word:
            state = rows[ord(c)-48][state]
        result.append(state)
    return tuple(result)


def language(bound):
    return ["".join(w) for n in range(bound+1) for w in product("0123",repeat=n)]


def independent_rules(trace):
    proposals, first = [], {}
    tests = 0
    for w in language(3):
        v = tuple(trace[w])
        rhs = first.setdefault(v,w)
        if rhs==w:
            continue
        redundant = [i for i,(x,_) in enumerate(proposals,1) if x in w]
        tests += min(redundant) if redundant else len(proposals)
        if not redundant:
            proposals.append([w,rhs])
    return proposals,tests


def verify_source(rows,rec):
    trace = {w:list(behavior(rows,w)) for w in language(3)}
    learned,factor = independent_rules(trace)
    need(rec["discovery"]=={"trace":trace,"proposals":learned,
         "work":{"steps":84*6,"index":85,"factor":factor}},"source experience or inference")
    need(len(rec["artifacts"])==4,"missing control")
    for shift,art in enumerate(rec["artifacts"]):
        subs = str.maketrans("0123","0123"[shift:]+"0123"[:shift])
        proposed = [sorted((x.translate(subs),y.translate(subs)),key=lambda w:(len(w),w),reverse=True)
                    for x,y in learned]
        need(art["proposals"]==proposed and art["domain"]==digest(encode(rows)),"unbound equations")
        proof,valid = [],[]
        for x,y in proposed:
            need((len(x),x)>(len(y),y),"orientation")
            a,b = trace[x],trace[y]
            bad = [i for i in range(6) if a[i]!=b[i]]
            proof.append({"sides":[a,b],"counterexample":min(bad) if bad else None})
            if not bad:
                valid.append([x,y])
        need(art["rules"]==valid and art["proof"]==proof,"unsound or missing identity")
        allowed = {}
        tests = 0
        for prefix in language(2):
            good = []
            for c in "0123":
                hits = [i for i,(x,_) in enumerate(valid,1) if (prefix+c).endswith(x)]
                tests += min(hits) if hits else len(valid)
                if not hits:
                    good.append(c)
            allowed[prefix] = "".join(good)
        need(art["allowed"]==(allowed if valid else None),"unsafe compiled filter")
        need(art["work"]==dict(check_steps=6*sum(len(x)+len(y) for x,y in proposed),
             equality_cells=6*len(proposed),suffix_tests=tests),"installation cost")


def account(canonical, profiles, allowed):
    """Count edges in ordered canonical-parent intervals; never call a learner search."""
    # Canonical words and their order come from the raw exhaustive syntax census.
    root = dict(steps=0,index=0,retained=1,filter=0,goals=1)
    snapshots = {"":root.copy()}
    tally = root.copy()
    for w in canonical.values():
        if len(w)>=6:
            continue
        children = "0123" if allowed is None else allowed[w[-2:]]
        tally["filter"] += int(allowed is not None)
        for c in children:
            child = w+c
            tally["index"] += 1
            tally["steps"] += 6
            if canonical[profiles[child]]==child:
                tally["retained"] += 1
                tally["goals"] += 1
                snapshots[child] = tally.copy()
    need(set(snapshots)==set(canonical.values()),"lost least representative")
    return snapshots,tally


def check_lab(lab, rec, session, catalogs):
    rows = allocation(lab)
    need(rec["observations"]==rows,"action readings")
    verify_source(rows,rec)
    profiles = {w:behavior(rows,w) for w in language(6)}
    canonical = {}
    for word,vector in profiles.items():
        canonical.setdefault(vector,word)
    goals = [behavior(rows,"".join(str(number("word",lab,slot,j)%4) for j in range(6))) for slot in range(32)]
    goals += [tuple(number("raw",lab,slot,j)%6 for j in range(6)) for slot in range(4)]
    need(session["goals"]==list(map(list,goals)),"allocation or missing goals")
    methods = ["original","learned","shift1","shift2","shift3","catalogue","learned_catalogue"]
    need(set(session["arms"])==set(methods) and set(catalogs)==set(methods[-2:]),"missing arm")
    policies = [None]+[a["allowed"] for a in rec["artifacts"]]+[None,rec["artifacts"][0]["allowed"]]
    edge_totals = {}
    for name,allowed in zip(methods,policies):
        snapshots,final = account(canonical,profiles,allowed)
        full = dict(final,goals=0)
        if name in catalogs:
            need(catalogs[name]=={"index":[[list(v),w] for v,w in canonical.items()],"work":full},
                 "incomplete catalogue")
        receipts = session["arms"][name]
        need(len(receipts)==36,"missing submission")
        for g,(submitted,cost) in zip(goals,receipts):
            word = canonical.get(g)
            need(submitted==word,"incorrect concept or false exclusion")
            need(cost==({"lookup":1} if name in catalogs else snapshots.get(word,final)),"unbilled search")
        edge_totals[name] = full["index"] if name in catalogs else sum(c["index"] for _,c in receipts)
    words = [canonical.get(g) for g in goals]
    example = next(({"goal":g,"program":w} for g,w in zip(goals,words) if w and len(w)>3),None)
    return {"apparatus":lab,"raw_census":len(profiles),"distinct_profiles":len(canonical),
            "valid_rules":[len(a["rules"]) for a in rec["artifacts"]],"learned_rules":rec["artifacts"][0]["rules"],
            "solved":sum(w is not None for w in words),"excluded":words.count(None),
            "distinct_new_concepts":len({w for w in words if w and len(w)>3}),
            "long_solutions":sum(bool(w and len(w)>3) for w in words),"example":example,"edges":edge_totals}


def audit(folder):
    need(read(folder,"seal.json")==stamp(folder,("catalogues.json","sessions.json","source.json","freeze.json")),
         "target seal")
    source = read(folder,"source.json")
    need(read(folder,"freeze.json")=={"design":digest((HERE/"DESIGN.sha256").read_bytes()),
         "source":digest(encode(source))},"source seal")
    sessions,catalogs = read(folder,"sessions.json"),read(folder,"catalogues.json")
    need(len(source)==len(sessions)==len(catalogs)==4,"missing apparatus")
    return [check_lab(i,rec,s,c) for i,(rec,s,c) in enumerate(zip(source,sessions,catalogs))]
