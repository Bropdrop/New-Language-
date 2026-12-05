"""Build public counterfactuals and label-free coverage schedules before monitoring."""
from itertools import product
from .wire import HERE, ORIG, digest, encode, read, require, save


def baseline():
    prior = HERE.parent / "distinction_011d/evidence"
    model = read(prior, "model.json")
    records = read(prior, "sessions3.json")
    (session, _) ,= (r for r in records if r[0][:4] == [6, "bridge", "open", False])
    receipt = session[-1]
    ids = int(receipt["live"], 16)
    joint = [w for i, w in enumerate(model["worlds"]) if ids >> i & 1]
    observations = [[model["probes"][q]["stream"], value, price] for q, value, price in receipt["path"]]
    require(joint == [[218, 6], [290, 6]] and observations == [[[0],0,4],[[1],1,4],[[2,3,3],1,6]],
            "unexpected inherited calibration")
    return {"joint": joint, "observations": observations, "receipt_hash": digest(encode(receipt))}


def names():
    return [[0, "stable", -1]] + [[start, duration, effect] for start in (1, 2)
            for duration in ("persistent", "pulse") for effect in range(9)]


def response(effect, word):
    edges = ((1,0), (2,1), (3,2), (0,3))
    value = int(effect == 8)
    for j, x in enumerate(word):
        flip = x == effect or (4 <= effect < 8 and j > 0 and (word[j-1], x) == edges[effect-4])
        value += (x in (1,2)) ^ flip
    return value


def order(words, ids):
    def tokens(w):
        return {(x,) for x in w} | set(zip(w, w[1:]))
    covered, ordered, work = set(), [], 0
    while ids:
        work += len(ids)
        q = min(ids, key=lambda q: (-len(tokens(words[q]) - covered), len(words[q]), q))
        covered.update(tokens(words[q]))
        ordered.append(q)
        ids.remove(q)
    return ordered, work


def freeze(folder):
    words = [w for length in (1,2,3) for w in product(range(4), repeat=length)]
    targets = list(product(range(4), repeat=4))
    schedules = names()
    public = dict(words=words, names=schedules, readings=[], profiles=[], changed=[], orders={},
                  prior=baseline())
    work = {"model_symbols": 0, "coverage_candidates": 0}
    for t in (1,2,3):
        modes = [effect if t == start or (t > start and duration == "persistent") else -1
                 for start, duration, effect in schedules]
        public["changed"].append([effect != -1 for effect in modes])
        public["readings"].append([[response(effect, w) for effect in modes] for w in words])
        public["profiles"].append([format(sum(1 << i for i,w in enumerate(targets)
                                              if response(effect,w) <= 2), "064x") for effect in modes])
        work["model_symbols"] += len(modes)*(sum(map(len, words))+4*len(targets))
    for access in ("open","ordered"):
        ids = [q for q,w in enumerate(words) if access == "open" or tuple(sorted(w)) == w]
        public["orders"][access], billed = order(words, ids)
        work["coverage_candidates"] += billed
    save(folder, "public.json", public)
    sources = ["PROTOCOL.md","monitor.py","instrument.py","design.py","run.py","wire.py",
               "CUSTODY.md","score.py"]
    save(folder, "freeze.json", {"public": digest(encode(public)), "work": work,
                                 "files": {s: digest((HERE/s).read_bytes()) for s in sources}})
    return public


if __name__ == "__main__":
    freeze(ORIG)
