"""Online threshold fitting and a charged bridge back to a causal eager comparator."""
from collections import deque
from math import isqrt
from experiments.distinction_007b.learner import decode


def service_sheet(programs, trees):
    fees = {}
    for table, program in programs.items():
        prices = []
        for tree in trees:
            node, price = decode(tree), 0
            while node is not None:
                q, no, yes = node
                label = 0
                price += 150
                for term in program.terms:
                    price += 1
                    if term & q == term:
                        label = 1
                        break
                node = yes if label else no
            prices.append(price)
        fees[table] = tuple(prices)
    return fees


def fit(examples):
    candidates = {1, *(gap + 1 for gap, _ in examples)}
    def risk(h):
        return sum(delta for gap, delta in examples if gap >= h), h

    return min(candidates, key=risk)


class Adaptive:
    def __init__(self, lengths, fees, variant="adaptive"):
        if variant not in ("adaptive", "unguarded", "masked"):
            raise ValueError("unknown threshold policy")
        self.variant = variant
        self.lengths, self.fees = lengths, fees
        self.active = self.eager = self.proposal = 8
        self.n = self.debt = 0
        self.totals = [0] * 9
        self.history = [deque(maxlen=8), deque(maxlen=8)]
        self.last_winner = None
        self.opportunity = None
        self.pending = None
        self.latched = False
        self.block = [1, 0, 8, 8, 0, 8]

    def _new_block(self):
        winner = min(range(9), key=self.totals.__getitem__)
        group = int(winner == self.last_winner)
        self.last_winner = winner
        gap = self.totals[self.active] - self.totals[winner]
        hurdle = fit(self.history[group])
        self.proposal = winner if gap >= hurdle else self.active
        if self.totals[self.eager] > self.totals[winner]:
            self.eager = winner
        self.block = [hurdle, gap, self.active, winner, group, self.proposal]
        self.opportunity = [group, gap, self.active, winner, 141] if gap > 0 else None
        self.totals = [0] * 9
        self.latched = False

    def choose(self):
        if self.pending is not None or self.n >= 512:
            raise ValueError("action unavailable")
        old_eager = self.eager
        if self.n and self.n % 16 == 0:
            self._new_block()
        potential = self.debt + 141 * (self.active != old_eager)
        if (self.variant != "unguarded" and self.proposal != self.eager
                and potential > 141 * (isqrt(self.n) + 1)):
            self.latched = True
        chosen = self.eager if self.latched else self.proposal
        self.pending = (chosen, old_eager)
        return chosen

    def finish(self, certificate):
        if self.pending is None or certificate.get("status") != "exact_given_monotonicity":
            raise ValueError("completed certified action required")
        table = certificate["table"]
        fees = self.fees[table]
        chosen, old_eager = self.pending
        self.debt += fees[chosen] - fees[self.eager]
        self.debt += 141 * (int(chosen != self.active) - int(self.eager != old_eager))
        self.active = chosen
        for i, depth in enumerate(self.lengths[table]):
            self.totals[i] += depth
        self.n += 1
        if self.opportunity:
            group, gap, old, winner, _ = self.opportunity
            self.opportunity[4] += fees[winner] - fees[old]
            if self.n % 16 == 0:
                delta = 0 if self.variant == "masked" else self.opportunity[4]
                self.history[group].append((gap, delta))
        self.pending = None
