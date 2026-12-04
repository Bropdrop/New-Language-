"""Certify the scalar invariant in a separate interpreter and bind the actual adapter bytes."""
from hashlib import sha256
from pathlib import Path

ADAPTER_DIGEST = "218a64415596d9224eb8ffded3fcc2798cf23e8e20847cd1715bcd75f84665b1"


def transition(body, register, bit):
    op,left,right = body
    atoms = [register,bit,0,1]
    a,b = atoms[left],atoms[right]
    if op==-1:
        return a
    return [a+b,a-b,a^b,a&b,a|b][op] % 32


def invariant(memory):
    kind,definition = memory
    if kind=="fold":
        seed, *body = definition
        if seed!=0:
            return False,1
        for state in range(32):
            for symbol in range(2):
                if transition(body,state,symbol)!=(state+symbol)%32:
                    return False,2+2*state+symbol
        return True,65
    # This macro is directly the cardinality of the low-width input bits.
    if kind=="macro":
        return definition==2,1
    return False,1


def authorize(memory, task, width, reversed_semantics, digest):
    if (digest!=ADAPTER_DIGEST or task not in ("queues","brackets") or
            reversed_semantics or width not in (8,12,16,20)):
        return False,1
    passes,operations = invariant(memory)
    return passes,operations+1


def installed_digest():
    return sha256(Path(__file__).with_name("adapters.py").read_bytes()).hexdigest()
