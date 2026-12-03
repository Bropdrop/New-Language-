"""Operator-only allocation. Reproduction uses the unsealed record, never new entropy."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import secrets
from .contract import HERE, OLD, digest, pack, read, save, setup_hash


def exclusions():
    known = {w["table"] for w in read(OLD/"evidence/worlds.json").values() if "table" in w}
    for shift in range(4):
        known.add(sum(((w >> shift) & 1) << w for w in range(16)))
    for shift in range(3):
        known.add(sum((((w ^ (w >> 1)) >> shift) & 1) << w for w in range(16)))
    for shift in range(2):
        known.add(sum((((w ^ ((w >> 1) | (w >> 2))) >> shift) & 1) << w for w in range(16)))
    return known


def derive(seed, salt):
    used = exclusions()
    attempts, tables = [], []
    while len(tables) < 8:
        token = bytes.fromhex(seed)+len(attempts).to_bytes(4, "big")
        table = int.from_bytes(sha256(token).digest()[:2], "big")
        accepted = table not in used
        attempts.append([table, accepted])
        if accepted:
            used.add(table)
            tables.append(table)
    return dict(seed=seed, salt=salt, setup=setup_hash(), excluded=sorted(exclusions()),
                attempts=attempts, tables=tables)


def commitment(private):
    return {"setup": setup_hash(), "allocation_sha256": digest(pack(private))}


def worlds(private):
    return {**{f"draw-{i}": {"kind": "table4", "table": t} for i,t in enumerate(private["tables"])},
            "control-identity": {"kind": "identity"}, "control-two-step": {"kind": "two_step"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    if (HERE/"evidence/commitment.json").exists():
        parser.error("allocation already issued; reproduce from the unsealed record")
    os.umask(0o077)
    args.new_directory.mkdir(exist_ok=False)
    seed, salt = secrets.token_hex(32), secrets.token_hex(32)
    save(args.new_directory/"entropy.json", [seed, salt])
    private = derive(seed, salt)
    save(args.new_directory/"allocation.json", private)
    save(args.new_directory/"commitment.json", commitment(private))
