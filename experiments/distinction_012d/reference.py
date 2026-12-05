"""Independent finite semantics using raw syntax, canonical-parent intervals and suffix tests."""
from itertools import product
from struct import unpack_from
from .wire import need


def execute(rows,w):
    result=[]
    for i in range(6):
        for char in w:
            i=rows[ord(char)-48][i]
        result.append(i)
    return tuple(result)


def enumerate_raw(rows):
    raw={}
    least={}
    for k in range(7):
        for t in product("0123",repeat=k):
            w="".join(t)
            v=execute(rows,w)
            raw[w]=v
            least.setdefault(v,w)
    return raw,least


def certify(raw,least,rules):
    for a,b in rules:
        need((len(a),a)>(len(b),b) and len(a)<=4 and raw[a]==raw[b],"invalid proof")
    proof=sum(6*(1+len(a)+len(b)) for a,b in rules)
    left=[a for a,b in rules]
    for k in range(4):
        for p in product("0123",repeat=k+1):
            matches=[j+1 for j,a in enumerate(left) if "".join(p).endswith(a)]
            proof+=min(matches,default=len(left))
    counts={tuple(range(6)):("",2)}
    work=2
    for v,w in least.items():
        if len(w)>=6:
            continue
        work+=bool(left)
        for a in "0123":
            child=w+a
            if any(child.endswith(x) for x in left):
                continue
            work+=7
            nxt=raw[child]
            if least[nxt]==child:
                work+=2
                counts[nxt]=(child,work)
    need(counts.keys()==least.keys(),"lost canonical transformation")
    return counts,work,proof


def inspect_table(blob):
    need(len(blob)>=4 and (len(blob)-4)%17==0,"bad packed index")
    miss,=unpack_from(">I",blob)
    result={}
    for i in range(4,len(blob),17):
        v=tuple(blob[i:i+6])
        n=blob[i+6]
        w=blob[i+7:i+7+n].decode("ascii")
        price=int.from_bytes(blob[i+13:i+17],"big")
        need(n<=6 and v not in result and all(s<=5 for s in v),"invalid index cell")
        result[v]=(w,price)
    return result,miss
