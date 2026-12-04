"""Trusted broker boundary. No backend call before dispatch commit, no result before release commit."""
from experiments.distinction_008a.run import encode
from experiments.distinction_008b.run import deploy
from .statements import RECEIPT, ZERO, Denied, digest, verified


def read_receipt(raw,key,job,phase,grant,output):
    bound,kind,action,epoch,now,serial,result = verified(raw,RECEIPT,b"V8CR",key)
    if (bound,kind,serial,result)!=(job,phase,digest(grant),output) or action not in (0,1):
        raise Denied("receipt binding")
    return bool(action)


def serve(gate,job,live,packet,grant,targets):
    opened = gate.protect(job,live,packet,grant)
    adaptive = read_receipt(opened,gate.receipt_public,job,1,grant,ZERO)
    # This pin is synthesized inside the trusted broker only after signature, binding,
    # freshness and image checks. The certificate delivery channel cannot supply it.
    reply = digest(live)+digest(packet)
    header,staged = deploy("shared",live,packet,reply,encode(targets).decode())
    if header!={"accepted":True,"adaptive":adaptive,"optional_loaded":adaptive,"derivation_loaded":False}:
        raise ValueError("backend differs from grant")
    result = digest(encode(staged))
    closed = gate.protect(job,live,packet,grant,result)
    if read_receipt(closed,gate.receipt_public,job,2,grant,result)!=adaptive:
        raise Denied("receipt action")
    return opened,closed,staged
