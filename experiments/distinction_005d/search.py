"""Exhaustive synthesis from population vectors, including every affordable scalar correction."""
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import combinations,product
from math import gcd
from pathlib import Path
import json
import sys

from experiments.distinction_005a.investigator import OLD,combine,inherited
from experiments.distinction_005a.plan import key
from experiments.distinction_005b.learner import CELL,MASK,gamma,shift,word_ids

CAP = 40
OP = {"S":"00","X":"01","A":"10","B":"11"}


class Exhausted(Exception):
    pass


def price(k):
    return 2*k.bit_length()-1


def field_cost(length):
    return 3+price(length+1)+2*length


def packed(values):
    return sum(v<<(32*j) for j,v in enumerate(values))


class Observations:
    def __init__(self,data):
        states = data["states"]
        old = [inherited(key(s)) for s in states]
        if any(key(states[j])!=key(states[j+1]) for j in range(0,12,2)):
            raise ValueError("false full-K pair")
        self.old = [packed(col) for col in zip(*old)]
        hist = [Counter(word_ids(s)) for s in states]
        columns = [packed([h[m] for h in hist]) for m in range(128)]
        self.lookup = []
        for start in range(0,128,8):
            self.lookup.append([sum(columns[start+j] for j in range(8) if b>>j&1) for b in range(256)])
        self.targets = defaultdict(list)
        self.witnesses = []
        for i,labels in enumerate(data["labels"]):
            contrast = tuple(labels[k]-labels[k+1] for k in range(0,12,2))
            self.witnesses.append(next((j for j,v in enumerate(contrast) if v),None))
            if any(contrast):
                self.targets[direction(contrast)].append((i,packed(labels),next(x for x in contrast if x)))

    @lru_cache(maxsize=16000)
    def column(self,sig):
        return sum(lut[(sig>>(8*j))&255] for j,lut in enumerate(self.lookup))


def direction(v):
    g = gcd(*v)
    if not g:
        return ()
    sign = 1 if next(z for z in v if z)>0 else -1
    return tuple(sign*z//g for z in v)


def apply(sig,op,gates):
    if op=="S":
        return shift(sig)
    if op=="X":
        return sig^CELL
    return combine(sig,CELL,gates["AB".index(op)],MASK)


def used(path):
    return int("A" in path)+2*int("B" in path)


def encode(reg,d,terms):
    ordered = sorted(terms,key=lambda term:(term[0] not in OLD, OLD.index(term[0]) if term[0] in OLD else term[0]))
    bits = "0" if not reg else "1"+format(reg[0],"04b")[::-1]
    bits += gamma(d)+gamma(1+len(terms))
    for name,w in ordered:
        scalar = name in OLD
        bits += ("0" if scalar else "1")+str(int(w<0))+gamma(abs(w))
        bits += format(OLD.index(name),"04b") if scalar else gamma(len(name)+1)+"".join(OP[c] for c in name)
    if len(reg)==2:
        bits += format(reg[1],"04b")[::-1]
    return bits


def corrections(obs,reg,limit):
    # Subtract a minimal five-step informative term and smallest one-term header first.
    room = CAP-(5+4*len(reg))-field_cost(5)
    atoms = [(name,col,7,0) for name,col in zip(OLD,obs.old)]
    for n in range(5):
        if field_cost(n)>room:
            break
        for letters in product("SX"+"AB"[:len(reg)],repeat=n):
            path = "".join(letters)
            sig = CELL
            for op in path:
                sig = apply(sig,op,reg)
            atoms.append((path,obs.column(sig),field_cost(n),used(path)))
    result = defaultdict(list)
    count = 0
    def extend(start,cost,total,mask,terms):
        nonlocal count
        count += 1
        if count>limit:
            raise Exhausted
        result[total].append((cost,mask,terms))
        for j in range(start,len(atoms)):
            name,col,unit,flags = atoms[j]
            available = room-cost-unit
            if available<0:
                continue
            for w in range(1,1<<(1+available//2)):
                more = unit+price(w)-1
                for signed in (w,-w):
                    extend(j+1,cost+more,total+signed*col,mask|flags,terms+((name,signed),))
    extend(0,0,0,0,())
    return result,count


def registry(obs,reg,edge_limit=2_000_000,scalar_limit=50_000_000):
    edges = tests = paths = correction_count = 0
    chosen = {}
    complete = True
    decl = 1+4*len(reg)
    all_flags = (1<<len(reg))-1
    try:
        suffix,correction_count = corrections(obs,reg,scalar_limit)
        layer = {(CELL,0,0):""}
        seen = set(layer)
        tested = set()
        for depth in range(11):
            following = {}
            for (sig,shifts,flags),path in layer.items():
                if depth>=5 and (sig,flags) not in tested:
                    tested.add((sig,flags))
                    paths += 1
                    col = obs.column(sig)
                    v = tuple(((col>>(32*i))&255)-((col>>(32*(i+1)))&255) for i in range(0,12,2))
                    for i,target,delta in obs.targets.get(direction(v),()):
                        denom = next(x for x in v if x)
                        factor = gcd(delta,denom)*(1 if denom>0 else -1)
                        w0,d0 = delta//factor,denom//factor
                        for m in range(1,4096//d0+1):
                            d,w = d0*m,w0*m
                            cost = decl+price(d)+field_cost(depth)+price(abs(w))-1
                            if cost+3>CAP or abs(w)>65536:
                                break
                            tests += 1
                            if tests>scalar_limit:
                                raise Exhausted
                            for rest,mask,terms in suffix.get(d*target-w*col,()):
                                size = cost+price(2+len(terms))+rest
                                if (size>CAP or flags|mask!=all_flags or
                                        gcd(d,w,*(z for _,z in terms))!=1):
                                    continue
                                if i not in chosen or size<=len(chosen[i]):
                                    wire = encode(reg,d,terms+((path,w),))
                                    assert len(wire)==size
                                    if i not in chosen or (size,wire)<(len(chosen[i]),chosen[i]):
                                        chosen[i] = wire
                if depth==10 or decl+1+3+field_cost(depth+1)>CAP:
                    continue
                for op in "SX"+"AB"[:len(reg)]:
                    if op=="S" and shifts==6:
                        continue
                    edges += 1
                    if edges>edge_limit:
                        raise Exhausted
                    state = (apply(sig,op,reg),shifts+(op=="S"),flags|used(op))
                    if state not in seen:
                        seen.add(state)
                        following[state] = path+op
            layer = following
    except Exhausted:
        complete = False
    return dict(registry=reg,complete=complete,wires=[chosen.get(i) for i in range(len(obs.witnesses))],
                work=dict(edges=edges,large_functions=paths,denominators=tests,corrections=correction_count))


def search(data):
    obs = Observations(data)
    rows = [registry(obs,reg) for k in range(3) for reg in combinations(range(16),k)]
    return dict(witness_pair_indices=obs.witnesses,rows=rows)


if __name__=="__main__":
    src,dst = map(Path,sys.argv[1:])
    dst.write_text(json.dumps(search(json.loads(src.read_text())),separators=(",",":"))+"\n")
