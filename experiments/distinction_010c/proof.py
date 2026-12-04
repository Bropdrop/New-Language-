"""Independent finite semantics for scientific certificates; standard library only."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product


def require(test, what):
    if not test:
        raise ValueError(what)


def bits(x, n):
    return tuple((x // 2**i) % 2 for i in range(n))


def fields(p):
    require(type(p) in (list,tuple) and len(p)==5 and all(type(v) is int for v in p),"program shape")
    s,l,h,u,v=p
    limit=8 if s==0 else 16
    require(0<=s<=3 and all(0<=a<limit for a in (l,u,v)) and -1<=h<16,"program range")
    require(h!=-1 or (u,v)==(0,0),"unused arguments")
    return s,l,h,u,v


def measure(s,x):
    a,b,c,d=bits(x,4)
    return (1,a,b) if s==0 else (1,a,b,sum(v*w for v,w in zip(bits(s,2),(c,d)))%2)


def parity(m, values):
    return sum(v for i,v in enumerate(values) if m & 2**i)%2


def evaluate(p,x):
    s,l,h,u,v=fields(p)
    values=measure(s,x)
    y=parity(l,values)
    if h!=-1:
        index=parity(u,values)+2*parity(v,values)
        y=(y+bits(h,4)[index])%2
    return y


def width(p):
    s,_,h,_,_=fields(p)
    w=3+int(s!=0)
    return 3+w+(0 if h==-1 else 4+2*w)


@lru_cache(None)
def census():
    counts={}
    winner={}
    for s in range(4):
        lines=[measure(s,x) for x in range(16)]
        masks=range(2**len(lines[0]))
        cols=[[parity(m,row) for row in lines] for m in masks]
        packed=[sum(b<<i for i,b in enumerate(col)) for col in cols]
        def register(table,l,h,u,v):
            p=(s,l,h,u,v)
            k=(s!=0)+2*(h!=-1)
            counts.setdefault(table,[0]*4)[k]+=1
            rank=(int(s!=0)+int(h!=-1),3+len(lines[0])+(0 if h==-1 else 4+2*len(lines[0])),p)
            if table not in winner or rank<winner[table]:
                winner[table]=rank
        for l,t in enumerate(packed):
            register(t,l,-1,0,0)
        # Tabulate each synthesized binary operation by scalar execution on the 16 raw rows.
        for u,v in product(masks,repeat=2):
            index=[i+2*j for i,j in zip(cols[u],cols[v])]
            for h in range(16):
                values=bits(h,4)
                z=sum(values[k]<<x for x,k in enumerate(index))
                for l,t in enumerate(packed):
                    register(z^t,l,h,u,v)
    return [[t,list(winner[t][-1]),counts[t]] for t in sorted(counts)]


def collision(log,pair):
    labels=dict(log)
    require(isinstance(pair,list) and len(pair)==2,"missing measurement witness")
    x,y=pair
    require(x in labels and y in labels and x%4==y%4 and labels[x]!=labels[y],"false measurement witness")


def dependency(log,rows):
    labels=dict(log)
    require(type(rows) is list and len(set(rows))==len(rows) and set(rows)<=labels.keys(),"invalid dependency rows")
    require(len(rows)%2==0 and all(sum(bits(x,4)[i] for x in rows)%2==0 for i in range(4))
            and sum(labels[x] for x in rows)%2==1,"false affine exclusion")


def population():
    rows=[bits(x,4) for x in range(16)]
    def pack(ys):
        return sum((y%2)<<i for i,y in enumerate(ys))
    linear=lambda n,b:sum(x*y for x,y in zip(bits(n,len(b)),b))%2
    ops=[n for n in range(16) if sum(bits(n,4)) in (1,3)]
    base=[pack(o+linear(m,r[:2]) for r in rows) for m in (1,2,3) for o in (0,1)]
    sensors=[pack(linear(l,(1,*r[:2]))+linear(m,r[2:]) for r in rows) for l in range(8) for m in (1,2,3)]
    calls=[pack(bits(h,4)[a+2*b] for a,b,_,_ in rows) for h in ops]
    both=[]
    for a,b,h,l in product(range(1,4),range(1,4),ops,range(8)):
        both.append(pack(bits(h,4)[linear(a,r[:2])+2*linear(b,r[2:])]+linear(l,(1,*r[:2])) for r in rows))
    return base,sensors,calls,both


def allocations(seed):
    groups=population()
    def integer(tag):
        return int(sha256(bytes.fromhex(seed)+("/"+tag).encode()).hexdigest(),16)
    def sample(tag,n):
        i=0
        while True:
            q,r=divmod(integer(tag+"/"+str(i)),n)
            if q<(1<<256)//n:
                return r
            i+=1
    tasks=[]
    for i in sorted(range(16),key=lambda i:integer("order/"+str(i))):
        g=i//4
        tasks.append((("base","measurement","operation","both")[g],groups[g][sample("source/"+str(i),len(groups[g]))]))
    tasks.extend((name,sum(f(*bits(x,4))<<x for x in range(16))) for name,f in (
        ("constant",lambda a,b,c,d:0),("projection",lambda a,b,c,d:a),("two hidden bits",lambda a,b,c,d:c*d),
        ("degree three",lambda a,b,c,d:a*b*c)))
    for i,(name,t) in enumerate(tasks):
        other={}
        for kind in ("constraints","dynamics"):
            tag=f"alternate/{i}/{kind}/"
            group=groups[sample(tag+"group",4)]
            other[kind]=group[sample(tag+"table",len(group))]
        yield name,t,other


def panel_spec():
    result={}
    for kind,n,size in (("constraints",6,4),("dynamics",5,5)):
        result[kind]=[]
        for board in range(6):
            clauses=[]
            for edge in range(size):
                def hashed(x):
                    return sha256(f"010C/{kind}/{board}/{edge}/{x}".encode()).hexdigest()
                pins=sorted(range(n),key=hashed)[:4]
                signs=int(hashed("signs")[:2],16)
                clauses.append([pins,signs%16,(signs//16)%2])
            result[kind].append(clauses)
    return result


@lru_cache(None)
def routing(kind):
    n=6 if kind=="constraints" else 5
    return [[[ (sum((state[j]^sign)<<v for v,(j,sign) in enumerate(zip(pins,bits(mask,4)))),flip)
               for pins,mask,flip in clauses] for state in [bits(i,n) for i in range(1<<n)]]
            for clauses in panel_spec()[kind]]


@lru_cache(None)
def profile(t,kind):
    out=[]
    for board in routing(kind):
        if kind=="constraints":
            # Intersect the bitsets of assignments satisfying each constraint.
            accepted=(1<<64)-1
            for j in range(4):
                satisfying=0
                for i,row in enumerate(board):
                    x,neg=row[j]
                    if (t>>x&1)!=neg:
                        satisfying|=1<<i
                accepted &= satisfying
            out.append(accepted.bit_count())
        else:
            nxt=[sum(((t>>x&1)^flip)<<j for j,(x,flip) in enumerate(row)) for row in board]
            # For a functional graph only cycles of size 1 or 3 return after three steps.
            remaining=set(range(32))
            count=0
            while remaining:
                path={}
                i=next(iter(remaining))
                while i in remaining:
                    remaining.remove(i)
                    path[i]=len(path)
                    i=nxt[i]
                if i in path:
                    period=len(path)-path[i]
                    if 3%period==0:
                        count+=period
            out.append(count)
    return tuple(out)
