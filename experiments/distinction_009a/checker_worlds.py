"""Independent development allocation and prior replay, without the allocator or investigator."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import permutations, product

IMAGES = ("","0","1","00","01","10","11")
PROBES = ("","0","1","2","00","01","02","10","11","12","20","21","22","012","120","201")


def check(condition,message):
    if not condition:
        raise ValueError(message)


class Sampler:
    def __init__(self, seed, tag):
        self.key = bytes.fromhex(seed)+b"\x00"+tag.encode("ascii")+b"\x00"
        self.index = 0

    def index_in(self,length):
        while True:
            draw = int(sha256(self.key+self.index.to_bytes(8,"big")).hexdigest(),16)
            self.index += 1
            if draw < 2**256 - (2**256 % length):
                return draw % length


@lru_cache(None)
def universe(size):
    ans = []
    for number in range(size**(2*size)):
        flat = []
        for _ in range(2*size):
            number,digit = divmod(number,size)
            flat.insert(0,digit)
        if list(dict.fromkeys([0,*flat]))!=list(range(size)):
            continue
        rows = tuple(tuple(flat[i:i+2]) for i in range(0,2*size,2))
        reach = [{q,*row} for q,row in enumerate(rows)]
        for k in range(size):
            for r in reach:
                if k in r:
                    r.update(reach[k])
        if all(len(r)==size for r in reach):
            ans.append(rows)
    return ans


def advance(rows,letters,start=0):
    for char in letters:
        start = rows[start][int(char)]
    return start


def output(machine,word):
    rows,mask = machine
    return int(bool(mask & (1<<advance(rows,word))))


def expand(rows, images):
    return tuple(tuple(advance(rows,image,q) for image in images) for q in range(len(rows)))


def count_machine(arity,subset,modulus,mask):
    return tuple(tuple((q+bool(subset & (1<<letter)))%modulus for letter in range(arity))
                 for q in range(modulus)),mask


def sources(seed):
    result = []
    graphs = universe(3)
    for i in range(12):
        s = Sampler(seed,"source/"+str(i))
        result.append((graphs[s.index_in(len(graphs))],1<<s.index_in(3)))
    return result+[count_machine(2,2,2,2),count_machine(2,3,3,1)]


def targets(seed,block,source):
    s = Sampler(seed,"target/"+str(block))
    tasks = []
    for i in range(6):
        shared = i<4
        table = source[0] if shared else universe(3)[s.index_in(len(universe(3)))]
        special = IMAGES[3+(i if shared else s.index_in(4))]
        images = list(permutations(("0","1",special)))[s.index_in(6)]
        tasks.append(("related" if shared else "unrelated",(expand(table,images),7^(1<<s.index_in(3)))))
    tasks.append(("base_control",count_machine(3,1+s.index_in(7),2,2)))
    for i in reversed(range(1,7)):
        j = s.index_in(i+1)
        tasks[i],tasks[j] = tasks[j],tasks[i]
    return tasks


def bits(value,n):
    return bin(value)[2:].zfill(n) if n else ""


def residual_key(machine):
    # With <=4 states, testing all suffixes through length 3 separates all distinct right languages.
    rows,mask = machine
    alphabet = range(len(rows[0]))
    flags = [mask>>q&1 for q in range(len(rows))]
    sig = [(v,) for v in flags]
    for _ in range(len(rows)-1):
        sig = [(flags[q],*(sig[t] for t in row)) for q,row in enumerate(rows)]
    reps = [0]
    ids = {sig[0]:0}
    flat = []
    for q in reps:
        for b in alphabet:
            t = rows[q][b]
            if sig[t] not in ids:
                ids[sig[t]] = len(reps)
                reps.append(t)
            flat.append(ids[sig[t]])
    k = len(reps)
    return "10"+bits(k-1,2)+"".join(bits(t,(k-1).bit_length()) for t in flat)+bits(sum(flags[q]<<i for i,q in enumerate(reps)),k)


def posterior():
    buckets = defaultdict(Counter)
    graphs = universe(3)
    def add(machine,count):
        key = tuple(output(machine,w) for w in PROBES)
        buckets[key][residual_key(machine)] += count
    for graph in graphs:
        for extra in IMAGES[3:]:
            for p in permutations(("0","1",extra)):
                expanded = expand(graph,p)
                for mask in [6,5,3]:
                    add((expanded,mask),42)
    n = 72*len(graphs)
    for m in range(1,8):
        add(count_machine(3,m,2,2),n)
    picks = {key:sorted(scores,key=lambda k:(-scores[k],len(k),k))[0] for key,scores in buckets.items()}
    return picks,dict(graphs=len(graphs),buckets=len(picks),descriptions=n+7,
                      distinct_functions=sum(map(len,buckets.values())),local_steps=(n+7)*sum(map(len,PROBES)))
