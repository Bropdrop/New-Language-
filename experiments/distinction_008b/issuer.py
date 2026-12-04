"""Create a scope-bound 008A upper-bound proof; no knowledge of actual targets."""
from experiments.distinction_008a.bounds import certificate
from experiments.distinction_008a.permit import build
from .wire import PROOF, parse, sha256


def issue(live):
    _,n,h,p,locked,_,support = parse(live)
    witness = b""
    if locked:
        depths = dict(build()["rows"])
        if any(t not in depths for t in support):
            raise ValueError("qualification unavailable")
        witness = bytes(v for t in support for v in depths[t])
    upper = certificate(n,h,p,common_minimum=locked)["high"]
    return PROOF.pack(b"PCB1",sha256(live).digest(),upper)+witness
