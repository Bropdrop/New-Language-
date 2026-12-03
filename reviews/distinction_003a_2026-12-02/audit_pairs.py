"""Post-unsealing diagnostic of archived 003A queries; imports no project code.

Enumerate lengths 1-13, independently recompute R2 and the exposed four-input
targets, and inspect the actual query pairs. This is reviewer evidence, not a
new investigator trial or a revision to any 003A score.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "experiments/distinction_003a/evidence"
F2 = ((2, "1000"), (-4, "11000"), (2, "11?00"),
      (-1, "1?00"), (2, "1?000"))


def motif(text, pattern):
    return sum(all(bit == "?" or text[(i + j) % len(text)] == bit
                   for j, bit in enumerate(pattern)) for i in range(len(text)))


def measure(text):
    n = len(text)
    r2 = (text.count("1"),
          *(sum(text[i] != text[(i + d) % n] for i in range(n))
            for d in range(1, n // 2 + 1)),
          motif(text, "111"), sum(k * motif(text, s) for k, s in F2))
    histograms = []
    for width in (4, 5):
        histogram = [0] * (1 << width)
        for i in range(n):
            index = sum((text[(i + j) % n] == "1") << j for j in range(width))
            histogram[index] += 1
        if sum(histogram) != n:
            raise AssertionError("window count")
        histograms.append(tuple(histogram))
    # A separate prefix projection of the five-cell census must reproduce
    # the direct wildcard matching used in R2, including coincident offsets.
    for _, pattern in (*F2, (1, "111")):
        projected = sum(count for word, count in enumerate(histograms[1])
                        if all(bit == "?" or (word >> j) & 1 == int(bit)
                               for j, bit in enumerate(pattern)))
        if projected != motif(text, pattern):
            raise AssertionError("independent motif projection")
    return r2, *histograms


def population(histogram, table):
    return sum(count * ((table >> word) & 1) for word, count in enumerate(histogram))


def choose2(n):
    return n * (n - 1) // 2


def orbit(text):
    return min(text[i:] + text[:i] for i in range(len(text)))


def unlike_pairs(counts):
    return choose2(sum(counts)) - sum(choose2(count) for count in counts)


def rank(vectors):
    basis = {}
    for vector in sorted(vectors):
        row = list(map(Fraction, vector))
        for pivot in sorted(basis):
            scale = row[pivot]
            row = [a - scale * b for a, b in zip(row, basis[pivot])]
        first = next((i for i, value in enumerate(row) if value), None)
        if first is not None:
            scale = row[first]
            basis[first] = [value / scale for value in row]
    return len(basis)


def audit():
    records = [json.loads(line) for line in (EVIDENCE / "frozen.jsonl").read_text().splitlines()]
    worlds = json.loads((EVIDENCE / "worlds.json").read_text())
    tables = {name: world["table"] for name, world in worlds.items() if world["kind"] == "table4"}
    for i in range(4):
        table = int.from_bytes(sha256(f"DISTINCTION-003A/pilot/v1/{i}".encode()).digest()[:2], "big")
        if tables["draw-" + str(i)] != table:
            raise AssertionError("published allocation")
    first = dict.fromkeys(tables)
    domains = []
    for n in range(1, 14):
        buckets = defaultdict(list)
        history = {name: {} for name in tables if first[name] is None}
        for value in range(1 << n):
            text = format(value, f"0{n}b")[::-1]
            r2, h4, h5 = measure(text)
            buckets[r2].append((text, h4, h5))
            for name, old in history.items():
                target = population(h4, tables[name])
                if first[name] is None:
                    if r2 in old and old[r2][1] != target:
                        first[name] = {"length": n, "states": [old[r2][0], text],
                                       "targets": [old[r2][1], target], "R2": list(r2)}
                    else:
                        old.setdefault(r2, (text, target))
        summary = {"n": n, "states": 1 << n, "R2_classes": len(buckets)}
        if n in (12, 13):
            nonrotational = different4 = different5 = 0
            distinct4_classes = 0
            contrasts = set()
            ambiguous = dict.fromkeys(tables, 0)
            witness_pairs = dict.fromkeys(tables, 0)
            for rows in buckets.values():
                orbits = Counter(orbit(s) for s, _, _ in rows)
                nonrotational += unlike_pairs(orbits.values())
                counts4 = Counter(h4 for _, h4, _ in rows)
                counts5 = Counter(h5 for _, _, h5 in rows)
                different4 += unlike_pairs(counts4.values())
                different5 += unlike_pairs(counts5.values())
                distinct4_classes += len(counts4) > 1
                anchor = min(counts4)
                for h4 in counts4:
                    contrasts.add(tuple(a - b for a, b in zip(h4, anchor)))
                for name, table in tables.items():
                    targets = Counter()
                    for h4, count in counts4.items():
                        targets[population(h4, table)] += count
                    ambiguous[name] += len(targets) > 1
                    witness_pairs[name] += unlike_pairs(targets.values())
            summary.update(nonrotational_equal_R2_pairs=nonrotational,
                           unequal_histogram4_pairs=different4,
                           unequal_histogram5_pairs=different5,
                           R2_classes_with_multiple_histogram4=distinct4_classes,
                           histogram4_contrast_rank=rank(contrasts),
                           ambiguous_R2_classes_by_world=ambiguous,
                           unequal_target_pairs_by_world=witness_pairs)
        domains.append(summary)
    expected = json.loads((EVIDENCE / "evaluation.json").read_text())["evaluator_only_obstructions"]
    for name, result in first.items():
        if {key: value for key, value in result.items() if key != "length"} != expected[name]:
            raise AssertionError("first evaluator obstruction: " + name)

    runs = []
    unique_pairs = {}
    sequences = defaultdict(set)
    for record in records:
        observations = [(event["request"]["observe"], event["response"]["population"])
                        for event in record["events"] if "observe" in event["request"]]
        sequences[record["arm"]].add(tuple(s for s, _ in observations))
        measurements = {s: measure(s) for s, _ in observations}
        orbit_queries = defaultdict(list)
        for query, (text, _) in enumerate(observations, 1):
            orbit_queries[orbit(text)].append(query)
        pairs = []
        for (a, ya), (b, yb) in combinations(observations, 2):
            ra, a4, a5 = measurements[a]
            rb, b4, b5 = measurements[b]
            if ra != rb or b in a + a:
                continue
            pair = {"states": [a, b], "R2": list(ra),
                    "histogram4_equal": a4 == b4, "histogram5_equal": a5 == b5,
                    "target_equal": ya == yb}
            pairs.append(pair)
            key = tuple(sorted((a, b)))
            left4, right4 = (a4, b4) if key == (a, b) else (b4, a4)
            unique_pairs[key] = {"states": list(key), "R2": list(ra),
                                 "histogram4": list(left4), "second_histogram4": list(right4),
                                 "histogram4_equal": a4 == b4,
                                 "histogram5_equal": a5 == b5,
                                 "targets_by_fresh_world": {
                                     name: [population(left4, table), population(right4, table)]
                                     for name, table in tables.items()}}
        runs.append({"trial": record["trial"], "arm": record["arm"],
                     "nonrotational_equal_R2_pairs": len(pairs),
                     "histogram4_equal_pairs": sum(p["histogram4_equal"] for p in pairs),
                     "histogram5_different_pairs": sum(not p["histogram5_equal"] for p in pairs),
                     "unequal_target_pairs": sum(not p["target_equal"] for p in pairs),
                     "distinct_rotation_orbits": len(orbit_queries),
                     "distinct_rotation_orbits_first16": len({orbit(s) for s, _ in observations[:16]}),
                     "new_rotation_orbits_after16": len(set(orbit_queries) - {
                         orbit(s) for s, _ in observations[:16]}),
                     "queries_per_rotation_orbit": dict(sorted(orbit_queries.items())),
                     "observed_pair_R2_classes": len({tuple(p["R2"]) for p in pairs}),
                     "observed_pair_orbit_pairs": len({tuple(sorted(orbit(s) for s in p["states"]))
                                                       for p in pairs})})
    return {"scope": "Post-unsealing review of existing pilot only; no investigator credit or fresh trial.",
            "reviewed_revision": "44a603c4ca10214038271704a8141d354377e686",
            "histogram_index": "bit j is the displayed bit at cyclic offset j; j=0 is leftmost",
            "input_sha256": {name: sha256((EVIDENCE / name).read_bytes()).hexdigest()
                             for name in ("worlds.json", "frozen.jsonl", "evaluation.json")},
            "domains": domains, "first_obstructions": first, "runs": runs,
            "distinct_query_sequences_per_arm": {arm: len(seq) for arm, seq in sequences.items()},
            "unique_observed_pairs": [unique_pairs[key] for key in sorted(unique_pairs)],
            "universal_equal_target_reason":
                "Y_table(x)=sum_w histogram4(x)[w]*table[w]. Equal histogram4 forces equal Y for every four-input table.",
            "experimental_model_calls": 0, "paid_inference_calls": 0}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
