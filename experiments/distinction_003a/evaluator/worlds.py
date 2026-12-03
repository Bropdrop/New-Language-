"""Private instance material. Never copy this module into an investigator session."""
from hashlib import sha256
from world import nonlinear_step, parse_state, rotate


def pilot_worlds():
    result = {}
    for i in range(4):
        raw = sha256(f"DISTINCTION-003A/pilot/v1/{i}".encode()).digest()
        result[f"draw-{i}"] = {"kind": "table4", "table": int.from_bytes(raw[:2], "big")}
    result["control-identity"] = {"kind": "identity"}
    result["control-two-step"] = {"kind": "two_step"}
    return result


def population(world, text):
    n = len(text)
    x = parse_state(text)
    if world["kind"] == "identity":
        return x.bit_count()
    if world["kind"] == "two_step":
        return nonlinear_step(nonlinear_step(x, n), n).bit_count()
    shifts = [rotate(x, n, j) for j in range(4)]
    target = 0
    for mask in range(16):
        if world["table"] >> mask & 1:
            bits = (1 << n)-1
            for j, rotated in enumerate(shifts):
                bits &= rotated if mask >> j & 1 else ~rotated
            target += bits.bit_count()
    return target
