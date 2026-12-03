"""Wire format, type checker and admission limits shared by the two programs."""
import json
from pathlib import Path

EXPERIMENT = "DISTINCTION-002A/v1"
MAX_PROPOSAL_BYTES = 8192
MAX_EVIDENCE_BYTES = 131072
MAX_NODES = 64
MAX_DEPTH = 16
MAX_EXPRESSION_WORK = 40_000_000
EXIT = {"verified_finite": 0, "invalid_input": 2, "refuted_claim": 3, "resource_exhausted": 4}


class Invalid(ValueError):
    status = "invalid_input"


class Exhausted(ValueError):
    status = "resource_exhausted"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True,
                      allow_nan=False).encode("ascii")


def emit(value):
    print(json.dumps(value, indent=2, sort_keys=True, allow_nan=False))


def load_json(path, limit):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Invalid("duplicate object key")
            result[key] = value
        return result

    def reject_number(_):
        raise Invalid("only integer JSON numbers are allowed")

    with Path(path).open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise Exhausted("document byte limit exceeded")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                          parse_float=reject_number, parse_constant=reject_number)
    except RecursionError as exc:
        raise Exhausted("JSON nesting exceeds parser capacity") from exc
    except ValueError as exc:
        raise Invalid(str(exc)) from exc


# Integer parameters are literals, never expressions. The two languages have
# disjoint terminals; C and D address coordinates of the supplied signature.
GRAMMAR = {
    "feature": {"count": ("bool",)},
    "bool": {"cell": ("int",), "bit": ("bit",), "not": ("bool",),
             "and": ("bool", "bool"), "or": ("bool", "bool"), "xor": ("bool", "bool")},
    "scalar": {"W": (), "D": ("int",), "C": ("int",), "feature": (),
               "int": ("int",), "add": ("scalar", "scalar"), "sub": ("scalar", "scalar"),
               "scale": ("int", "scalar")},
}


def node_count(expr, kind, depth=1):
    if kind in ("int", "bit"):
        if type(expr) is not int or not -32 <= expr <= 32 or (kind == "bit" and expr not in (0, 1)):
            raise Invalid("invalid integer literal for " + kind)
        return 0
    if depth > MAX_DEPTH:
        raise Exhausted("expression depth limit exceeded")
    if not isinstance(expr, list) or not expr or not isinstance(expr[0], str):
        raise Invalid("expected a prefix expression of type " + kind)
    signature = GRAMMAR[kind].get(expr[0])
    if signature is None or len(expr) != 1 + len(signature):
        raise Invalid(f"unsupported operation or arity for {kind}: {expr[0]!r}")
    size = 1 + sum(node_count(arg, typ, depth + 1) for arg, typ in zip(expr[1:], signature))
    if size > MAX_NODES:
        raise Exhausted("expression node limit exceeded")
    return size


def keys(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected):
        raise Invalid("expected exactly these fields: " + ", ".join(expected))


def validate(proposal):
    keys(proposal, ("name", "origin", "feature", "prediction", "witness"))
    for key in ("name", "origin"):
        label = proposal[key]
        if not isinstance(label, str) or not label.strip() or len(label) > 160:
            raise Invalid("expected nonempty short text for " + key)
    witness = proposal["witness"]
    if not isinstance(witness, list) or len(witness) != 2:
        raise Invalid("the witness must contain two state records")
    for row in witness:
        keys(row, ("initial", "target"))
        s = row["initial"]
        if not isinstance(s, str) or not 1 <= len(s) <= 16 or set(s) - {"0", "1"}:
            raise Invalid("expected a binary state of length 1..16")
        if type(row["target"]) is not int or not 0 <= row["target"] <= len(s):
            raise Invalid("target outside population range")
    fn = node_count(proposal["feature"], "feature")
    pn = node_count(proposal["prediction"], "scalar")

    def expression_work(n):
        return 1 + n * (fn - 1) + pn

    estimate = sum(expression_work(len(row["initial"])) for row in witness)
    estimate += sum((1 << n) * expression_work(n) for n in range(1, 17))
    if estimate > MAX_EXPRESSION_WORK:
        raise Exhausted("full-domain expression work exceeds admission budget")
    return {"feature_nodes": fn, "prediction_nodes": pn,
            "feature_bytes": len(canonical(proposal["feature"])),
            "prediction_bytes": len(canonical(proposal["prediction"])),
            "proposal_bytes": len(canonical(proposal))}
