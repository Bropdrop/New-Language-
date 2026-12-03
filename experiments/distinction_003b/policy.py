"""Trusted investigator process. Its only label input is the reply pipe."""
from collections import defaultdict
from hashlib import sha256
import json
import resource
import sys

from baseline import Limit, solve, supports
from measure import motif, representation
from settings import ADDRESS_BYTES, CPU_SECONDS, LIMITS


class Meter(dict):
    def charge(self, name, amount=1):
        if self[name] + amount > LIMITS[name]:
            raise Limit(name)
        self[name] += amount


def residual(vector, basis, meter):
    """Fraction-free echelon reduction. Scaling a row preserves its span."""
    v = list(vector)
    meter.charge("rank_cells", len(v))
    for pivot, row in sorted(basis.items()):
        if v[pivot]:
            meter.charge("rank_cells", len(v))
            v = [row[pivot]*a - v[pivot]*b for a, b in zip(v, row)]
    return v


class Planner:
    def __init__(self, arm, n, seed, meter):
        self.arm, self.n, self.m = arm, n, meter
        def priority(s):
            meter.charge("priority_hashes")
            return sha256(f"003B/{seed}/{s}".encode()).digest(), s
        self.order = sorted((format(i, f"0{n}b") for i in range(1 << n)), key=priority)
        self.orbits, self.signatures, self.profiles = {}, {}, {}
        self.groups = defaultdict(list)
        self.reps = {}
        self.obs, self.used = {}, set()
        self.witness = None
        self.trace = []
        self.edges = []
        self.tried = set()
        self.bases = {4: {}, 5: {}}
        if arm != "random":
            for s in self.order:
                o = self.orbit(s)
                self.reps.setdefault(o, s)
                self.groups[self.sig(s)].append(s)
        if arm == "contrast":
            buckets = defaultdict(list)
            for s in self.reps.values():
                buckets[self.sig(s)].append(s)
            for s in self.reps.values():
                for t in buckets[self.sig(s)]:
                    if s < t:  # unique unordered edge, orientation resolved at selection
                        meter.charge("edge_tests")
                        vectors = {}
                        for width in (4, 5):
                            a, b = self.profile(s, width), self.profile(t, width)
                            meter.charge("contrast_coordinates", len(a))
                            vectors[width] = tuple(x-y for x, y in zip(a, b))
                        self.edges.append((s, t, vectors))
        self.priority = {s: i for i, s in enumerate(self.order)}

    def orbit(self, s):
        if s not in self.orbits:
            self.m.charge("orbit_rotations", self.n)
            self.orbits[s] = min(s[j:]+s[:j] for j in range(self.n))
        return self.orbits[s]

    def sig(self, s):
        key = self.orbit(s)
        if key not in self.signatures:
            self.m.charge("signature_states")
            self.signatures[key] = representation(s)
        return self.signatures[key]

    def profile(self, s, width):
        key = (s, width)
        if key not in self.profiles:
            values = []
            for p in supports(width):
                self.m.charge("profile_literal_visits", self.n*p.count("1"))
                values.append(motif(s, p))
            self.profiles[key] = values
        return self.profiles[key]

    def record(self, s, y):
        if self.witness is None:
            sig = self.sig(s)
            for t, old in self.obs.items():
                self.m.charge("witness_tests")
                if self.sig(t) == sig and old != y:
                    self.witness = [[t, old], [s, y]]
                    break
        self.obs[s] = y
        self.used.add(self.orbit(s))

    def available(self, s):
        if self.arm in ("global", "contrast"):
            return self.orbit(s) not in self.used
        return s not in self.obs

    def fill(self):
        return next(s for s in self.order if self.available(s))

    def partner(self, s):
        for t in self.groups[self.sig(s)]:
            self.m.charge("partner_tests")
            if self.available(t) and self.orbit(t) != self.orbit(s):
                return t

    def paired(self):
        for s in self.obs:
            t = self.partner(s)
            if t is not None:
                return [t]
        for s in self.order:
            if self.available(s) and self.partner(s) is not None:
                return [s]
        return [self.fill()]

    def informative(self):
        # Both global policies always choose the earliest representative of a new orbit.
        positions = {s: i for i, s in enumerate(self.obs)}
        for width in (4, 5):
            basis = self.bases[width]
            options = []
            for s, t, vectors in self.edges:
                self.m.charge("edge_tests")
                v = vectors[width]
                if not any(v):
                    continue
                if s in positions and t in positions:
                    edge = (width, s, t)
                    if edge not in self.tried:
                        self.tried.add(edge)
                        row = residual(v, basis, self.m)
                        if any(row):
                            basis[next(i for i, x in enumerate(row) if x)] = row
            for s, t, vectors in self.edges:
                self.m.charge("edge_tests")
                v = vectors[width]
                if not any(v):
                    continue
                missing = sorted((x for x in (s, t) if x not in positions), key=self.priority.get)
                if not missing or len(positions)+len(missing) > 32:
                    continue
                anchor = min((positions[x] for x in (s, t) if x in positions), default=32)
                fresh_direction = any(residual(v, basis, self.m))
                key = (not fresh_direction, len(missing), anchor, [self.priority[x] for x in missing])
                options.append((key, missing, [s, t], v, fresh_direction))
            if options:
                _, batch, pair, v, fresh = min(options)
                self.trace.append(dict(after=len(positions), span=width, pair=pair, contrast=v,
                                       rank_before=len(basis), independent=fresh, request=batch))
                return batch
        return self.paired()

    def next_batch(self):
        if len(self.obs) < 16:
            return [next(s for s in self.order if self.orbit(s) not in self.used)]
        if self.witness or self.arm == "random":
            return [self.fill()]
        return self.informative() if self.arm == "contrast" else self.paired()


def fit(planner, attempts):
    old = ["n", "W", *[f"C{i}" for i in range(1, 7)], "T111", "f2"]
    design = []
    for s in planner.obs:
        sig = planner.sig(s)
        design.append([planner.n, sig[0], *[sig[0]-d//2 for d in sig[1:7]], *sig[-2:]])
    patterns = []
    for span in (0, 4, 5):
        new = supports(span) if span else []
        for row, s in zip(design, planner.obs):
            for pattern in new:
                planner.m.charge("candidate_literal_visits", planner.n*pattern.count("1"))
                row.append(motif(s, pattern))
        patterns.extend(new)
        status, weights = solve(design, list(planner.obs.values()), planner.m)
        attempts.append(dict(span=span, columns=len(design[0]), status=status))
        if weights is not None:
            pred = [[k, s] for k, s in zip(weights, old) if k]
            g = [[k, s] for k, s in zip(weights[len(old):], patterns) if k]
            return {"submit": dict(feature=g, prediction=pred+([[1, "g"]] if g else []),
                                   witness=planner.witness)}
    return {"stop": "no_fit"}


def request(msg):
    print(json.dumps(msg, separators=(",", ":")), flush=True)
    return json.loads(input())


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_BYTES, ADDRESS_BYTES))
    meter = Meter.fromkeys(LIMITS, 0)
    attempts = []
    plan = None
    exhausted = None
    try:
        arm, n, seed = sys.argv[1:]
        plan = Planner(arm, int(n), seed, meter)
        while len(plan.obs) < 32:
            for s in plan.next_batch():
                reply = request({"observe": s})
                if set(reply) != {"population"}:
                    raise ValueError("observation rejected")
                plan.record(s, reply["population"])
                if plan.witness:  # cancel a queued endpoint if the first disclosed a witness
                    break
        decision = fit(plan, attempts)
    except Limit as exc:
        exhausted = str(exc)
        decision = {"stop": "resource_exhausted"}
    reply = request(decision)
    if "frozen_sha256" not in reply:
        raise ValueError("missing terminal receipt")
    print(json.dumps(dict(work=meter, attempts=attempts, contrasts=plan.trace if plan else [],
                          exhausted=exhausted, rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),
          file=sys.stderr)


if __name__ == "__main__":
    main()
