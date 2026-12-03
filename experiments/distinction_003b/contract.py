"""Operator wire format, immutable inputs and commitment helpers."""
from pathlib import Path
from experiments.distinction_003a.wire import (Exhausted, Invalid, decode, digest, pack,
                                              read, save, validate)
from .settings import ARMS, LENGTHS, SEEDS

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "distinction_003a"
TRIALS = [f"draw-{i}" for i in range(8)] + ["control-identity", "control-two-step"]


def schedule():
    return [(w, n, seed, arm) for w in TRIALS for n in LENGTHS for seed in SEEDS for arm in ARMS]


def validate_proposal(p, n):
    # Old wire grammar is unchanged. Only the witness's state length has changed.
    if not isinstance(p, dict) or "witness" not in p:
        raise Invalid("proposal object required")
    validate({**p, "witness": None})
    pair = p["witness"]
    if pair is not None:
        if type(pair) is not list or len(pair) != 2:
            raise Invalid("two witness rows required")
        for row in pair:
            if (type(row) is not list or len(row) != 2 or not valid_state(row[0], n)
                    or type(row[1]) is not int or not 0 <= row[1] <= n):
                raise Invalid("invalid witness row")


def valid_state(s, n):
    return type(s) is str and len(s) == n and not set(s)-{"0", "1"}


def setup_hash():
    # Include inherited numeric dependencies and both implementations in the setup.
    paths = [HERE/p for p in ("PROTOCOL.md", "settings.py", "contract.py", "policy.py",
                               "allocate.py", "collect.py", "audit.py", "score.py", "verify.py",
                               "controls.py")]
    paths += [OLD/p for p in ("baseline.py", "packet/measure.py", "packet/client.py",
                               "wire.py", "independent.py", "audit_search.py",
                               "evaluator/score.py", "evaluator/worlds.py")]
    paths.append(HERE.parents[1]/"world.py")
    return digest(pack({str(p.relative_to(HERE.parents[1])): digest(p.read_bytes()) for p in paths}))


def seal(directory, rows):
    return {"setup": setup_hash(), "allocation": read(directory/"commitment.json"),
            "transcripts": digest((directory/"frozen.jsonl").read_bytes()),
            "terminal": [digest(pack(r["events"][-1]["request"])) for r in rows]}


def pinned(directory):
    rows = read(directory/"frozen.jsonl")
    actual = seal(directory, rows)
    if actual != read(directory/"freeze.json") or actual != read(HERE/"evidence/freeze.json"):
        raise Invalid("different frozen records")
    if [tuple(r["condition"]) for r in rows] != schedule():
        raise Invalid("incomplete matched schedule")
    return rows
