"""Induce oriented program equations from completed short concept-search traces."""
from itertools import product


def learn(rows):
    trace, first, rules = {}, {}, []
    work = {"steps":0,"index":0,"factor":0}
    for size in range(4):
        for chars in product("0123",repeat=size):
            word = "".join(chars)
            if word:
                row = rows[int(word[-1])]
                profile = tuple(row[s] for s in trace[word[:-1]])
                work["steps"] += len(row)
            else:
                profile = tuple(range(len(rows[0])))
            trace[word] = profile
            work["index"] += 1
            if profile not in first:
                first[profile] = word
                continue
            for lhs,_ in rules:
                work["factor"] += 1
                if lhs in word:
                    break
            else:
                rules.append([word,first[profile]])
    return {"trace":trace,"proposals":rules,"work":work}
