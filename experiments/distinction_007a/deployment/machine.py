"""Counterexample-driven exact synthesis with an optional distribution-free release gate."""
from functools import lru_cache

from experiments.distinction_006b.grid_learner import LANES, apply, dictionary
from ..learner import measurement

FULL = 65535


def price(path):
    return 1+6*len(path)+2*(len(path)+1).bit_length()-1


def run_expression(expr,tokens):
    if expr[0]=="p":
        state = LANES[0]
        for i in expr[1:]:
            state = apply(state,tokens[i])
        return state
    _,lane,low,high = expr
    return (run_expression(low,tokens)&~LANES[lane]) | (run_expression(high,tokens)&LANES[lane])


def synthesize(space,known,positive):
    counts = dict(states=0,flat_intersections=0,splits=0)
    @lru_cache(None)
    def solve(mask):
        counts["states"] += 1
        surviving = space.all
        for q in range(16):
            if mask&(1<<q):
                counts["flat_intersections"] += 1
                surviving = space.filter(surviving,q,(positive>>q)&1)
                if not surviving:
                    break
        best = None
        if surviving:
            i = space.first(surviving)
            path = space.programs[i]
            best = price(path),("p",*path),space.tables[i]
            if best[0]<=7:  # A split and two cheapest leaves cost at least seven bits.
                return best
        for lane,column in enumerate(LANES):
            high,low = column&mask,mask&~column
            if not low or not high:
                continue
            counts["splits"] += 1
            a,left,lvalue = solve(low)
            b,right,rvalue = solve(high)
            cost = 3+a+b
            if best is None or cost<best[0]:
                best = cost,("if",lane,left,right),(lvalue&~column)|(rvalue&column)
        if best is None:
            raise AssertionError("a fully split binary input must admit a leaf")
        return best
    cost,program,table = solve(known)
    return dict(bits=cost,program=program,table=table),counts


class Machine:
    def __init__(self,space,joint_tree,lib,budget=16):
        if type(budget) is not int or not 8<=budget<=16:
            raise ValueError("query budget must be 8 through 16")
        self.budget = budget
        self.space = space
        self.tokens = dictionary(lib)
        self.node = joint_tree["root"]
        self.surviving = space.all
        self.known = self.positive = 0
        self.facts = []
        self.pending = None
        self.fit = None
        self.revisions = []
        self.work = dict(states=0,flat_intersections=0,splits=0,query_scores=0)

    def ask(self):
        if self.pending is not None or len(self.facts)>=self.budget:
            raise ValueError("no query may be issued now")
        if len(self.facts)<8:
            q = self.node["ask"]
        else:
            def disagreements(q):
                self.work["query_scores"] += 1
                opposite = 1-((self.fit["table"]>>q)&1)
                return self.space.filter(self.surviving,q,opposite).bit_count()
            q = max((i for i in range(16) if not self.known&(1<<i)),key=disagreements)
        self.pending = q
        return q

    def observe(self,q,bit):
        if type(q) is not int or self.pending!=q or type(bit) is not int or bit not in (0,1):
            raise ValueError("expected one binary reply to the pending query")
        self.pending = None
        self.facts.append((q,bit))
        self.known |= 1<<q
        self.positive |= bit<<q
        self.surviving = self.space.filter(self.surviving,q,bit)
        if len(self.facts)<=8:
            self.node = self.node["answers"][bit]
        if len(self.facts)==8 or (self.fit is not None and ((self.fit["table"]>>q)&1)!=bit):
            self.fit,cost = synthesize(self.space,self.known,self.positive)
            self.revisions.append(dict(after=len(self.facts),**self.fit))
            for field,count in cost.items():
                self.work[field] += count

    def result(self):
        if self.fit is None:
            raise ValueError("need eight observations before proposing a program")
        actual = run_expression(self.fit["program"],self.tokens)
        if actual & self.known != self.positive:
            raise ValueError("predictor contradicted by observations")
        full = self.known==FULL
        unasked = FULL^self.known
        return dict(status="verified" if full else "provisional",program=self.fit["program"],
                    bits=self.fit["bits"],representation=measurement(self.facts),
                    unrestricted_alternative=None if full else actual^(unasked & -unasked))

    def certified_program(self):
        result = self.result()
        if result["status"]!="verified":
            raise ValueError("unconditional release requires all sixteen observations")
        return result["program"]
