"""Exact version-space active learning. Construction takes a library and no target answers."""
from itertools import combinations

from experiments.distinction_006b.grid_learner import search

STRATEGIES = ("fixed", "balance", "joint", "joint_stop")
FIXED = (0, 3, 5, 6, 9, 10, 12, 15)
MASKS = sorted(range(1, 16, 2), key=lambda mask: (mask.bit_count(), mask))
SIMPLE = {0, 0xaaaa, 0x5555, 0xffff}


class Hypotheses:
    def __init__(self, library):
        if len(library)>2 or any(not 2<=len(body)<=5 or any(type(t) is not int or not 0<=t<10 for t in body)
                                 for body in library):
            raise ValueError("invalid primitive dictionary")
        programs, self.grammar_edges = search(library, 3)
        self.tables = sorted(programs, key=lambda t: (len(programs[t]), programs[t]))
        self.programs = [programs[t] for t in self.tables]
        self.all = (1<<len(self.tables))-1
        self.columns = [sum(((t>>q)&1)<<i for i,t in enumerate(self.tables)) for q in range(16)]

    def filter(self, subset, q, label):
        ones = subset & self.columns[q]
        return ones if label else subset ^ ones

    def first(self, subset):
        return (subset & -subset).bit_length()-1

    def impossible(self, facts):
        remaining = self.all
        for q,label in facts:
            remaining = self.filter(remaining, q, label)
        return remaining == 0

    def core(self, facts):
        core = list(facts)
        for fact in facts:
            trial = [x for x in core if x!=fact]
            if self.impossible(trial):
                core = trial
        return core


def measurement(facts):
    conflicts = [(a,b) for (a,u),(b,v) in combinations(sorted(facts),2) if u!=v]
    def collision(mask):
        return next(([a,b] for a,b in conflicts if ((a^b)&mask)==0),None)
    mask = next(m for m in MASKS if collision(m) is None)
    return dict(mask=mask,witness=collision(1),
                deletions=[[j,collision(mask^(1<<j))] for j in range(1,4) if mask&(1<<j)])


def compile_tree(space, strategy):
    if strategy not in STRATEGIES:
        raise ValueError("unknown query policy")
    work = dict(nodes=0, leaves=0, candidate_queries_scored=0, grammar_edges=space.grammar_edges,
                language_size=len(space.tables))
    def grow(facts, remaining):
        work["nodes"] += 1
        rep = measurement(facts)
        count = remaining.bit_count()
        node = dict(representation=rep, candidates=count)
        used = {q for q,_ in facts}
        available = [q for q in range(16) if q not in used]
        first = space.first(remaining) if count else None
        decided = count==0 or (count==1 and (rep["witness"] is not None or space.tables[first] in SIMPLE))
        if len(facts)==8 or (strategy=="joint_stop" and decided):
            work["leaves"] += 1
            if not count:
                node.update(status="excluded",core=space.core(facts),program=None)
            else:
                target = space.tables[first]
                node.update(status="conditional_singleton" if count==1 else "ambiguous",
                            program=space.programs[first],unrestricted_alternative=target^(1<<available[0]))
                if count>1:
                    second = space.first(remaining^(1<<first))
                    delta = target^space.tables[second]
                    node["challenger"] = [space.programs[second],(delta & -delta).bit_length()-1]
            return node
        if strategy=="fixed":
            ask = FIXED[len(facts)]
        else:
            previous = {q&rep["mask"]:label for q,label in facts}
            def utility(q):
                ones = (remaining & space.columns[q]).bit_count()
                zeros = count-ones
                old = previous.get(q&rep["mask"])
                conflict = (ones if old==0 else zeros if old==1 else 0)
                return 2*zeros*ones + (count*conflict if strategy!="balance" else 0)
            work["candidate_queries_scored"] += len(available)
            ask = max(available,key=utility)
        node["ask"] = ask
        node["answers"] = [grow(facts+((ask,y),),space.filter(remaining,ask,y)) for y in (0,1)]
        return node
    root = grow((),space.all)
    return dict(strategy=strategy,work=work,root=root)
