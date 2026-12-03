"""003A/1 wire validation and deterministic record encoding. No scientific semantics."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ["n", "W", *[f"C{i}" for i in range(1, 7)], "T111", "f2"]
SOURCES = set(OLD) | {"one", "g", "C7", "C8"} | {f"D{i}" for i in range(1, 9)}


class Invalid(ValueError):
    pass


class Exhausted(ValueError):
    pass


def pack(x):
    return json.dumps(x, separators=(",", ":"), sort_keys=True, ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise Invalid("duplicate key")
        return obj
    def reject(_):
        raise Invalid("only integer JSON numbers are admitted")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique, parse_constant=reject, parse_float=reject)


def save(path, obj):
    path = Path(path)
    if path.suffix == ".jsonl":
        raw = b"".join(pack(row) + b"\n" for row in obj)
    else:
        raw = (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
    path.write_bytes(raw)


def read(path):
    path = Path(path)
    if path.suffix == ".jsonl":
        return [decode(line) for line in path.read_bytes().splitlines()]
    return decode(path.read_bytes())


def state(s):
    return type(s) is str and len(s) == 12 and not set(s)-set("01")


def validate(p):
    if type(p) is not dict or set(p) != {"feature", "prediction", "witness"}:
        raise Invalid("expected feature, prediction and witness")
    for name in ("feature", "prediction"):
        terms = p[name]
        if type(terms) is not list:
            raise Invalid("expected term list")
        if len(terms) > 16:
            raise Exhausted("term limit")
        for term in terms:
            if type(term) is not list or len(term) != 2:
                raise Invalid("expected [coefficient,symbol]")
            k, s = term
            if type(k) is not int or not -64 <= k <= 64 or type(s) is not str:
                raise Invalid("invalid term")
            if name == "feature":
                if not 1 <= len(s) <= 5 or set(s)-set("01?") or not s.strip("?"):
                    raise Invalid("forbidden feature operation")
            elif s not in SOURCES or (s == "g" and not p["feature"]):
                raise Invalid("forbidden prediction operation")
    witness = p["witness"]
    if witness is not None:
        if type(witness) is not list or len(witness) != 2:
            raise Invalid("expected two observations")
        for row in witness:
            if (type(row) is not list or len(row) != 2 or not state(row[0]) or
                    type(row[1]) is not int or not 0 <= row[1] <= 12):
                raise Invalid("invalid witness row")
