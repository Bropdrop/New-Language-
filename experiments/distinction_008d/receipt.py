"""The signed canonical body is unchanged. Detached context must come from the consumer."""
from experiments.distinction_008c.statements import RECEIPT,ZERO,Denied,digest
from experiments.distinction_008c.bridge import read_receipt


def pack(full,compact):
    return full[9:16]+full[-64:] if compact else full


def expand(raw,compact,job,phase,serial,output):
    if len(raw)!=(71 if compact else RECEIPT.size+64):
        raise Denied("receipt width")
    if compact:
        return b"V8CR"+job.to_bytes(4,"big")+bytes([phase])+raw[:7]+serial+output+raw[7:]
    return raw


def consume(raw,compact,key,job,phase,grant,result=ZERO):
    full = expand(raw,compact,job,phase,digest(grant),result)
    return read_receipt(full,key,job,phase,grant,result)
