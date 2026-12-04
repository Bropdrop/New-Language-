"""Evaluator-only families and allocation. Never staged with the source worker."""
from hashlib import sha256
from itertools import product

NAMES=("inherited","information","nonlinearity","both")
CONTROLS=("010C c*d","010C a*b*c","rank-four quadratic","zero","projection","quartic")
OPS=(1,2,4,7,8,11,13,14)


def parameters(group):
    if group==0:
        return product(OPS,(1,2,3),range(8))
    if group==1:
        return product(range(2),range(2),range(8))
    return product(range(2),range(2),range(2),(1,2,3),range(8))


def outcome(group,params,x):
    a,b,c,d=[(x>>i)&1 for i in range(4)]
    residual=((1+2*(x&3))&params[-1]).bit_count()%2
    if group==0:
        h,m,_=params
        z=((x>>2)&m).bit_count()%2
        return residual^(h>>(a+2*z)&1)
    if group==1:
        i,j,_=params
        return residual^((c^i)*(d^j))
    i,j,k,m,_=params
    if group==2:
        z=((x>>2)&m).bit_count()%2
        return residual^((a^i)*(b^j)*(z^k))
    z=(x&m).bit_count()%2
    return residual^((c^i)*(d^j)*(z^k))


def pools():
    return [[sum(outcome(g,p,x)<<x for x in range(16)) for p in parameters(g)] for g in range(4)]


def allocate(seed):
    families=pools()
    def h(tag):
        return int.from_bytes(sha256(bytes.fromhex(seed)+b"/"+tag.encode()).digest(),"big")
    def pick(i):
        n=len(families[i//4])
        j=0
        while True:
            v=h(f"draw/{i}/{j}")
            if v<(1<<256)//n*n:
                return families[i//4][v%n]
            j+=1
    cases=[(NAMES[i//4],pick(i)) for i in sorted(range(16),key=lambda i:h(f"order/{i}"))]
    return cases+list(zip(CONTROLS,[61440,32896, sum((((x&5)==5)^((x&10)==10))<<x for x in range(16)),0,43690,32768]))
