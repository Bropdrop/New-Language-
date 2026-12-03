"""Operator-only allocation and commitment. The replay path never draws entropy."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "PROTOCOL.md"


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("ascii")


def digest(obj):
    return sha256(canonical(obj)).hexdigest()


def controls():
    def local(a, b, c):
        return a ^ (b | c)
    words = [0, 0, 0]
    for index in range(32):
        a, b, c, d, e = [(index >> j) & 1 for j in range(5)]
        for j, bit in enumerate((a ^ b ^ c ^ d, a ^ e,
                                 local(local(a,b,c), local(b,c,d), local(c,d,e)))):
            words[j] |= bit << index
    return words


def allocate(seed, salt):
    fixed = controls()
    accepted, attempts = [], []
    while len(accepted) < 8:
        counter = len(attempts)
        word = int.from_bytes(sha256(seed + counter.to_bytes(4,"big")).digest()[:4],"big")
        keep = word not in fixed and word not in accepted
        attempts.append([word, keep])
        if keep:
            accepted.append(word)
    return dict(protocol_sha256=sha256(PROTOCOL.read_bytes()).hexdigest(), seed=seed.hex(),
                salt=salt.hex(), attempts=attempts, tables=accepted+fixed)


def main():
    private, public = map(Path, sys.argv[1:])
    if private.exists() or public.exists():
        raise FileExistsError("allocation already exists")
    obj = allocate(os.urandom(32), os.urandom(32))
    with private.open("x") as f:
        print(json.dumps(obj, indent=2), file=f)
    with public.open("x") as f:
        print(json.dumps({"allocation_sha256":digest(obj)}, indent=2), file=f)


if __name__ == "__main__":
    main()
