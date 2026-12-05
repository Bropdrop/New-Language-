"""Limited-view estimators. No instrument, cache, file, cohort or evaluator dependency."""
from collections import defaultdict
from fractions import Fraction


def bucket(pair):
    left, right = pair
    return f"{len(set(left))}/{len(right)}/{int(left[0] < '2')}"


def prior(samples):
    totals = defaultdict(int)
    sizes = defaultdict(int)
    for panel in samples:
        for pair, count in zip(panel["rules"], panel["labels"], strict=True):
            for key in (bucket(pair), "*"):
                totals[key] += count
                sizes[key] += 1
    return {k: [totals[k], sizes[k]] for k in sorted(totals)}


def estimate(rules, observed, model):
    j = model["weight"]
    table = model["table"]
    out = []
    for pair, m in zip(rules, observed, strict=True):
        total, size = table.get(bucket(pair), table.get("*", (0, 1)))
        mean = 100 * total // size
        out.append(((4 - j) * 400 * m + j * mean) // 4)
    return out


def fit(panels, shuffled):
    samples = []
    for p in panels:
        labels = p["labels"]
        if shuffled:
            labels = labels[1:] + labels[:1]
        samples.append(dict(rules=p["rules"], probe=p["probe"], labels=labels))
    losses = [Fraction(0) for _ in range(5)]
    for i, held in enumerate(samples):
        table = prior(samples[:i] + samples[i + 1:])
        for j in range(5):
            forecast = estimate(held["rules"], held["probe"], dict(weight=j, table=table))
            errors = sum(abs(a - 100*b) for a, b in zip(forecast, held["labels"], strict=True))
            losses[j] += Fraction(errors, max(1, len(forecast)))
    weight = min(range(5), key=losses.__getitem__)
    return dict(weight=weight, table=prior(samples),
                cv_mean_absolute_centihits=[str(v/len(samples)) for v in losses])
