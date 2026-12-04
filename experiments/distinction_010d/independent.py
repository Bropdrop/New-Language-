"""Independent mathematics, allocation and evaluation. No investigator or checker imports."""
from hashlib import sha256
from itertools import combinations,product

PAIRS=tuple(combinations(range(4),2))
HIGHER=sum(1<<m for m in range(16) if m.bit_count()>1)
CUBIC=sum(1<<m for m in range(16) if m.bit_count()==3)


def check(a,b,msg):
    if a!=b:
        raise ValueError(msg)


def classify(t):
    blocks=[(t>>(4*k))&15 for k in range(4)]
    stabilizer=sum(all(blocks[j]==blocks[j^k] for j in range(4)) for k in range(4))
    dim={4:0,2:1,1:2}[stabilizer]
    # Parallel subset inversion on sixteen packed coefficients.
    coeff=t
    for shift,mask in ((1,0xaaaa),(2,0xcccc),(4,0xf0f0),(8,0xff00)):
        coeff^=(coeff<<shift)&mask
    if coeff&0x8000:
        return dim,3
    if coeff&CUBIC:
        return dim,2
    if not coeff&HIGHER:
        return dim,0
    matrix=[0]*4
    for i,j in PAIRS:
        if coeff & (1<<((1<<i)+(1<<j))):
            matrix[i]|=1<<j
            matrix[j]|=1<<i
    pivots={}
    for row in matrix:
        for column in sorted(pivots,reverse=True):
            if row&(1<<column):
                row^=pivots[column]
        if row:
            pivots[row.bit_length()-1]=row
    return dim,1 if len(pivots)==2 else 2


def ev(p,x):
    inputs=[(x//1)%2,(x//2)%2]
    hi=(x//4%2,x//8%2)
    for m in p["sensors"]:
        inputs.append(sum(b for i,b in enumerate(hi) if m&(1<<i))%2)
    def linear(m,values):
        return sum(bit for i,bit in enumerate(values) if m>>i&1)%2
    if p["mode"]=="poly":
        return sum(all(b for i,b in enumerate(inputs) if m>>i&1) for m in p["terms"])%2
    result=linear(p["residual"],[1]+inputs)
    if p["mode"]=="product":
        q,r=p["args"]
        result=(result+linear(q,inputs)*linear(r,inputs))%2
    return result


def catalogue():
    buckets=[[] for _ in range(4)]
    rows=[tuple((x>>i)&1 for i in range(4)) for x in range(16)]
    nonaffine=[h for h in range(16) if sum((h>>v)&1 for v in range(4)) in (1,3)]
    for g in range(4):
        if g==0:
            draws=product(nonaffine,range(1,4),range(8))
        elif g==1:
            draws=product(range(2),range(2),range(8))
        else:
            draws=product(range(2),range(2),range(2),range(1,4),range(8))
        for params in draws:
            ans=[]
            for a,b,c,d in rows:
                l=params[-1]
                residual=(l%2+a*(l//2%2)+b*(l//4%2))%2
                if g==0:
                    h,m,_=params
                    z=(c*(m%2)+d*(m//2))%2
                    v=h//(2**(2*z+a))%2
                elif g==1:
                    i,j,_=params
                    v=(c!=i) and (d!=j)
                else:
                    i,j,k,m,_=params
                    first,second,third,fourth=(a,b,c,d) if g==2 else (c,d,a,b)
                    v=(first!=i) and (second!=j) and ((third*(m%2)+fourth*(m//2))%2!=k)
                ans.append(int(v!=residual))
            buckets[g].append((list(params),sum(y<<x for x,y in enumerate(ans))))
    return buckets


def allocation(seed,buckets):
    def val(tag):
        return int(sha256(bytes.fromhex(seed)+("/"+tag).encode()).hexdigest(),16)
    out=[]
    for i in sorted(range(16),key=lambda i:val("order/"+str(i))):
        b=buckets[i//4]
        j=0
        while True:
            q,r=divmod(val(f"draw/{i}/{j}"),len(b))
            if q<(1<<256)//len(b):
                break
            j+=1
        out.append([("inherited","information","nonlinearity","both")[i//4],b[r][1]])
    for name,positive in (("010C c*d",[12,13,14,15]),("010C a*b*c",[7,15]),
                          ("rank-four quadratic",[x for x in range(16) if ((x&5)==5)!=((x&10)==10)]),
                          ("zero",[]),("projection",range(1,16,2)),("quartic",[15])):
        out.append([name,sum(1<<x for x in positive)])
    return out


def odd(rows,k,ys):
    if len(rows)!=2**k or len(set(rows))!=len(rows) or not set(rows)<=ys.keys():
        return False
    free={i for i in range(4) if len({(x>>i)&1 for x in rows})==2}
    return len(free)==k and sum(ys[x] for x in rows)%2==1


FACES=[sorted(x for x in range(16) if (x&fixed)==offset)
       for fixed in (1,2,4,8) for offset in (0,fixed)]


def check_prefix(sub,rows,old):
    ys=dict(rows)
    t=sum(v<<x for x,v in rows)
    allowed=[z for z in old if (z^t)&511==0]
    nine=sub["nine"]
    if "table" in nine:
        z=nine["table"]
        check(z in allowed,True,"not an inherited completion")
        m=nine["mask"]
        check(m in (1,2,3),True,"bad completion mask")
        for x in range(16):
            i=x%4+4*((x//4&m).bit_count()%2)
            direct=sum((nine["coefficients"]>>j&1) for j in range(7) if i&j==j)%2
            check(z>>x&1,direct,"incorrect completion definition")
        ce=next((x for x,y in rows[9:] if z>>x&1!=y),None)
    else:
        check(allowed,[],"claimed exclusion of compatible table")
        check(len(nine["exclusions"]),3,"incomplete mask exclusions")
        for m,indices in enumerate(nine["exclusions"],1):
            check(set(indices)<=set(range(9)),True,"undisclosed exclusion row")
            vals=[x%4+4*((x//4&m).bit_count()%2) for x in indices]
            for term in range(7):
                check(sum((v&term)==term for v in vals)%2,0,"uncancelled projected monomial")
            check(sum(ys[x] for x in indices)%2,1,"dependent observations have equal parity")
        ce=None
    check(sub["first_refutation"],ce,"refutation chronology")
    check(len(sub["trace"]),len(rows),"trace coverage")
    carried=None
    for q,step in enumerate(sub["trace"],1):
        pref=dict(rows[:q])
        check(len(step["hidden"]),3,"hidden proof scope")
        for k,pair in enumerate(step["hidden"],1):
            possible=any(i^j==4*k and a!=b for (i,a),(j,b) in combinations(rows[:q],2))
            check(pair is not None,possible,"partial hidden witness availability")
            if possible:
                x,y=pair
                check(x in pref and y in pref and x^y==4*k and pref[x]!=pref[y],True,"false hidden witness")
        cube=step["cube"]
        check(cube is not None,any(odd(face,3,pref) for face in FACES),"cube availability")
        if cube is not None:
            check(odd(cube,3,pref),True,"invalid cube")
        if carried is None and (all(step["hidden"]) or cube is not None or (q==9 and not allowed)):
            carried=q
    return carried
