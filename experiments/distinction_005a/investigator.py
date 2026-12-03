"""All investigator-side code. Input is a schedule of [state, K] and two population replies."""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import gcd, lcm
import json
import sys

OLD = ("n","W",*(f"C{j}" for j in range(1,8)),"T111","f2","M(11?1)","M(1?11)","M(1111)")
MAX_STEPS = 10
MAX_SHIFTS = 6


def inherited(key):
    n,w = key[:2]
    distances = (0,*key[2:2+n//2])
    pairs = [w-distances[min(j%n,(-j)%n)]//2 for j in range(1,8)]
    return [n,w,*pairs,*key[-5:]]


def combine(a,b,table,mask):
    if table is None:
        return a^b
    components = (~a & ~b, a & ~b, ~a & b, a & b)
    result = 0
    for i,field in enumerate(components):
        if table>>i & 1:
            result |= field
    return result & mask


def count_program(s,program,table):
    n = len(s)
    mask = (1<<n)-1
    cell = value = int(s,2)
    for step in program:
        if step=="S":
            value = ((value<<1)&mask) | (value>>(n-1))
        else:
            value = combine(value,cell,table,mask)
    return value.bit_count()


def signature(program,table):
    width = 1<<(MAX_SHIFTS+1)
    cell = value = sum(1<<j for j in range(1,width,2))
    for step in program:
        if step=="S":
            value = sum(((value>>(j>>1))&1)<<j for j in range(width))
        else:
            value = combine(value,cell,table,(1<<width)-1)
    return value


class Columns:
    """Each integer residual carries its linear combination of original columns."""
    def __init__(self):
        self.rows = []
        self.cells = 0

    def reduce(self,values,name):
        v = list(values)
        coeff = {name:1}
        for i,row,formula in self.rows:
            a,b = row[i],v[i]
            if not b:
                continue
            v = [a*x-b*y for x,y in zip(v,row,strict=True)]
            coeff = {k:a*coeff.get(k,0)-b*formula.get(k,0) for k in coeff.keys()|formula.keys()}
            divisor = gcd(*v,*coeff.values()) or 1
            v = [x//divisor for x in v]
            coeff = {k:c//divisor for k,c in coeff.items() if c}
            self.cells += len(v)
        return v,coeff

    def insert(self,col,name):
        v,formula = self.reduce(col,name)
        pivot = next((i for i,x in enumerate(v) if x),None)
        if pivot is None:
            return False
        self.rows.append((pivot,v,formula))
        return True

    def solve(self,labels):
        v,formula = self.reduce(labels,"$target")
        if any(v):
            return None
        return {k:Fraction(-w,formula["$target"]) for k,w in formula.items() if k!="$target"}


def emit(weights,table):
    if weights is None:
        return "inconsistent",None
    d = lcm(*(q.denominator for q in weights.values()))
    numerators = {k:int(q*d) for k,q in weights.items()}
    old = [[numerators[k],k] for k in OLD if k in numerators]
    feature = [[numerators[k],k[1:]] for k in sorted(numerators) if k.startswith("@")]
    if d>4096 or any(abs(w)>65536 for w in numerators.values()) or max(len(feature),len(old))>64:
        return "out_of_contract",None
    uses_declaration = any("A" in path for _,path in feature)
    return "fit",dict(status="submitted",feature=feature,inherited=old,divisor=d,
                      operator_table=table if uses_declaration else None)


def witness_for(batch,ys):
    seen = {}
    for (s,key),y in zip(batch,ys,strict=True):
        for other,previous in seen.get(tuple(key),[]):
            if previous!=y:
                return dict(states=[other,s],populations=[previous,y],key=key)
        seen.setdefault(tuple(key),[]).append((s,y))
    return None


def search(samples,labels,witness):
    old = Columns()
    old_rows = [inherited(key) for _,key in samples]
    ranks = [old.insert(col,k) for k,col in zip(OLD,zip(*old_rows),strict=True)]
    initial,out = emit(old.solve(labels),None)
    trace = dict(inherited_rank=sum(ranks),inherited_fit=initial,passes=[],work={})
    counts = Counter()
    if out is not None:
        trace["work"] = dict(elimination_cells=old.cells)
        return out,trace
    old_residual,_ = old.reduce(labels,"$target")
    pivot = next((i for i,x in enumerate(old_residual) if x),None)
    counts["elimination_cells"] = 0
    # A null witness cannot earn extension credit. An actual expression may still be scored.
    for table in (None,*range(16)):
        space = Columns()
        space.rows = old.rows.copy()
        seen = set()
        attempts = []
        trace["passes"].append(dict(table=table,attempts=attempts))
        op = "X" if table is None else "A"
        for length in range(MAX_STEPS+1):
            layer = []
            for steps in product(("S",op),repeat=length):
                path = "".join(steps)
                if path.count("S")>MAX_SHIFTS:
                    continue
                sig = signature(path,table)
                log = [path]
                attempts.append(log)
                counts["generated"] += 1
                if sig in seen:
                    log.append("same_local_function")
                    continue
                seen.add(sig)
                col = [count_program(s,path,table) for s,_ in samples]
                counts["candidate_state_evaluations"] += len(col)
                counts["field_steps"] += len(col)*len(path)
                residual,_ = old.reduce(col,"@"+path)
                if not any(residual):
                    log.append("inherited_span")
                    continue
                if pivot is not None and residual[pivot] and all(a*residual[pivot]==b*old_residual[pivot]
                        for a,b in zip(old_residual,residual,strict=True)):
                    single = Columns()
                    single.rows = old.rows.copy()
                    single.insert(col,"@"+path)
                    status,out = emit(single.solve(labels),table)
                    counts["elimination_cells"] += single.cells
                    log.append("single_"+status)
                    if out is not None:
                        trace["work"] = dict(counts,elimination_cells=counts["elimination_cells"]+old.cells+space.cells)
                        return out,trace
                else:
                    log.append("single_inconsistent")
                layer.append((path,col,log))
            for path,col,log in layer:
                if not space.insert(col,"@"+path):
                    log.append("dependent")
                    continue
                status,out = emit(space.solve(labels),table)
                log.append("joint_"+status)
                if out is not None:
                    trace["work"] = dict(counts,elimination_cells=counts["elimination_cells"]+old.cells+space.cells)
                    return out,trace
        counts["elimination_cells"] += space.cells
    trace["work"] = dict(counts,elimination_cells=counts["elimination_cells"]+old.cells)
    return dict(status="search_exhausted"),trace


def observe(request):
    print(json.dumps(request),flush=True)
    ys = json.loads(input())
    states = request["observe"]
    if len(ys)!=len(states) or any(type(y) is not int or not 0<=y<=len(s) for s,y in zip(states,ys)):
        raise ValueError("invalid population batch")
    return ys


def main():
    diagnostic,calibration = json.loads(input())
    if len(diagnostic)+len(calibration)>900:
        raise ValueError("query budget")
    ys = observe({"observe":[s for s,_ in diagnostic]})
    witness = witness_for(diagnostic,ys)
    extra = observe({"witness":witness,"observe":[s for s,_ in calibration]})
    obj,trace = search(diagnostic+calibration,ys+extra,witness)
    print(json.dumps(dict(submission=obj,search=trace),sort_keys=True,separators=(",",":")),flush=True)


if __name__=="__main__":
    main()
