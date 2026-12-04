"""Independent raw syntax enumeration on a de Bruijn cycle and a modular polynomial lower bound."""
from collections import Counter,defaultdict
from functools import lru_cache
from hashlib import sha256
from math import gcd

from .semantics import inherited_array

P = (1<<61)-1
FULL = (1<<128)-1


def de_bruijn():
    # Euler tour of six-bit vertices, appending one edge bit for each seven-bit word.
    edges = {v:[0,1] for v in range(64)}
    walk = [(0,None)]
    circuit = []
    while walk:
        v,bit = walk[-1]
        if edges[v]:
            z = edges[v].pop()
            walk.append((((v<<1)|z)&63,z))
        else:
            walk.pop()
            if bit is not None:
                circuit.append(bit)
    return circuit[::-1]


def dot_chunks(weights):
    chunks = []
    for j in range(0,128,8):
        vals = [0]
        for w in weights[j:j+8]:
            vals += [x+w for x in vals]
        chunks.append(vals)
    return chunks


def apply_map(chunks,field):
    return sum(c[b] for c,b in zip(chunks,field.to_bytes(16,"little"),strict=True))


class Auditor:
    def __init__(self,states,tables):
        cycle = de_bruijn()
        self.initial = sum(x<<i for i,x in enumerate(cycle))
        words = [sum(cycle[(i+j)%128]<<j for j in range(7)) for i in range(128)]
        assert sorted(words)==list(range(128))
        # Local delta at pattern u contributes (-1)^|m-u| to every monomial m containing u.
        points = [int.from_bytes(sha256(f"005D/{m//(m&-m) if m else 0}".encode()).digest()[:8],"big")%P
                  for m in range(256)]
        dual = [sum(points[m]*(-1)**((m^u).bit_count()) for m in range(256) if u&m==u)%P for u in range(256)]
        self.field_hash = dot_chunks([(dual[u]+dual[u+128])%P for u in words])
        self.old = [sum(x*y for x,y in zip(dual,inherited_array(j)))%P for j in range(14)]
        hist = []
        for s in states[:12]:
            hist.append(Counter(sum(int(s[(i+j)%len(s)])<<j for j in range(7)) for i in range(len(s))))
        self.contrasts = [dot_chunks([hist[k][u]-hist[k+1][u] for u in words]) for k in range(0,12,2)]
        self.targets = defaultdict(list)
        self.size = len(tables)
        for j,t in enumerate(tables):
            delta = tuple(sum((hist[k][u]-hist[k+1][u])*((t>>(u&31))&1) for u in words)
                          for k in range(0,12,2))
            if any(delta):
                h = sum(w for u,w in enumerate(dual) if t>>(u&31)&1)%P
                self.targets[line(delta)].append((j,h,next(v for v in delta if v)))

    @lru_cache(maxsize=32768)
    def inspect(self,v):
        delta = tuple(apply_map(c,v) for c in self.contrasts)
        return line(delta),next((q for q in delta if q),0),apply_map(self.field_hash,v)%P


def line(delta):
    g = gcd(*delta)
    sign = next((v for v in delta if v),0)
    if g:
        return tuple(v//(g if sign>0 else -g) for v in delta)
    return ()


def width(k):
    return len(bin(k)[2:])*2-1


def instruction(v,op,initial):
    if op=="S":
        return (v>>1)|((v&1)<<127)
    if op=="X":
        return v^initial
    cofactors = (0,FULL^v,v,FULL)
    return (cofactors[op&3] & (FULL^initial)) | (cofactors[op>>2] & initial)


class Limit(Exception):
    pass


def lower_bounds(audit,reg,edge_limit=2_000_000,scalar_limit=50_000_000):
    # Track actual paid use. Traverse every eligible prefix; only terminal statistics are compacted.
    decl = 1+4*len(reg)
    symbols = ["S","X",*reg]
    short = [(7,h,0) for h in audit.old]
    large = {}
    edges = queries = 0
    def walk(v,depth,shifts,flags):
        nonlocal edges
        atom = 3+2*depth+width(depth+1)
        if depth<=4:
            if atom<=40-decl-4-18:
                short.append((atom,apply_map(audit.field_hash,v)%P,flags))
        else:
            key = (v,flags)
            large[key] = min(large.get(key,100),atom)
        child = depth+1
        if child>10 or decl+4+3+2*child+width(child+1)>40:
            return
        for j,op in enumerate(symbols):
            if j==0 and shifts==6:
                continue
            edges += 1
            if edges>edge_limit:
                raise Limit
            walk(instruction(v,op,audit.initial),child,shifts+(j==0),flags|(0 if j<2 else 1<<(j-2)))

    minima = [None]*audit.size
    suffixes = 0
    try:
        walk(audit.initial,0,0,0)
        # Enumerate residuals by exact term prices and ordered distinct atom indices.
        room = 40-decl-4-18
        prices = defaultdict(list)
        for idx,(cost,h,flags) in enumerate(short):
            for extra in range(0,room-cost+1,2):
                for w in range(1<<(extra//2),2<<(extra//2)):
                    for z in (w,-w):
                        prices[cost+extra].append((idx,z,z*h%P,flags))
        residuals = defaultdict(set)
        def sums(cost,start,value,flags,n,div):
            nonlocal suffixes
            suffixes += 1
            if suffixes>scalar_limit:
                raise Limit
            residuals[value].add((cost+width(n+2),flags,div))
            for c,entries in prices.items():
                if cost+c>room:
                    continue
                for idx,z,h,f in entries:
                    if idx>=start:
                        sums(cost+c,idx+1,(value+h)%P,flags|f,n+1,gcd(div,z))
        sums(0,0,0,0,0,0)
        for (field,used),atom in large.items():
            vector,den,signature = audit.inspect(field)
            for j,target,num in audit.targets.get(vector,()):
                d = 1
                while d<=4096 and decl+width(d)+atom+3<=40:
                    if d*num%den==0:
                        w = d*num//den
                        cost = decl+width(d)+atom+width(abs(w))-1
                        if cost+3>40 or abs(w)>65536:
                            break
                        queries += 1
                        if queries>scalar_limit:
                            raise Limit
                        for tail,flags,div in residuals.get((d*target-w*signature)%P,()):
                            size = cost+tail
                            if (size<=40 and flags|used==(1<<len(reg))-1 and gcd(d,w,div)==1 and
                                    (minima[j] is None or size<minima[j])):
                                minima[j] = size
                    d += 1
    except Limit:
        return None,dict(edges=edges,queries=queries,suffixes=suffixes)
    return minima,dict(edges=edges,queries=queries,suffixes=suffixes)
