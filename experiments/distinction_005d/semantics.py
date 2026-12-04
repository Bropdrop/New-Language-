"""Evaluator semantics for complete wires and exact cyclic polynomials."""
from functools import lru_cache
from math import gcd

from experiments.distinction_005a.audit import NAMES, bitrow, check, grouped, local_arrays
from experiments.distinction_005b.semantics import Reader


def decode(wire):
    check(len(wire)<=40,"wire budget")
    r = Reader(wire)
    gates = []
    if r.take(1)=="1":
        gates.append(int(r.take(4)[::-1],2))
    d,m = r.gamma(),r.gamma()-1
    check(d<=4096 and m<=128,"scalar bounds")
    old,fields = [],[]
    for _ in range(m):
        kind,sign,weight = r.take(1),r.take(1),r.gamma()
        check(weight<=65536,"weight")
        weight *= -1 if sign=="1" else 1
        if kind=="0":
            idx = int(r.take(4),2)
            check(idx<len(NAMES) and not fields and (not old or old[-1][0]<idx),"inherited order")
            old.append((idx,weight))
        else:
            n = r.gamma()-1
            check(n<=10,"path length")
            path = "".join("SXAB"[int(r.take(2),2)] for _ in range(n))
            check(path.count("S")<=6 and (not fields or fields[-1][0]<path),"field order")
            fields.append((path,weight))
    calls = "".join(p for p,_ in fields)
    if "B" in calls:
        gates.append(int(r.take(4)[::-1],2))
        check(len(gates)==2 and gates[0]<gates[1],"second definition")
    check(bool(gates)==("A" in calls) and ("B" not in calls or len(gates)==2),"declaration use")
    check(r.i==len(wire) and max(len(old),len(fields))<=64,"trailing bits or term count")
    check(gcd(d,*(w for _,w in old+fields))==1,"unreduced")
    return tuple(gates),d,old,fields


@lru_cache(maxsize=None)
def inherited_array(j):
    return local_arrays(dict(inherited=[[1,NAMES[j]]],feature=[],operator_table=None))[0]


def site(path,gates,bits):
    def at(k,offset):
        b = bits[offset]
        if k==0:
            return b
        op = path[k-1]
        if op=="S":
            return at(k-1,offset+1)
        a = at(k-1,offset)
        if op=="X":
            return a^b
        return (gates["AB".index(op)]>>(a+2*b))&1
    return at(len(path),0)


def polynomial(wire):
    gates,d,old,fields = decode(wire)
    local = []
    for i in range(256):
        bits = bitrow(i,8)
        local.append(sum(w*inherited_array(j)[i] for j,w in old)+
                     sum(w*site(path,gates,bits) for path,w in fields))
    return d,grouped(local),local


def execute(wire,state,old):
    gates,d,prior,terms = decode(wire)
    result = sum(w*old[i] for i,w in prior)
    x = [int(b) for b in state]
    for path,w in terms:
        values = x
        for op in path:
            if op=="S":
                values = values[1:]+values[:1]
            elif op=="X":
                values = [a^b for a,b in zip(values,x)]
            else:
                table = gates["AB".index(op)]
                values = [table>>(a+2*b)&1 for a,b in zip(values,x)]
        result += w*sum(values)
    return divmod(result,d)
