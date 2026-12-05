"""Exact logical tariff for independently verified equal-service discovery."""
from collections import Counter
from .wire import HERE, encode, read


def size(obj):
    return len(encode(obj))


def crossing(fixed,variable):
    # Smallest positive integer M such that fixed+M*variable < 0; also give trend.
    if fixed+variable<0:
        return 1
    if variable<0:
        return fixed//(-variable)+1
    return None


def invoices(folder):
    sources = read(folder,"source.json")
    sessions = read(folder,"sessions.json")
    tables = read(folder,"catalogues.json")
    common = ("wire.py","device.py","search.py","experiment.py","verify.py","cost.py")
    bills = {}
    for arm in sessions[0]["arms"]:
        learned = arm not in ("original","catalogue")
        shift = int(arm[-1]) if arm.startswith("shift") else 0
        code = common + (("discover.py","install.py") if learned else ()) + (("matched.py",) if shift else ())
        fixed = Counter(code_bytes=sum((HERE/f).stat().st_size for f in code))
        variable = Counter()
        for src,session,table in zip(sources,sessions,tables):
            cells = src["observations"]
            fixed["source_observations"] += 3*sum(map(len,cells))
            fixed["stored_action_bytes"] += size(cells)
            fixed["independent_semantic_census"] += sum(4**k*(1+6*k) for k in range(7))
            if learned:
                train = src["discovery"]
                artifact = src["artifacts"][shift]
                fixed["retained_learning_bytes"] += size(train)+size(artifact)
                fixed["source_search"] += sum(train["work"].values())
                fixed["install"] += sum(artifact["work"].values())
                fixed["independent_learning_check"] += sum(train["work"].values())+sum(artifact["work"].values())
                fixed["domain_binding"] += 2*size(cells)
                fixed["renaming"] += int(bool(shift))*sum(len(x)+len(y) for x,y in train["proposals"])
            if arm in table:
                fixed["catalogue_bytes"] += size(table[arm]["index"])
                fixed["catalogue_build_and_audit"] += 2*sum(table[arm]["work"].values())
            for goal,receipt in zip(session["goals"],session["arms"][arm]):
                variable["goal_observations"] += 3*len(goal)
                variable["receipt_and_goal_bytes"] += size(receipt)+size(goal)
                variable["certify_least_or_exclusion"] += 1
                variable["search"] += sum(receipt[1].values())
                variable["independent_search_check"] += sum(receipt[1].values())
        bills[arm] = {"fixed":dict(fixed),"recurring":dict(variable),"setup":sum(fixed.values()),
                      "per_fleet":sum(variable.values()),"total":sum(fixed.values())+sum(variable.values())}
    contrasts = {}
    for arm in ("learned","learned_catalogue"):
        for ref in bills:
            if arm==ref:
                continue
            f = bills[arm]["setup"]-bills[ref]["setup"]
            v = bills[arm]["per_fleet"]-bills[ref]["per_fleet"]
            contrasts[arm+"/"+ref] = {"extra_setup":f,"extra_per_fleet":v,"first_strict_win":crossing(f,v)}
    return {"bills":bills,"contrasts":contrasts}
