"""Standalone finite-class monitor. All matrix columns are public counterfactuals."""
from collections import Counter
import json
import sys


def answer(profiles, live):
    if not live:
        return {"status": "outside_model"}
    first = live[0]
    for other in live[1:]:
        difference = int(profiles[first], 16) ^ int(profiles[other], 16)
        if difference:
            return {"status": "refused", "pair": [first, other],
                    "address": (difference & -difference).bit_length() - 1}
    return {"status": "certified", "profile": profiles[first]}


def run(public, policy, access, cap, purchase):
    if policy not in ("active", "coverage") or access not in public["orders"] or cap not in (1, 8):
        raise ValueError("invalid policy, authority or budget")
    live = list(range(len(public["names"])))
    epochs = []
    first_violation = None
    work = Counter(screen=0, filter=0, decisions=0)
    for t, rows in enumerate(public["readings"]):
        history = []
        used = set()
        for _ in range(cap):
            best, chosen = None, None
            for q in public["orders"][access]:
                if q in used or not live:
                    continue
                counts = Counter(rows[q][h] for h in live)
                work["screen"] += len(live)
                if len(counts) < 2:
                    continue
                if policy == "coverage":
                    chosen = q
                    break
                catch = len(live) - counts[rows[q][0]] if 0 in live else 0
                split = len(live)**2 - sum(n*n for n in counts.values())
                key = (catch, split, -len(public["words"][q]), -q)
                if best is None or key > best:
                    best, chosen = key, q
            if chosen is None:
                break
            q = chosen
            used.add(q)
            old = rows[q][0]
            value = purchase(t + 1, q)
            if type(value) is not int:
                raise ValueError("reading must be an integer")
            work["filter"] += len(live)
            live = [h for h in live if rows[q][h] == value]
            history.append({"q": q, "old": old, "read": value, "price": 3+len(public["words"][q]),
                            "live": live})
            if value != old and first_violation is None:
                first_violation = [t+1, q, old, value]
        flags = {public["changed"][t][h] for h in live}
        state = {(False,): "stable", (True,): "changed", (False, True): "undetermined",
                 (): "outside_model"}[tuple(sorted(flags))]
        result = {"history": history, "live": live, "first_violation": first_violation,
                  "law": state, "now": answer(public["profiles"][t], live)}
        requests = 2
        if t+1 < len(public["profiles"]):
            result["next"] = answer(public["profiles"][t+1], live)
            requests += 1
        work["decisions"] += requests*len(live)
        epochs.append(result)
    return {"epochs": epochs, "work": dict(work), "unrestricted_future": "refused"}


def main():
    setup = json.loads(input())
    if set(setup) != {"public", "policy", "access", "cap"}:
        raise ValueError("unexpected setup fields")
    def purchase(epoch, q):
        print(json.dumps({"ask": q, "epoch": epoch}), flush=True)
        reply = json.loads(input())
        if set(reply) != {"reading"}:
            raise ValueError("unexpected response fields")
        return reply["reading"]
    print(json.dumps({"submission": run(**setup, purchase=purchase)}), flush=True)


if __name__ == "__main__":
    main()
