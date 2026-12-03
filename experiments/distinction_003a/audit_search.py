"""Independent query-policy and exact-fit replay of the completed deterministic pilot."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import gcd

from .independent import count, inputs, match, signature


@lru_cache(maxsize=4096)
def query_key(s):
    return signature(s)


def elimination(design, labels):
    # Integer row operations with content reduction. Pivots follow the protocol.
    rows = [r+[y] for r,y in zip(design,labels)]
    cols = len(design[0])
    charges = (cols+1)*len(rows)
    pivots = []
    for j in range(cols):
        top = len(pivots)
        choices = [i for i in range(top,len(rows)) if rows[i][j] != 0]
        if not choices:
            continue
        i = choices[0]
        rows[i],rows[top] = rows[top],rows[i]
        pivot = rows[top]
        charges += cols+1
        for k in range(len(rows)):
            if k == top or rows[k][j]==0:
                continue
            scaled = [a*pivot[j]-rows[k][j]*b for a,b in zip(rows[k],pivot)]
            factor = gcd(*scaled) or 1
            rows[k] = [x//factor for x in scaled]
            charges += cols+1
        pivots.append(j)
    if any(row[-1]!=0 for row in rows[len(pivots):]):
        return "inconsistent",None,charges
    result = [0]*cols
    for i,j in enumerate(pivots):
        q = Fraction(rows[i][-1],rows[i][j])
        if q.denominator != 1 or abs(q)>64:
            return "outside_language",None,charges
        result[j] = int(q)
    return "fit",result,charges


def audit(record):
    order = [format(i,"012b") for i in range(4096)]
    order.sort(key=lambda s:sha256(b"003A/query/1/"+s.encode()).digest())
    guided = record["arm"]=="guided"
    groups = defaultdict(list)
    if guided:
        for s in order:
            groups[query_key(s)].append(s)
    obs = {}
    witness = None
    pair_tests = witness_tests = 0

    def partner(s):
        nonlocal pair_tests
        for t in groups[query_key(s)]:
            pair_tests += 1
            if t not in obs and t not in (s*2):
                return t
        return None

    events = record["events"]
    match(len(events),33,"pilot request count")
    for i,event in enumerate(events[:-1]):
        choice = None
        if guided and i>=16 and witness is None:
            for s in obs:
                choice = partner(s)
                if choice:
                    break
            if not choice:
                for s in order:
                    if s not in obs and partner(s):
                        choice = s
                        break
        if not choice:
            choice = next(s for s in order if s not in obs)
        match(event["request"],{"observe":choice},"matched query selection")
        y = event["response"]["population"]
        if witness is None:
            for s,old in obs.items():
                witness_tests += 1
                if query_key(s)==query_key(choice) and old!=y:
                    witness = [[s,old],[choice,y]]
                    break
        obs[choice]=y

    old = ["n","W","C1","C2","C3","C4","C5","C6","T111","f2"]
    extra = []
    attempts = []
    charges = literals = 0
    submission = {"stop":"no_fit"}
    for span in (0,4,5):
        if span:
            for mask in range(1<<(span-1),1<<span):
                text = format(mask,f"0{span}b")[::-1]
                if text.startswith("1") and text.count("1")>=3:
                    extra.append(text.replace("0","?"))
                    literals += text.count("1")*12*len(obs)
        design = []
        for s in obs:
            values = inputs(query_key(s),12)
            design.append([values[k] for k in old]+[count(k,s) for k in extra])
        status,weights,cost = elimination(design,list(obs.values()))
        charges += cost
        attempts.append({"span":span,"columns":len(design[0]),"status":status})
        if weights is not None:
            feature = [[v,k] for k,v in zip(extra,weights[len(old):]) if v]
            pred = [[v,k] for k,v in zip(old,weights) if v]
            submission = {"submit":{"feature":feature,"prediction":pred+([[1,"g"]] if feature else []),
                                    "witness":witness}}
            break
    match(events[-1]["request"],submission,"proposal synthesized from disclosures")
    match(record["fit_attempts"],attempts,"all fit attempts")
    work = {"signature_states":4096 if guided else len(obs),"priority_hashes":4096,
            "matrix_updates":charges,"candidate_literal_visits":literals,
            "partner_tests":pair_tests,"witness_tests":witness_tests}
    match(record["discovery_work"],work,"discovery counters")
    if charges>200000 or literals>120000 or work["signature_states"]>4200:
        raise ValueError("pilot discovery budget exceeded")
