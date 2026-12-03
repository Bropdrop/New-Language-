"""Version 1 wire format for a signed sum of cyclic motifs and a linear predictor."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.distinction_002a.contract import Exhausted, Invalid, canonical, keys, load_json

ROOT = Path(__file__).resolve().parent
VERSION = "DISTINCTION-002B/1"
SOURCES = {"one", "n", "W", "T111", "f2"} | {f"{op}{d}" for op in "CD" for d in range(1, 9)}


def read(directory, filename):
    return load_json(Path(directory) / filename, 2_000_000)


def save(directory, filename, obj):
    (Path(directory) / filename).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="ascii")


def file_hash(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def validate(p):
    keys(p, ("version", "horizon", "origin", "feature", "prediction", "witness"))
    if p["version"] != VERSION or type(p["horizon"]) is not int or p["horizon"] not in (2, 3):
        raise Invalid("unknown contract or horizon")
    if not isinstance(p["origin"], str) or not p["origin"].strip() or len(p["origin"]) > 256:
        raise Invalid("invalid proposal origin")
    witness = p["witness"]
    if not isinstance(witness, list) or len(witness) != 2:
        raise Invalid("expected two witness states")
    for row in witness:
        keys(row, ("initial", "target"))
        s = row["initial"]
        if not isinstance(s, str) or not 1 <= len(s) <= 12 or set(s) - set("01"):
            raise Invalid("invalid development state")
        if type(row["target"]) is not int or not 0 <= row["target"] <= len(s):
            raise Invalid("invalid target claim")
    for field, limit in (("feature", 127), ("prediction", 16)):
        terms = p[field]
        if not isinstance(terms, list):
            raise Invalid("expected a list of terms")
        if len(terms) > limit:
            raise Exhausted("term budget exceeded")
        for term in terms:
            if not isinstance(term, list) or len(term) != 2:
                raise Invalid("expected [integer coefficient, term]")
            coefficient, symbol = term
            if type(coefficient) is not int or abs(coefficient) > 4096 or not isinstance(symbol, str):
                raise Invalid("bad coefficient or symbol")
            if field == "feature":
                if not 1 <= len(symbol) <= 7 or set(symbol) - set("01?") or symbol.strip("?") == "":
                    raise Invalid("expected a raw-state motif")
            elif symbol not in SOURCES:
                raise Invalid("forbidden predictor source")
    literals = sum(len(pattern.replace("?", "")) for _, pattern in p["feature"])
    if literals * sum(n * 2**n for n in range(1, 17)) > 250_000_000:
        raise Exhausted("feature literal work budget exceeded")
    return {"feature_bytes": len(canonical(p["feature"])), "feature_terms": len(p["feature"]),
            "feature_literals": literals, "prediction_terms": len(p["prediction"]),
            "prediction_bytes": len(canonical(p["prediction"])), "submission_bytes": len(canonical(p))}


def seal(directory):
    return {"proposal_sha256": file_hash(Path(directory) / "proposal.json"),
            "protocol_sha256": file_hash(ROOT / "protocol.json")}


def frozen(directory):
    expected = read(ROOT, "freeze.json")
    with (Path(directory) / "proposal.json").open("rb") as handle:
        raw = handle.read(8193)
    if len(raw) > 8192:
        raise Exhausted("proposal byte budget exceeded")
    actual = {"proposal_sha256": sha256(raw).hexdigest(), "protocol_sha256": file_hash(ROOT / "protocol.json")}
    if actual != expected or read(directory, "freeze.json") != expected:
        raise Invalid("definition or protocol differs from the committed freeze")
    p = json.loads(raw)  # Parse the exact bytes whose digest was checked.
    validate(p)
    return p
