"""Small consumer for an authenticated online registry and atomic live broker contract."""
from hmac import compare_digest
from experiments.distinction_007e.price_only import activate
from .wire import PROOF, parse, sha256


def dispatch(live, packet, reply):
    _,_,_,price,locked,_,support = parse(live)
    fallback = activate(price)
    if len(reply)!=64 or len(packet)!=PROOF.size+(9*len(support) if locked else 0):
        return fallback,False
    magic,key,upper = PROOF.unpack_from(packet)
    expected = sha256(live).digest()
    valid = (magic==b"PCB1" and compare_digest(key,expected) and compare_digest(reply[:32],expected)
             and compare_digest(sha256(packet).digest(),reply[32:]))
    return (fallback and upper>0,True) if valid else (fallback,False)
