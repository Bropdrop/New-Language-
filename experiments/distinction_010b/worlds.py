"""Private development allocation and direct outcome service."""
from hashlib import sha256
from itertools import permutations,product

FAMILIES=("nest","balance","packet")
CONTROLS=("constant","empty","literal","parity")
PERMS=["".join(p) for p in permutations("0123")]


def allocate(seed):
    def digest(tag):
        return sha256(bytes.fromhex(seed)+tag.encode()).digest()
    def draw(tag):
        i=0
        while True:
            x=int.from_bytes(digest(f"perm/{tag}/{i}"),"big")
            if x<(1<<256)//24*24:
                return PERMS[x%24]
            i+=1
    pool=[(k,draw(str(4*j+i))) for j,k in enumerate(FAMILIES) for i in range(4)]
    return [pool[i] for i in sorted(range(12),key=lambda i:digest(f"order/{i}"))]+[(k,"0123") for k in CONTROLS]


def outcome(kind,perm,s):
    a,b,c,d=perm
    if kind=="nest":
        stack=[]
        for x in s:
            if x in (a,c):
                stack.append(b if x==a else d)
            elif not stack or stack.pop()!=x:
                return 0
        return int(not stack)
    if kind=="balance":
        return int(all(x in (a,b) for x in s) and s.count(a)==s.count(b))
    if kind=="packet":
        return int(bool(s) and len(s)%2==0 and s==(a+b)*(len(s)//2))
    if kind=="constant":
        return 1
    if kind=="empty":
        return int(not s)
    if kind=="literal":
        return int(s=="0")
    if kind=="parity":
        return int(len(s)%2==0)
    raise ValueError(kind)


def words(start,stop):
    for n in range(start,stop+1):
        yield from ("".join(p) for p in product("0123",repeat=n))


def circuits():
    # Each entry is an ordered concatenation of two earlier nodes (or a terminal).
    for perm in PERMS:
        for shape in range(4):
            nodes=list(perm)
            def cat(x,y):
                nodes.append([x,y])
                return len(nodes)-1
            def power(x,k):
                for _ in range(k):
                    x=cat(x,x)
                return x
            if shape==0:
                root=power(cat(0,1),3)
            elif shape==1:
                root=cat(power(0,3),power(1,3))
            elif shape==2:
                root=cat(power(cat(0,2),2),power(cat(3,1),2))
            else:
                root=cat(cat(power(0,2),power(2,2)),cat(power(3,2),power(1,2)))
            assert root==len(nodes)-1
            yield nodes


def expand(nodes):
    vals=[]
    for node in nodes:
        vals.append(node if isinstance(node,str) else vals[node[0]]+vals[node[1]])
    return vals[-1]
