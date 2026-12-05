"""Finite transformation language and learned constructor semantics."""
from collections import defaultdict
from itertools import permutations,product
from struct import Struct,pack

ENTRY=Struct(">6BB6sI")


def words(depth):
    return ("".join(x) for n in range(depth+1) for x in product("0123",repeat=n))


def value(rows,w):
    v=list(range(6))
    for c in w:
        v=[rows[int(c)][s] for s in v]
    return tuple(v)


def index(rows,depth):
    earlier={}
    short=[]
    long=[]
    for w in words(depth):
        v=value(rows,w)
        if v not in earlier:
            earlier[v]=w
        elif not any(a in w for a,b in short):
            (short if len(w)<4 else long).append([w,earlier[v]])
    return short,long


def pattern(pair):
    names={}
    def render(w):
        return "".join(names.setdefault(c,chr(97+len(names))) for c in w)
    return "/".join(render(w) for w in pair)


def groups(pairs):
    parts=defaultdict(list)
    for pair in pairs:
        parts[pattern(pair)].append(pair)
    return sorted(parts.items(),key=lambda item:(-len(item[1]),item[0]))


def instantiate(rows,short,template):
    x,y=template.split("/")
    variables=sorted(set(x+y))
    accepted={}
    counts=defaultdict(int)
    for perm in permutations("0123",len(variables)):
        sub=str.maketrans(dict(zip(variables,perm)))
        lhs,rhs=sorted([x.translate(sub),y.translate(sub)],key=lambda w:(len(w),w),reverse=True)
        if lhs==rhs or len(lhs)!=4 or any(a in lhs for a,b in short):
            counts["ineligible"]+=1
        elif value(rows,lhs)!=value(rows,rhs):
            counts["false"]+=1
        elif lhs in accepted:
            counts["duplicate"]+=1
        else:
            accepted[lhs]=rhs
            counts["proven"]+=1
    return [[x,accepted[x]] for x in sorted(accepted)],dict(counts)


def catalogue(rows,rules):
    proof=0
    for a,b in rules:
        if not ((len(b),b)<(len(a),a) and len(a)<=4 and value(rows,a)==value(rows,b)):
            raise ValueError("uncertified equation")
        proof+=6*(len(a)+len(b)+1)
    allowed={}
    if rules:
        for p in words(3):
            letters=""
            for c in "0123":
                for a,b in rules:
                    proof+=1
                    if (p+c).endswith(a):
                        break
                else:
                    letters+=c
            allowed[p]=letters
    origin=tuple(range(6))
    queue=[("",origin)]
    times={origin:("",2)}
    work=2
    for w,v in queue:
        if len(w)==6:
            break
        work+=int(bool(rules))
        for c in allowed.get(w[-3:],"0123"):
            nxt=tuple(rows[int(c)][s] for s in v)
            work+=7
            if nxt not in times:
                work+=2
                times[nxt]=(w+c,work)
                queue.append((w+c,nxt))
    return times,work,proof


def binary(times,miss):
    return pack(">I",miss)+b"".join(ENTRY.pack(*v,len(w),w.encode(),cost) for v,(w,cost) in times.items())


def histogram(rows,targets):
    """Only purchased validation inputs. Count four-letter suffixes up to each stop."""
    freq=defaultdict(int)
    for target in targets:
        identity=tuple(range(6))
        if list(identity)==target:
            continue
        queue=[("",identity)]
        seen={identity}
        found=False
        for w,v in queue:
            if len(w)==6 or found:
                break
            for char in "0123":
                q=w+char
                if len(q)>=4:
                    freq[q[-4:]]+=1
                vec=tuple(rows[int(char)][s] for s in v)
                if vec not in seen:
                    seen.add(vec)
                    if vec==tuple(target):
                        found=True
                        break
                    queue.append((q,vec))
    return freq
