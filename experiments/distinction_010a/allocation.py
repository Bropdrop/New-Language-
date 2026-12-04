"""Evaluator-only development generation. No private identifiers are passed to a policy."""
from hashlib import sha256
from .distribution import canonical, partitions, structures

KINDS=("route","assignment")


class Draw:
    def __init__(self,seed,tag):
        self.prefix=bytes.fromhex(seed)+b"/"+tag.encode()+b"/"
        self.counter=0

    def pick(self,n):
        while True:
            raw=sha256(self.prefix+self.counter.to_bytes(4,"big")).digest()
            self.counter+=1
            x=int.from_bytes(raw,"big")
            if x<2**256-2**256%n:
                return x%n

    def shuffle(self,n):
        out=list(range(n))
        for j in range(n-1,0,-1):
            k=self.pick(j+1)
            out[k],out[j]=out[j],out[k]
        return out


def latent(draw,all_parts,sparse):
    pool=(all_parts,sparse)[draw.pick(2)]
    return pool[draw.pick(len(pool))]


def source_worlds(seed):
    all_parts=list(partitions())
    sparse=list(structures())
    worlds=[]
    for i in range(12):
        draw=Draw(seed,"source/"+str(i))
        partition=latent(draw,all_parts,sparse)
        responses=draw.shuffle(8)
        worlds.append([responses[c] for c in partition])
    return worlds+[[0]*8,[x.bit_count() for x in range(8)],[x&1 for x in range(8)],list(range(8))]


def boards(seed,block):
    out=[]
    for kind in KINDS:
        for slot in range(4):
            draw=Draw(seed,f"board/{block}/{kind}/{slot}")
            tests=[]
            for _ in range(8):
                edges=[]
                for _ in range(5 if kind=="route" else 9):
                    a=draw.pick(8)
                    b=draw.pick(7)
                    b+=b>=a
                    lo,hi=sorted((a,b))
                    edges.append([hi*(hi-1)//2+lo,draw.pick(2)])
                tests.append(edges)
            out.append((kind,slot,tests))
    return [out[j] for j in Draw(seed,f"order/{block}").shuffle(8)]


def targets(seed):
    from .wire import relation
    all_parts=list(partitions())
    sparse=list(structures())
    sources=source_worlds(seed)
    for i in range(12):
        for kind,slot,board in boards(seed,i):
            if slot<2:
                mask=relation(sources[i])
                condition="shared"
            elif slot==2:
                mask=relation(latent(Draw(seed,f"redraw/{i}/{kind}"),all_parts,sparse))
                condition="redrawn"
            else:
                mask=sum(((i^j).bit_count()<=1)<<(j*(j-1)//2+i) for j in range(8) for i in range(j))
                condition="overlap"
            yield i,kind,condition,board,mask
