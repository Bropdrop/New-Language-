"""Independent scalar semantics, exhaustive grammar search and allocation replay."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations, product


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def scalar(z,t,a,b,c):
    if t==0:
        return 1-z
    if 1<=t<=3:
        return int(z and (a,b,c)[t-1])
    if 4<=t<=6:
        return int(z or (a,b,c)[t-4])
    if 7<=t<=9:
        return int(z!=(a,b,c)[t-7])
    raise ValueError("invalid primitive")


inputs = tuple((i%2,i//2%2,i//4) for i in range(8))


def run(body,z,xyz):
    for t in body:
        z = scalar(z,t,*xyz)
    return z


def truth(body):
    return tuple(run(body,a,(a,b,c)) for a,b,c in inputs)


def transducer(body):
    return tuple(run(body,z,xyz) for z in range(2) for xyz in inputs)


def as_id(bits):
    return sum(bit*(2**i) for i,bit in enumerate(bits))


def labels(t):
    return tuple(int(d) for d in format(t,"08b")[::-1])


@lru_cache(None)
def transitions(state,body):
    return tuple(run(body,z,xyz) for z,xyz in zip(state,inputs,strict=True))


def alphabet(lib):
    return tuple((t,) for t in range(10))+lib


@lru_cache(None)
def canonical(lib):
    vocab = alphabet(lib)
    start = truth(())
    paths = {start:()}
    layer = [start]
    while layer:
        following = []
        for state in layer:
            for i,body in enumerate(vocab):
                dest = transitions(state,body)
                if dest not in paths:
                    paths[dest] = paths[state]+(i,)
                    following.append(dest)
        layer = following
    return paths


@lru_cache(None)
def bounded(lib,budget=None):
    vocab = alphabet(lib)
    reached = set()
    tested = 0
    for length in range(4):
        for p in product(vocab,repeat=length):
            if budget is not None and tested>=budget:
                return reached,tested,False
            reached.add(truth(sum(p,())))
            tested += 1
    return reached,tested,True


def replay_allocation(private):
    paths = {as_id(k):v for k,v in canonical(()).items()}
    partition = {t:sha256(b"VCE-006A-split-"+str(t).encode()).digest()[0]%2 for t in range(256)}
    eligible = {}
    contexts = [()]+list(product(range(10),repeat=1))+list(product(range(10),repeat=2))
    for m,p in paths.items():
        if len(p) in {3,4}:
            related = set()
            for ctx in contexts:
                for cut in range(len(ctx)+1):
                    related.add(as_id(truth(ctx[:cut]+p+ctx[cut:])))
            pools = [[t for t in related if (2*partition[t]+int(len(paths[t])>3))==j] for j in range(4)]
            if all(len(pool)>=k for pool,k in zip(pools,(8,8,4,8))):
                eligible[m] = pools
    seed = bytes.fromhex(private["seed"])
    require(len(seed)==len(bytes.fromhex(private["salt"]))==32,"entropy width")
    def order(values,key,k):
        def score(t):
            return sha256(seed+(key+"\x00"+str(t)).encode("ascii")).hexdigest(),t
        return sorted(values,key=score)[:k]
    motifs = order(eligible,"motif",8)
    require(private["eligible"]==len(eligible),"eligible motif count")
    require(len(motifs)==len(private["episodes"])==8 and private["status"]=="allocated","allocation incomplete")
    for i,(m,ep) in enumerate(zip(motifs,private["episodes"])):
        e,h,te,th = eligible[m]
        hard = order(h,f"{i}/train/hard",8)
        easy = order(e,f"{i}/train/easy",8)
        test = order(th,f"{i}/test/hard",8)+order(te,f"{i}/test/easy",4)
        controls = order([t for t in partition if partition[t]==1 and t not in test],f"{i}/control",4)
        require(ep==dict(motif=m,source=hard[:4]+easy[:4]+hard[4:]+easy[4:],targets=test+controls),
                "allocation or partition changed")


def bits(n):
    return 4*n+2*len(bin(n+1)[2:])-1


def storage(lib):
    return 2+sum(3+4*len(p) for p in lib)


def validate_lib(lib):
    require(len(lib)<=2 and all(2<=len(p)<=5 for p in lib),"invalid library size")
    old = {transducer(p) for p in alphabet(())+((),)}
    for p in lib:
        key = transducer(p)
        require(key not in old,"ineffective or repeated definition")
        old.add(key)


def check_wave(ids,record):
    paths = canonical(())
    programs = [paths[labels(t)] for t in ids]
    fragments = {p[i:j] for p in programs for i in range(len(p)) for j in range(i+2,min(i+5,len(p))+1)}
    aliases = {transducer(p) for p in alphabet(())+((),)}
    by_function = {}
    for p in fragments:
        s = transducer(p)
        if s not in aliases:
            by_function[s] = min(p,by_function.get(s,p),key=lambda x:(len(x),x))
    options = sorted(by_function.values())
    def price(lib):
        @lru_cache(None)
        def shortest(p):
            if not p:
                return 0
            return 1+min([shortest(p[1:])]+[shortest(p[len(b):]) for b in lib if p[:len(b)]==b])
        return storage(lib)+sum(bits(shortest(p)) for p in programs)
    fits = [(price(lib),len(lib),lib) for k in range(3) for lib in combinations(options,k)]
    cost,_,lib = min(fits)
    validate_lib(lib)
    require(record==dict(source_programs=[list(p) for p in programs],library=[list(p) for p in lib],
                         training_bits=cost,restart_bits=price(()),search_edges=10*len(paths),
                         distinct_fragments=len(fragments),admissible_definitions=len(options),
                         libraries_scored=len(fits)),"source induction mismatch")
    return lib
