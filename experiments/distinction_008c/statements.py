"""Fixed-width, domain-separated signed statements. Public roles are provisioned out of band."""
from hashlib import sha256
from struct import Struct
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from experiments.distinction_008b.authority import validate
from experiments.distinction_008b.wire import parse

GRANT = Struct(">4sHII32s32s32s")
ORDER = Struct(">4sIBI32s")
RECEIPT = Struct(">4sIBBHI32s32s")
ZERO = bytes(32)
CLOCK, EPOCH, REVOKE, DISABLE, FENCE = range(1,6)


class Denied(ValueError):
    pass


def digest(data):
    return sha256(data).digest()


def keygen():
    return Ed25519PrivateKey.generate()


def public(key):
    return key.public_key().public_bytes_raw()


def sign(key, message):
    return message+key.sign(message)


def verified(raw, layout, tag, key):
    if type(raw) is not bytes or len(raw)!=layout.size+64 or raw[:4]!=tag:
        raise Denied("encoding")
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(raw[-64:],raw[:-64])
    except InvalidSignature as error:
        raise Denied("signature") from error
    return layout.unpack(raw[:-64])[1:]


def issue(key, live, packet, commissioning, start, end):
    epoch,_,_,_,_,image,_ = parse(live)
    legacy,system = commissioning
    if image!=legacy or not 0<=start<end:
        raise Denied("commissioning")
    validate(live,packet)
    return sign(key,GRANT.pack(b"V8CG",epoch,start,end,digest(live),digest(packet),system))


def order(key,seq,op,value=0,subject=ZERO):
    return sign(key,ORDER.pack(b"V8CA",seq,op,value,subject))
