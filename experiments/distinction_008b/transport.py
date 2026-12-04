"""Encode returned datagrams for the receiving pipe. A registry miss is an empty datagram."""
from .wire import PROOF, parse


def frame(live, packet, reply):
    _,_,_,_,locked,_,support = parse(live)
    width = PROOF.size+(9*len(support) if locked else 0)
    if type(packet) is bytes and len(packet)==width and type(reply) is bytes and len(reply)==64:
        return packet,reply
    return bytes(width),bytes(64)
