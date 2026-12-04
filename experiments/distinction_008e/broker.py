"""Deployment wire and private broker for the WolfAlibi profile."""
from hashlib import sha256
from struct import Struct

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from experiments.distinction_008a.run import encode
from experiments.distinction_008b.authority import validate
from experiments.distinction_008b.wire import parse
from experiments.distinction_008d.worker import execute

GRANT = Struct(">HII32s32s32s")
ORDER = Struct(">IBI32s")
RECEIPT = Struct(">IBBHI32s32s")
ZERO = bytes(32)


def digest(value):
    return sha256(value).digest()


def sign(key, domain, layout, *fields):
    data = layout.pack(*fields)
    return domain + b"\0" + data + key.sign(domain, data)


def fields(key, raw, domain, layout):
    if type(raw) is not bytes or len(raw) != 5 + layout.size + 64 or raw[:5] != domain + b"\0":
        raise ValueError("wire format")
    Ed25519PublicKey.from_public_bytes(key).verify(raw[-64:], raw[:-64])
    return layout.unpack(raw[5:-64])


def grant(key, live, proof, image, start, end):
    validate(live, proof)
    generation, *_, legacy, _ = parse(live)
    if image[0] != legacy or not 0 <= start < end:
        raise ValueError("commissioning")
    return sign(key, b"W8EG", GRANT, generation, start, end, digest(live), digest(proof), image[1])


def consume(key, raw, job, phase, signed, output):
    bound, kind, action, _, _, serial, committed = fields(key, raw, b"W8ER", RECEIPT)
    if (bound, kind, serial, committed) != (job, phase, digest(signed), output) or action not in (0, 1):
        raise ValueError("receipt binding")
    return bool(action)


def serve(gate, job, live, proof, signed, targets, after_private=None):
    opened = gate.protect(job, live, proof, signed)
    action = consume(gate.public, opened, job, 1, signed, ZERO)
    trace = execute(gate.root, live, proof, targets, action)
    output = digest(encode(trace))
    if after_private:
        after_private(trace)
    closed = gate.protect(job, live, proof, signed, output)
    if consume(gate.public, closed, job, 2, signed, output) != action:
        raise ValueError("release action changed")
    return opened, closed, trace
