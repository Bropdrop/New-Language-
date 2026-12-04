"""Online choice of query memory from completed, independently certifiable tasks."""
from experiments.distinction_007b.learner import decode


def compile_prices(tables, trees):
    prices = {}
    for table in tables:
        row = []
        for tree in trees:
            node = decode(tree)
            steps = 0
            while node is not None:
                q, no, yes = node
                node = yes if table & (1 << q) else no
                steps += 1
            row.append(steps)
        prices[table] = tuple(row)
    return prices


class Governor:
    """The next action depends only on prior completions and public query costs."""

    def __init__(self, prices, *, hurdle=6, relabel=False):
        self.prices = prices
        self.hurdle = hurdle
        self.relabel = relabel
        self.active = 8
        self.costs = [0] * 9
        self.completed = 0
        self.pending = False

    def choose(self):
        if self.pending:
            raise ValueError("awaiting a certified result")
        if self.completed and self.completed % 16 == 0:
            winner = min(range(9), key=self.costs.__getitem__)
            if self.costs[self.active] - self.costs[winner] >= self.hurdle:
                self.active = winner
            self.costs = [0] * 9
        self.pending = True
        if self.relabel and self.active < 8:
            return self.active ^ 1
        return self.active

    def finish(self, certificate):
        if not self.pending:
            raise ValueError("no pending action")
        if certificate.get("status") != "exact_given_monotonicity":
            raise ValueError("source of feedback must be a certified task")
        row = self.prices[certificate["table"]]
        for j, price in enumerate(row):
            self.costs[j] += price
        self.completed += 1
        self.pending = False
