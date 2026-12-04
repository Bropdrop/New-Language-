"""Development allocator and oracle. Never imported by the observation-only investigator."""
from hashlib import sha256
from itertools import combinations, permutations


def matchings():
    return [tuple(zip(opens, closes)) for opens in combinations(range(4),2)
            for closes in permutations(i for i in range(4) if i not in opens)]


def target_word(task, word):
    if task == "empty":
        return int(word=="")
    if task == "even":
        return int(len(word)%2==0)
    if task == "nested":
        stack = []
        for c in map(int,word):
            if c < 2:
                stack.append(c+2)
            elif not stack or stack.pop()!=c:
                return 0
        return int(not stack)
    m = dict(task)
    half = len(word)//2
    return int(len(word)%2==0 and all(m.get(int(word[i]))==int(word[-i-1]) for i in range(half)))


class Draw:
    def __init__(self, seed, tag):
        self.prefix = bytes.fromhex(seed)+tag.encode()+b"/"
        self.index = 0

    def rand(self, n):
        while True:
            raw = sha256(self.prefix+str(self.index).encode()).digest()
            self.index += 1
            value = int.from_bytes(raw,"big")
            if value < 2**256-(2**256%n):
                return value % n

    def sample(self, n):
        items = list(range(n))
        for i in range(n-1,0,-1):
            j = self.rand(i+1)
            items[i],items[j] = items[j],items[i]
        return items


def allocate(seed):
    worlds = matchings()
    tasks = []
    for block, matching in enumerate(worlds):
        local = []
        for family in ("streets","switches"):
            for slot in range(4):
                draw = Draw(seed,f"{block}/{family}/{slot}")
                if family=="streets":
                    n = 16
                    edges = []
                    for i in range(n):
                        for j in (i+1 if i%4<3 else -1,i+4 if i<12 else -1):
                            if j>=0 and draw.rand(4)!=0:
                                edges.append([draw.rand(4),i,j])
                else:
                    n = 13
                    edges = []
                    for a in range(4):
                        starts,ends = draw.sample(n),draw.sample(n)
                        edges.extend([a,i,j] for i,j in zip(starts[:6],ends[:6]))
                kind = ("related","related","fresh","control")[slot]
                pairs = worlds[draw.rand(12)] if kind=="fresh" else matching
                readout = "identity" if kind=="control" else ("direct","transpose","twice","common_end","common_start")[draw.rand(5)]
                local.append((family,kind,dict(n=n,edges=sorted(edges)),pairs,readout))
        tasks.extend((block,*local[k]) for k in Draw(seed,f"shuffle/{block}").sample(8))
    return tasks


def probes(graph):
    edge = {(i,j) for _,i,j in graph["edges"]}
    two = sorted({(i,j) for i,k in edge for u,j in edge if k==u and i!=j})
    n = graph["n"]
    candidates = [(0,0),*two[:2],*((j,i) for i,j in two[:2]),*two,
                  *((i,j) for i in range(n) for j in range(n) if i!=j)]
    return list(dict.fromkeys(candidates))[:6]


def hidden_relation(graph, matching):
    n = graph["n"]
    ins = [[[] for _ in range(n)] for _ in range(4)]
    outs = [[[] for _ in range(n)] for _ in range(4)]
    for a,i,j in graph["edges"]:
        ins[a][j].append(i)
        outs[a][i].append(j)
    queue = [(i,i) for i in range(n)]
    seen = set(queue)
    for u,v in queue:
        for a,b in matching:
            for i in ins[a][u]:
                for j in outs[b][v]:
                    if (i,j) not in seen:
                        seen.add((i,j))
                        queue.append((i,j))
    return seen


def render(graph, matching, name, relation=None):
    n = graph["n"]
    if name == "identity":
        return tuple(1<<i for i in range(n))
    r = hidden_relation(graph,matching) if relation is None else relation
    t = {(j,i) for i,j in r}
    if name in ("direct","transpose"):
        out = r if name=="direct" else t
    else:
        left,right = {"twice":(r,r),"common_end":(r,t),"common_start":(t,r)}[name]
        out = {(i,j) for i,k in left for u,j in right if u==k}
    return tuple(sum(1<<j for x,j in out if x==i) for i in range(n))

