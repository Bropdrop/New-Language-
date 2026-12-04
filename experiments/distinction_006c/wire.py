"""Canonical public formats shared by collection and replay."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARMS = ("restart", "learned", "control0", "control1", "control2", "control3")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def digest(obj):
    return sha256(encoded(obj)).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def save(path, value):
    Path(path).write_bytes(encoded(value))


def frozen_design():
    manifest = HERE/"DESIGN.sha256"
    for line in manifest.read_text().splitlines():
        expected, name = line.split("  ", 1)
        require(sha256((ROOT/name).read_bytes()).hexdigest()==expected, "design freeze mismatch")
    # Pin the transitive historical implementation as well as the new files.
    for line in (HERE/"baseline.sha256").read_text().splitlines():
        expected,name = line.split("  ",1)
        require(sha256((ROOT/name).read_bytes()).hexdigest()==expected, "historical dependency mismatch")
    return sha256(manifest.read_bytes()).hexdigest()


def word(x, limit):
    return type(x) is int and 0 <= x < limit


def validate_packet(packet, final):
    require(type(packet) is list and (2 if final else 1)<=len(packet)<=8, "family scope")
    for family in packet:
        require(type(family) is list and (16<=len(family)<=256 if final else len(family)==960),
                "task scope")
        require(all(word(row, 256) for row in family), "only eight observed bits permitted")
