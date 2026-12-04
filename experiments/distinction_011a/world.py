"""Private development population. No exports to an investigator session."""
from hashlib import sha256
from itertools import combinations


class Draw:
    def __init__(self,seed,tag):
        self.base=bytes.fromhex(seed)+b"/"+tag.encode()+b"/"
        self.i=0

    def below(self,n):
        while True:
            v=int.from_bytes(sha256(self.base+self.i.to_bytes(4,"big")).digest(),"big")
            self.i+=1
            if v<(1<<256)//n*n:
                return v%n

    def shuffle(self,n):
        a=list(range(n))
        for j in range(n-1,0,-1):
            k=self.below(j+1)
            a[j],a[k]=a[k],a[j]
        return a


def allocation(seed):
    tasks=[]
    for i in range(16):
        d=Draw(seed,f"source/{i}")
        g=i//4
        if g==0:
            item=["events",[d.below(2),d.below(3)]]
        elif g==1:
            item=["links",[d.shuffle(6),d.below(2)]]
        elif g==2:
            item=["jobs",[[1+d.below(3) for _ in range(6)],3+d.below(4),d.below(2)]]
        else:
            item=["codes",d.shuffle(8)]
        tasks.append(item)
    return [tasks[i] for i in Draw(seed,"order").shuffle(16)]+[
        ["constant",[]],["parity",[]],["component size",[]],["equal halves",[]]]


def outcome(kind,p,x):
    bits=[(x>>k)&1 for k in range(6)]
    if kind=="events":
        n=0
        for b in reversed(bits):
            if b!=p[0]:
                break
            n+=1
        return int(n%3==p[1])
    if kind=="links":
        edges=list(combinations(range(4),2))
        for side in range(1,8,2):
            if not any(b and (((side>>edges[e][0])^(side>>edges[e][1]))&1) for b,e in zip(bits,p[0])):
                return p[1]
        return 1^p[1]
    if kind=="jobs":
        weights=[w for w,b in zip(p[0],bits) if b]
        total=sum(weights)
        for assignment in range(1<<len(weights)):
            load=sum(w for k,w in enumerate(weights) if assignment>>k&1)
            if max(load,total-load)<=p[1]:
                return 1^p[2]
        return p[2]
    if kind=="codes":
        return int(p[x%8]==x//8)
    if kind=="constant":
        return 1
    if kind=="parity":
        return sum(bits)%2
    if kind=="equal halves":
        return int(x%8==x//8)
    if kind!="component size":
        raise ValueError(kind)
    group=[0,1,2,3]
    for b,(u,v) in zip(bits,combinations(range(4),2)):
        if b:
            left,right=group[u],group[v]
            group=[left if t==right else t for t in group]
    return int(group.count(group[0])==2)


def table(task):
    return sum(outcome(*task,x)<<x for x in range(64))
