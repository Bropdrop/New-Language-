"""Canonical versioned contract, including the actual broker allowlist."""
from hashlib import sha256
from struct import Struct, iter_unpack, pack

HEADER = Struct(">4sHBHHB32sB")
PROOF = Struct(">4s32si")
CYCLE = ((False,128),(True,8192),(True,128),(False,8192))


def contract(epoch, locked, price, support, image, streams=1, horizon=96):
    if not (1 <= epoch <= 65535 and type(locked) is bool and price in (128,8192)
            and len(image)==32 and streams==1 and horizon==96 and 1<=len(support)<=60
            and list(support)==sorted(set(support))):
        raise ValueError("unsupported contract")
    return HEADER.pack(b"VCB1",epoch,streams,horizon,price,locked,image,len(support)) + b"".join(
        pack(">H",t) for t in support)


def parse(data):
    if len(data)<HEADER.size:
        raise ValueError("incomplete contract")
    magic,epoch,n,h,p,mode,image,count = HEADER.unpack_from(data)
    if magic!=b"VCB1" or mode>1 or len(data)!=HEADER.size+2*count:
        raise ValueError("invalid contract encoding")
    tables = tuple(t for t, in iter_unpack(">H",data[HEADER.size:]))
    if data!=contract(epoch,bool(mode),p,tables,image,n,h):
        raise ValueError("noncanonical contract")
    return epoch,n,h,p,bool(mode),image,tables
