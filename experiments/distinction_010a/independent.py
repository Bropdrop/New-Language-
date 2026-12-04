"""Independent finite audit semantics. Only the standard library is imported here."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, permutations, product


def eq(a,b,claim):
    if a!=b:
        raise ValueError(claim)


def codes(values):
    ordered=sorted(set(values),key=values.index)
    return tuple(ordered.index(v) for v in values)


@lru_cache(None)
def populations():
    # Partition by either creating a new singleton or placing the next token in an old block.
    cells=[((0,),)]
    for x in range(1,8):
        new=[]
        for blocks in cells:
            new.append(blocks+((x,),))
            for i,block in enumerate(blocks):
                new.append(blocks[:i]+(block+(x,),)+blocks[i+1:])
        cells=new
    parts=sorted(tuple(next(i for i,b in enumerate(bs) if x in b) for x in range(8)) for bs in cells)
    templates=[]
    for mask in range(1,8):
        projected=[tuple((x>>b)&1 for b in range(3) if mask&(1<<b)) for x in range(8)]
        templates.extend([codes([sum(s)%2 for s in projected]),codes(projected)])
    eq(len(set(parts)),4140,"partition count")
    return parts,templates


class Stream:
    def __init__(self,seed,domain):
        self.prefix=bytes.fromhex(seed)+("/"+domain+"/").encode()
        self.i=0

    def below(self,n):
        while True:
            word=int(sha256(self.prefix+self.i.to_bytes(4,"big")).hexdigest(),16)
            self.i+=1
            if word//n < (1<<256)//n:
                return word%n

    def order(self,n):
        arr=list(range(n))
        for end in reversed(range(1,n)):
            other=self.below(end+1)
            arr[other],arr[end]=arr[end],arr[other]
        return arr

    def partition(self):
        group=populations()[self.below(2)]
        return group[self.below(len(group))]


def sources(seed):
    result=[]
    for b in range(12):
        s=Stream(seed,f"source/{b}")
        p=s.partition()
        names=s.order(8)
        result.append([names[v] for v in p])
    return result+[[0]*8,[bin(x).count("1") for x in range(8)],[x%2 for x in range(8)],list(range(8))]


PAIRS=tuple((x,y) for y in range(8) for x in range(y))
NEAR=tuple(bin(x^y).count("1")==1 for x,y in PAIRS)


def relation(part):
    return tuple(part[x]==part[y] for x,y in PAIRS)


def tasks(seed,b,src):
    for index in Stream(seed,f"order/{b}").order(8):
        kind=("route","assignment")[index//4]
        slot=index%4
        s=Stream(seed,f"board/{b}/{kind}/{slot}")
        boards=[]
        for _ in range(8):
            edges=[]
            for _ in range((5,9)[index//4]):
                x=s.below(8)
                y=tuple(i for i in range(8) if i!=x)[s.below(7)]
                edges.append([PAIRS.index(tuple(sorted((x,y)))),s.below(2)])
            boards.append(edges)
        if slot<2:
            yield kind,boards,"shared",relation(src)
        elif slot==2:
            yield kind,boards,"redrawn",relation(Stream(seed,f"redraw/{b}/{kind}").partition())
        else:
            yield kind,boards,"overlap",NEAR


def bits(v,width):
    return bin((1<<width)+v)[3:]


def audit_source(labels,sub):
    eq(len(labels),24,"complete source")
    rows=[tuple(labels[3*x:3*x+3]) for x in range(8)]
    classes=codes(rows)
    k=max(classes)+1
    readout=[rows[classes.index(i)] for i in range(k)]
    eq(sub["classes"],list(classes),"quotient mismatch")
    eq(sub["readout"],[list(v) for v in readout],"readout mismatch")
    w=(k-1).bit_length()
    witness=None
    cross=False
    for x,y in PAIRS:
        old=x.bit_count()==y.bit_count()
        if old and classes[x]!=classes[y] and witness is None:
            c=next(i for i in range(3) if rows[x][i]!=rows[y][i])
            witness=dict(objects=[x,y],context=c,values=[rows[x][c],rows[y][c]])
        cross|=not old and classes[x]==classes[y]
    eq(sub["witness"],witness,"source contradiction")
    distinctions=[]
    for i,j in ((a,b) for b in range(k) for a in range(b)):
        c=next(x for x in range(3) if readout[i][x]!=readout[j][x])
        distinctions.append([classes.index(i),classes.index(j),c])
    eq(sub["distinctions"],distinctions,"missing class lower bound")
    # Exhaust all twelve full depth-three adaptive coordinate orders and prune pure leaves.
    h=bits(k-1,3)
    options=[(h+"0"+"".join(bits(c,w) for c in classes),8)]
    def prune(xs,order,depth=0):
        if len({classes[x] for x in xs})==1:
            return "0"+bits(classes[xs[0]],w),len(xs)*depth
        dim=order[0]
        results=[]
        for branch in range(2):
            subset=[x for x in xs if x>>dim&1==branch]
            rest=order[branch+1] if depth==0 else order[1:]
            results.append(prune(subset,rest,depth+1))
        return "1"+bits(dim,2)+results[0][0]+results[1][0],sum(r[1] for r in results)
    for root in range(3):
        orders=list(permutations(set(range(3))-{root}))
        for left,right in product(orders,repeat=2):
            s,n=prune(list(range(8)),[root,left,right])
            options.append((h+"1"+s,n))
    wire,steps=min(options,key=lambda pair:(len(pair[0]),pair[1],pair[0]))
    eq((sub["encoder"],sub["decisions_on_domain"]),(wire,steps),"encoder semantics/minimality")
    # Count every reachable partial assignment once, independently of the optimizer's cache.
    todo=[(None,None,None)]
    visited=set()
    meter=Counter(response_cells=24,source_pair_tests=28,class_comparisons=sum(1+i for i in classes))
    for a,b,c in distinctions:
        meter["distinguishing_bits"]+=1+c
    while todo:
        fixed=todo.pop()
        if fixed in visited:
            continue
        visited.add(fixed)
        members=[x for x in range(8) if all(v is None or x>>i&1==v for i,v in enumerate(fixed))]
        meter["tree_subproblems"]+=1
        meter["homogeneity_cells"]+=len(members)
        if len({classes[x] for x in members})>1:
            for i,v in enumerate(fixed):
                if v is None:
                    meter["tree_branches"]+=1
                    meter["split_cells"]+=len(members)
                    for value in (0,1):
                        todo.append(fixed[:i]+(value,)+fixed[i+1:])
    eq(sub["work"],dict(meter),"source construction invoice")
    return dict(k=k,wire_bits=len(wire),format=("tree" if wire[3]=="1" else "table"),
                relation=(("equivalent","coarsening"),("refinement","incomparable"))[witness is not None][cross],
                witness=witness,distinctions=len(distinctions))


@lru_cache(None)
def topology(kind):
    def decision(e):
        if kind=="route":
            visited={0}
            for _ in range(3):
                for enabled,(a,b) in zip(e,((0,1),(1,3),(0,2),(2,3),(1,2)),strict=True):
                    if enabled and a in visited:
                        visited.add(b)
            return 3 in visited
        # All assignments reachable by matching the next job to one currently free worker.
        available={frozenset(range(3))}
        for row in range(3):
            available={free-{j} for free in available for j in free if e[3*row+j]}
        return bool(available)
    m={"route":5,"assignment":9}[kind]
    return tuple(decision(tuple(bool(mask&(1<<i)) for i in range(m))) for mask in range(1<<m))


def output(kind,boards,rel):
    lookup=topology(kind)
    return sum(lookup[sum((rel[p]^neg)<<i for i,(p,neg) in enumerate(edges))]<<j
               for j,edges in enumerate(boards))


@lru_cache(None)
def cylinders():
    # Distinct partitions only. Precompute hypothesis-index bitsets for each object comparison.
    parts,templates=populations()
    cols=[sum(1<<t for t,p in enumerate(parts) if p[x]==p[y]) for x,y in PAIRS]
    return cols,Counter(parts.index(t) for t in templates)


def histogram(kind,boards):
    cols,extra=cylinders()
    universe=(1<<4140)-1
    # Evaluate via disjoint prefixes of the independent topology truth table.
    tt=topology(kind)
    def accepted(inputs):
        def recurse(column,values):
            if len(set(values))==1:
                return universe if values[0] else 0
            lo=recurse(column+1,values[::2])
            hi=recurse(column+1,values[1::2])
            return lo^(inputs[column]&(lo^hi))
        return recurse(0,tt)
    accepted_masks=[accepted([cols[p]^(universe if flip else 0) for p,flip in edges]) for edges in boards]
    result={}
    for vector in range(256):
        mask=universe
        for i,col in enumerate(accepted_masks):
            mask&=col if vector>>i&1 else universe^col
        if mask:
            result[vector]=14*mask.bit_count()+4140*sum(w for i,w in extra.items() if mask>>i&1)
    eq(sum(result.values()),115920,"prior mass")
    return result


def optimal(hist,price):
    # Work from subsets indexed by what was observed. Marginalize both observations before
    # comparing first-probe choices. Common subproblems reached in either order are cached.
    @lru_cache(None)
    def solve(mask,observed):
        valid=[(y,p) for y,p in hist.items() if y&mask==observed]
        total=sum(p for _,p in valid)
        if not total:
            return None
        mode=max(valid,key=lambda yp:(yp[1],-yp[0]))
        best=256*(total-mode[1])
        node={"guess":mode[0]}
        if mask.bit_count()<2 and best:
            for b in range(8):
                flag=1<<b
                if mask&flag:
                    continue
                left=solve(mask|flag,observed)
                right=solve(mask|flag,observed|flag)
                if left is None or right is None:
                    continue
                candidate=price*total+left[0]+right[0]
                if candidate<best:
                    best,node=candidate,{"ask":b,"branches":[left[1],right[1]]}
        return best,node
    return solve(0,0)


def observe(tree,truth):
    seen=[]
    while set(tree)=={"ask","branches"}:
        i=tree["ask"]
        if type(i)!=int or not 0<=i<8 or i in [p for p,_ in seen] or len(seen)>=2 or len(tree["branches"])!=2:
            raise ValueError("query budget or index")
        bit=(truth>>i)&1
        seen.append([i,bit])
        tree=tree["branches"][bit]
    if set(tree)!={"guess"} or type(tree["guess"])!=int or not 0<=tree["guess"]<=255:
        raise ValueError("illegal prediction")
    return tree["guess"],seen
