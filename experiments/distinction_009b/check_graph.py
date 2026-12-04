"""Independent allocation, target execution and complete scoring. No broker/solver imports."""
from collections import Counter
from hashlib import sha256
from itertools import product

from .check_source import MATCH, require

OPS=("direct","transpose","twice","common_end","common_start")
NAMES=("empty","learned","reassigned",*(f"matched{i:02}" for i in range(12)),"prior")


def stream(seed,key):
    i=0
    while True:
        yield int(sha256(bytes.fromhex(seed)+key.encode("ascii")+b"/"+str(i).encode("ascii")).hexdigest(),16)
        i+=1


def draw(src,n):
    for x in src:
        q,r=divmod(x,n)
        if q < (1<<256)//n:
            return r


def perm(src,n):
    indices=list(range(n))
    for count in range(n,1,-1):
        pos=draw(src,count)
        indices[pos],indices[count-1]=indices[count-1],indices[pos]
    return indices


def independent_graph(src,family):
    if family=="switches":
        n=13
        edges=[]
        for letter in range(4):
            first=perm(src,n)
            second=perm(src,n)
            edges.extend([letter,first[k],second[k]] for k in range(6))
    else:
        n=16
        edges=[]
        for row,col in product(range(4),repeat=2):
            for y,x in ((row,col+1),(row+1,col)):
                if y<4 and x<4 and draw(src,4)>0:
                    edges.append([draw(src,4),row*4+col,y*4+x])
    return dict(n=n,edges=sorted(edges))


def cases(seed):
    for b,m in enumerate(MATCH):
        cases=[]
        for family in ("streets","switches"):
            for j in range(4):
                src=stream(seed,f"{b}/{family}/{j}")
                g=independent_graph(src,family)
                latent=MATCH[draw(src,12)] if j==2 else m
                op="identity" if j==3 else OPS[draw(src,5)]
                cases.append((b,family,("related","related","fresh","control")[j],g,latent,op))
        for j in perm(stream(seed,"shuffle/"+str(b)),8):
            yield cases[j]


def queries(g):
    n=g["n"]
    adj=[set() for _ in range(n)]
    for _,i,j in g["edges"]:
        adj[i].add(j)
    two=[(i,j) for i,j in product(range(n),repeat=2) if i!=j and any(j in adj[v] for v in adj[i])]
    order=[(0,0),*two[:2],*(p[::-1] for p in two[:2]),*two]
    order.extend((i,j) for i,j in product(range(n),repeat=2) if i!=j)
    result=[]
    for p in order:
        if p not in result:
            result.append(p)
        if len(result)==6:
            return result


def mul(a,b):
    return {(x,z) for x,y in a for u,z in b if y==u}


def cols(g):
    return [{(i,j) for a,i,j in g["edges"] if a==k} for k in range(4)]


def answers(g,body):
    """General relational evaluator using finite sets of pairs."""
    n=g["n"]
    eye={(i,i) for i in range(n)}
    zero=set()
    arrays={"zero":zero,"identity":eye,"full":set(product(range(n),repeat=2))}
    work=Counter()
    def pack(relation):
        return tuple(sum(1<<j for i,j in relation if i==v) for v in range(n))
    for name,mat in arrays.items():
        yield name,pack(mat),work.copy()
    if body is None:
        return
    require(type(body) is list and len(body)<=3 and len(set(body))==len(body) and
            all(type(c) is str and len(c)<=3 and not set(c)-set("0123R") for c in body),"invalid grammar")
    atoms=dict(zip("0123",cols(g)))
    rel=set()
    while True:
        work["fixed_point_rounds"]+=1
        step=set(rel)
        for rule in body:
            pairs=eye
            for token in rule:
                work["row_unions"]+=len(pairs)
                pairs=mul(pairs,rel if token=="R" else atoms[token])
            step.update(pairs)
        if step==rel:
            break
        rel=step
    rev={(j,i) for i,j in rel}
    for name in OPS:
        if name=="direct":
            ans=rel
        elif name=="transpose":
            ans=rev
        else:
            a,b={"twice":(rel,rel),"common_end":(rel,rev),"common_start":(rev,rel)}[name]
            work["row_unions"]+=len(a)
            ans=mul(a,b)
        yield name,pack(ans),work.copy()


def semantic_library(g):
    """Specialized true semantics via backward reachability over ordered vertex pairs."""
    n=g["n"]
    identity=tuple(1<<i for i in range(n))
    # Precompute label compatibility of simultaneous outer steps once per graph.
    parents={}
    for a,i,u in g["edges"]:
        for b,v,j in g["edges"]:
            parents.setdefault((u,v),[]).append(((a,b),(i,j)))
    result={}
    for m in MATCH:
        frontier={(i,i) for i in range(n)}
        seen=set(frontier)
        while frontier:
            more={pair for k in frontier for letters,pair in parents.get(k,()) if letters in m}
            frontier=more-seen
            seen.update(frontier)
        right=[set() for _ in range(n)]
        left=[set() for _ in range(n)]
        for i,j in seen:
            right[i].add(j)
            left[j].add(i)
        for op in OPS:
            if op=="direct":
                rows=right
            elif op=="transpose":
                rows=left
            else:
                a,b={"twice":(right,right),"common_end":(right,left),"common_start":(left,right)}[op]
                rows=[{j for v in out for j in b[v]} for out in a]
            result[m,op]=tuple(sum(1<<j for j in row) for row in rows)
    return result,identity


def agrees(matrix,probes):
    return all((matrix[i]>>j)&1==y for i,j,y in probes)


def score_one(record,case,memory):
    block,family,kind,g,m,op=case
    require(set(record)=={"graph","observations","arms"} and record["graph"]==g,"graph allocation mismatch")
    library,identity=semantic_library(g)
    oracle=identity if op=="identity" else library[m,op]
    data=record["observations"]
    require(data==[[i,j,(oracle[i]>>j)&1] for i,j in queries(g)],"false graph observation or order")
    require(set(record["arms"])==set(NAMES),"missing arm")
    counts=Counter(mat for mat in library.values() if agrees(mat,data))
    if agrees(identity,data):
        counts[identity]+=20
    map_choice=sorted(counts,key=lambda m:(-counts[m],m))[0]
    raw=[None,memory[block],memory[(block+1)%12]]
    raw += [["",*(f"{a}R{b}" for a,b in matching)] if memory[block] is not None else None for matching in MATCH]
    bank=dict(zip(NAMES[:-1],raw,strict=True))
    verdict={}
    for arm in NAMES:
        frozen=record["arms"][arm]
        if arm=="prior":
            candidate=map_choice
            require(frozen==dict(matrix=list(candidate),work=dict(descriptions=61,compatible_matrices=len(counts))),
                    "wrong source-free choice")
        else:
            candidate=readout=None
            num=0
            for readout,mat,work in answers(g,bank[arm]):
                num+=1
                if agrees(mat,data):
                    candidate=mat
                    break
            work["matrix_candidates"]=num
            require(frozen==dict(readout=readout if candidate is not None else None,work=dict(work)),
                    "changed graph program or search cost")
        if candidate is None:
            verdict[arm]=dict(status="abstained",checked_cells=0)
        else:
            differences=[(i,j) for i in range(g["n"]) for j in range(g["n"]) if ((candidate[i]^oracle[i])>>j)&1]
            item=dict(status="refuted" if differences else "exact",checked_cells=g["n"]**2,errors=len(differences))
            if differences:
                i,j=differences[0]
                require([i,j] not in [p[:2] for p in data],"inconsistent issued prediction")
                item["counterexample"]=[i,j,(candidate[i]>>j)&1,(oracle[i]>>j)&1]
            verdict[arm]=item
    return dict(block=block+1,generator=family,stratum=kind,matching=m,readout=op,oracle=list(oracle),arms=verdict)


def score_all(seed, folder, read, memory):
    records=read(folder,"graphs.json")
    return [score_one(r,c,memory) for r,c in zip(records,cases(seed),strict=True)]

