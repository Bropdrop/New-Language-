"""Public interval arithmetic. No labels, receipts or optional learner imports."""
from math import isqrt


def certificate(n, h, p, *, common_minimum):
    if type(n) is not int or n not in (1, 8, 32) or type(h) is not int or not 1 <= h <= 512:
        raise ValueError("unsupported volume")
    if type(p) is not int or p not in (128, 8192) or type(common_minimum) is not bool:
        raise ValueError("unsupported contract")
    blocks = (h + 15) // 16
    tail = max(h - 32, 0)
    revisions = (tail + 15) // 16
    extra_min = 96_295 + n * (1024 + 10 * blocks + 16 * h + 17 * (blocks - 1))
    if common_minimum or tail == 0:
        low = high = -extra_min
        gross = 0
    else:
        s = p + 13
        gross = n * (2346 * tail + revisions * s)
        price_bound = 2346 + 282 + 141 * (isqrt(h - 1) + 1) + 2 * revisions * (p - 128)
        worst_excess = min(2346 * tail + 2 * revisions * s, price_bound)
        low = -n * worst_excess - extra_min - 80 * n * (blocks - 1)
        high = gross - extra_min
    return {"low":low, "high":high, "gross_ceiling":gross, "minimum_extra_cost":extra_min}


def decide(cert, price_only_adaptive, fee):
    if type(fee) is not int or fee < 0 or cert["low"] > cert["high"]:
        raise ValueError("invalid quote or interval")
    high = cert["high"]
    verdict = "no_buy" if high < 0 else "weak" if high == 0 else "open"
    adaptive = verdict == "open" and price_only_adaptive
    ceiling = max(0, -cert["low"] if adaptive else high)
    information = "no_pay" if ceiling < fee else "tie" if ceiling == fee else "open"
    return {"backend_verdict":verdict, "adaptive":adaptive, "information_ceiling":ceiling,
            "information_verdict":information}
