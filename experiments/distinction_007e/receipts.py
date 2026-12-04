"""Provision compact prior experience from the pinned, independently replayed 007D report."""
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD_REPORT = HERE.parent / "distinction_007d/evidence/report.json"
PROFILES = ("stable", "single", "returning", "volatile", "flicker", "mixed")


def provisioning(input_bytes, rows):
    blocks = (input_bytes + 9 + 63) // 64
    return (8 * (Path(__file__).stat().st_size + input_bytes) + 2 * input_bytes
            + 64 * blocks + 32 * rows + 64 * len(PROFILES))


def provision(expected):
    raw = OLD_REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("unverified historical artifact")
    report = json.loads(raw)
    startup = report["startup"]["adaptive"]["extra_setup_ticks"]
    if startup != 96_295:
        raise ValueError("backend price changed")
    pools = {p: [[0, 0], [0, 0]] for p in PROFILES}
    seen = set()
    for row in report["streams"]:
        p, i = row["profile"], row["i"]
        if (p, i) in seen or not 0 <= i < 8:
            raise ValueError("invalid historical stream")
        seen.add((p, i))
        count = 32 if p in PROFILES[:4] else 16
        savings, remainder = divmod(startup - row["charged_delta_numerator"], count)
        if remainder:
            raise ValueError("nonintegral historical cost")
        counts = row["residences"]
        def installs(arm):
            return 1 + sum(counts[arm].get(k, 0) for k in ("unprofitable", "profitable", "even"))
        panel = pools[p][i % 2]
        panel[0] += savings
        panel[1] += installs("eager") - installs("adaptive")
    if len(seen) != 48:
        raise ValueError("missing experience")
    result = []
    for pair in pools.values():
        blob = struct.pack(">4q", *pair[0], *pair[1])
        result.append({"receipt":blob.hex(), "pin":hashlib.sha256(blob).hexdigest()})
    return result, provisioning(len(raw),len(seen))
