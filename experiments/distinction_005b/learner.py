"""Matched population-only investigator. Arm is the only private-session configuration input."""
from collections import Counter
from functools import lru_cache
from itertools import product
import json

from experiments.distinction_005a.investigator import (OLD, Columns, combine, count_program, emit,
                                                      inherited, observe, signature, witness_for)

CAP = 40
BUDGET = 1_500_000
CELL = sum(1<<i for i in range(1,128,2))
MASK = (1<<128)-1


def gamma(k):
    return "0"*(k.bit_length()-1)+format(k,"b")


def encode(p):
    table = p["operator_table"]
    bits = "0" if table is None else "1"+"".join(str(table>>i&1) for i in range(4))
    bits += gamma(p["divisor"])+gamma(1+len(p["inherited"])+len(p["feature"]))
    for kind,terms in (("0",p["inherited"]),("1",p["feature"])):
        for w,s in terms:
            bits += kind+str(int(w<0))+gamma(abs(w))
            if kind=="0":
                bits += format(OLD.index(s),"04b")
            else:
                bits += gamma(1+len(s))+"".join({"S":"00","X":"01","A":"10"}[c] for c in s)
    return bits


def ticket(p):
    return dict(expression=p,wire=encode(p))


def reference(samples,labels):
    basis = Columns()
    checks = Counter()
    for name,col in zip(OLD,zip(*(inherited(k) for _,k in samples)),strict=True):
        basis.insert(col,name)
    def try_fit():
        status,p = emit(basis.solve(labels),None)
        checks[status] += 1
        return p
    p = try_fit()
    seen = set()
    for n in range(11):
        if p is not None:
            break
        for seq in product("SX",repeat=n):
            path = "".join(seq)
            if path.count("S")>6:
                continue
            checks["paths"] += 1
            sig = signature(path,None)
            if sig in seen:
                continue
            seen.add(sig)
            col = [count_program(s,path,None) for s,_ in samples]
            if basis.insert(col,"@"+path):
                p = try_fit()
                if p is not None:
                    break
    return (ticket(p) if p is not None else None),dict(checks,elimination_cells=basis.cells)


def double_byte(x):
    return sum(3<<(2*j) for j in range(8) if x>>j&1)


DOUBLED = tuple(double_byte(x) for x in range(256))


@lru_cache(maxsize=65536)
def shift(sig):
    # Seven-bit observation window: a permitted shift of a function of its first six bits.
    return sum(DOUBLED[(sig>>(8*k))&255]<<(16*k) for k in range(8))


def word_ids(state):
    n = len(state)
    return [sum((state[(i+j)%n]=="1")<<j for j in range(7)) for i in range(n)]


def unit(path,table):
    return dict(status="submitted",feature=[[1,path]],inherited=[],divisor=1,operator_table=table)


def bounded(arm,samples,labels,ref):
    best = ref if ref and len(ref["wire"])<=CAP else None
    # Only an early rejection filter. Survivors are checked on every observed state.
    order = list(range(len(samples)))
    order.sort(key=lambda i:(samples[i][0].count("1"),i))
    probes = list(dict.fromkeys(order[j*(len(order)-1)//15] for j in range(16)))
    order = probes+[i for i in order if i not in probes]
    cases = [(word_ids(samples[i][0]),labels[i]) for i in order]
    def fits(sig,counts):
        for ids,label in cases:
            counts["label_comparisons"] += 1
            counts["local_sites_summed"] += len(ids)
            if sum(sig>>i&1 for i in ids)!=label:
                return False
        return True
    tables = [None]
    if arm=="extended":
        tables.extend(t for t in range(16) if t not in (0,6,10,12))
    calls = 0
    passes = []
    for table in tables:
        layer = [("",CELL,0,False)]
        seen = {(CELL,0,False)}
        checked = set()
        counts = Counter()
        for depth in range(11):
            template = encode(unit("S"*depth,table))
            if len(template)>CAP or (best and len(template)>=len(best["wire"])):
                break
            following = []
            for path,sig,shifts,used in layer:
                if (table is None or used) and sig not in checked:
                    checked.add(sig)
                    counts["tested_local_functions"] += 1
                    if fits(sig,counts):
                        best = ticket(unit(path,table))
                        counts["observational_fit"] += 1
                        break
                if depth==10:
                    continue
                for op in ("SX" if table is None else "SXA"):
                    if op=="S" and shifts==6:
                        continue
                    calls += 1
                    counts["transitions"] += 1
                    if calls>BUDGET:
                        raise RuntimeError("transition cap exhausted")
                    if op=="S":
                        out = shift(sig)
                    elif op=="X":
                        out = sig^CELL
                    else:
                        out = combine(sig,CELL,table,MASK)
                    key = (out,shifts+(op=="S"),used or op=="A")
                    if key not in seen:
                        seen.add(key)
                        following.append((path+op,*key))
            if best and len(best["wire"])==len(template):
                break
            layer = following
        passes.append(dict(table=table,**counts))
    return best,passes


def main():
    arm,diagnostic,calibration = json.loads(input())
    if arm not in ("base","extended") or len(diagnostic)+len(calibration)>900:
        raise ValueError("session contract")
    ys = observe({"observe":[s for s,_ in diagnostic]})
    witness = witness_for(diagnostic,ys)
    extra = observe({"observe":[s for s,_ in calibration],"witness":witness})
    samples,labels = diagnostic+calibration,ys+extra
    ref,fit_work = reference(samples,labels)
    best,passes = bounded(arm,samples,labels,ref)
    print(json.dumps(dict(reference=ref,bounded=best,fit_work=fit_work,search=passes),
                     separators=(",",":"),sort_keys=True),flush=True)


if __name__=="__main__":
    main()
