"""Independent numerical checks. String motifs, integer column elimination and local polynomials."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
from math import gcd

from experiments.distinction_003c.verify import count, measurements

OLD = ("n","W","C1","C2","C3","T111","M(11?1)","M(1?11)","M(1111)","C4","f2")
NEW = ("11??1","1?1?1","111?1","1??11","11?11","1?111","11111")
F2 = ((2,"1000"),(-4,"11000"),(2,"11?00"),(-1,"1?00"),(2,"1?000"))
PATTERNS = dict(zip(OLD[:-1],("","1","11","1?1","1??1","111","11?1","1?11","1111","1???1"),strict=True))


def check(condition, claim):
    if not condition:
        raise ValueError(claim)


def direct(s):
    r2, four = measurements(s)
    key = (len(s), *r2, *four)
    values = (len(s),r2[0],count(s,"11"),count(s,"1?1"),count(s,"1??1"),r2[-2],
              *four,count(s,"1???1"),r2[-1],*(count(s,p) for p in NEW))
    return key, values


def windows(s):
    wrapped = (s*5)[:len(s)+4]
    return [int(wrapped[i:i+5][::-1],2) for i in range(len(s))]


def target(table,s):
    return sum((table>>i)&1 for i in windows(s))


class Space:
    """Echelonized vectors with strictly positive pivots. Count actual nonzero eliminations."""
    def __init__(self):
        self.basis = {}
        self.cells = 0

    def add(self, vector):
        v = list(vector)
        for p in sorted(self.basis):
            if v[p] == 0:
                continue
            row = self.basis[p]
            scale, factor = row[p], v[p]
            v = [x*scale-y*factor for x,y in zip(v,row,strict=True)]
            self.cells += len(v)
            g = gcd(*v)
            if g:
                v = [x//g for x in v]
        for p,x in enumerate(v):
            if x:
                self.basis[p] = v if x>0 else [-z for z in v]
                return True
        return False


def audit_design(plan):
    reference, values, seen, pairs = {}, {}, set(), []
    contrast = Space()
    for i in range(1<<14):
        s = f"{i:014b}"
        key, row = direct(s)
        values[s] = row
        anchor = reference.setdefault(key,s)
        if anchor==s:
            continue
        v = tuple(x-y for x,y in zip(row[11:],values[anchor][11:],strict=True))
        if any(v) and v not in seen and contrast.add(v):
            pairs.append(dict(a=s,b=anchor,key=list(key),contrast=list(v)))
        seen.add(v)
    check(plan["pairs"]==pairs,"public anchor contrasts")
    first = list(dict.fromkeys(s for p in pairs for s in (p["a"],p["b"])))
    design = Space()
    for s in first:
        design.add(values[s])
    rank = len(design.basis)
    rest = []
    scanned = 0
    for s,row in values.items():
        if s in first:
            continue
        scanned += 1
        if design.add(row):
            rest.append(s)
        if len(design.basis)==18:
            break
    check(plan==dict(old=list(OLD),motifs=list(NEW),pairs=pairs,diagnostic=first,completion=rest,
                     contrast_rank=len(pairs),prefix_design_rank=rank,design_rank=len(design.basis),
                     work=dict(measured_states=16384,full_key_fibres=len(reference),
                               reference_differences=16384-len(reference),nonzero_direction_tests=sum(any(v) for v in seen),
                               design_candidates_after_prefix=scanned,motif_counts=16384*7,
                               reduction_cells_proxy=contrast.cells+design.cells,target_disclosures=0)),
          "public query design and costs")
    check(len(first)+len(rest)<=32,"query limit")


def normalized(positions):
    return tuple(i-min(positions) for i in sorted(positions)) if positions else ()


def polynomial(terms):
    result = Counter()
    for weight,p in terms:
        ones = [i for i,c in enumerate(p) if c=="1"]
        zeros = [i for i,c in enumerate(p) if c=="0"]
        for k in range(len(zeros)+1):
            for extra in combinations(zeros,k):
                result[normalized(ones+list(extra))] += weight*(-1)**k
    return {k:v for k,v in result.items() if v}


def expression(proposal):
    terms = []
    for weight,name in proposal["prediction"]:
        if name=="g":
            terms.extend((weight*c,p) for c,p in proposal["feature"])
        elif name=="f2":
            terms.extend((weight*c,p) for c,p in F2)
        else:
            terms.append((weight,PATTERNS[name]))
    return polynomial(terms)


def truth_polynomial(table):
    coeff = [(table>>i)&1 for i in range(32)]
    for j in range(5):
        for i in range(32):
            if i & (1<<j):
                coeff[i] -= coeff[i^(1<<j)]
    for i in range(32):
        check(sum(v for j,v in enumerate(coeff) if j&i==j)==(table>>i)&1,"local inversion")
    result = Counter()
    for mask,c in enumerate(coeff):
        result[normalized([i for i in range(5) if mask>>i&1])] += c
    return {k:v for k,v in result.items() if v}


@lru_cache(maxsize=256)
def fitting_space(columns, rows):
    # Column space in observation coordinates, with rational elimination. Never uses private rules.
    basis = {}
    for col in columns:
        v = [Fraction(r[col]) for r in rows]
        for pivot, b in sorted(basis.items()):
            if v[pivot]:
                v = [x-v[pivot]*z for x,z in zip(v,b)]
        p = next((i for i,x in enumerate(v) if x),None)
        if p is not None:
            basis[p] = [x/v[p] for x in v]
    return basis


def attempt_status(columns, rows, labels):
    basis = fitting_space(tuple(columns),rows)
    v = list(labels)
    for p,b in sorted(basis.items()):
        if v[p]:
            v = [x-v[p]*z for x,z in zip(v,b)]
    if any(v):
        return "inconsistent"
    if len(basis)<len(columns):
        return "dependent"
    # In a full column-rank consistent design the selected pivot rows form an invertible system.
    m = [[Fraction(rows[i][j]) for j in columns]+[Fraction(labels[i])] for i in sorted(basis)]
    for j in range(len(columns)):
        i = next(i for i in range(j,len(m)) if m[i][j])
        m[i],m[j] = m[j],m[i]
        m[j] = [x/m[j][j] for x in m[j]]
        for i,r in enumerate(m):
            if i!=j and r[j]:
                m[i] = [x-r[j]*z for x,z in zip(r,m[j])]
    return "fit" if all(r[-1].denominator==1 and abs(r[-1])<=64 for r in m) else "outside_language"


def audit_attempts(attempts, rows, labels, proposal):
    expected = ((subset,use) for size in range(8) for subset in combinations(range(7),size)
                for use in (True,False))
    check(0<len(attempts)<=256,"attempt cap")
    for i,a in enumerate(attempts):
        subset,use = next(expected)
        cols = list(range(11 if use else 10))+[11+j for j in subset]
        check((a["subset"],a["use_f2"])==(list(subset),use),"candidate order")
        work = Space()
        for row,y in zip(rows,labels,strict=True):
            work.add([row[j] for j in cols]+[y])
        check(a["reduction_cells_proxy"]==work.cells,"incorrect elimination work")
        status = attempt_status(cols,rows,labels)
        check(status==a["status"],"incorrect candidate disposition")
        if status=="fit":
            check(i+1==len(attempts) and proposal["status"]=="submitted","terminal fit")
            check(all(NEW.index(name) in subset for _,name in proposal["feature"])
                  and (use or all(name!="f2" for _,name in proposal["prediction"])),"fit columns")
            return
    check(len(attempts)==256 and proposal["status"]=="no_fit","premature termination")
