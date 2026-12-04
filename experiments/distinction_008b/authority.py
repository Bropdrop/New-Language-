"""Semantic admission to the trusted registry. Independent of the issuer and 008A math code."""
import json
from pathlib import Path
from .wire import PROOF, parse, sha256

DESIGN = Path(__file__).resolve().parents[1]/"distinction_007b/evidence/design.json"


def tree(encoded):
    """Decode a preorder tree with a cursor; leaves have no query."""
    chars = iter(encoded)
    def take():
        char = next(chars)
        return None if char=="." else (int(char,16),take(),take())
    root = take()
    if next(chars,None) is not None:
        raise ValueError("trailing tree")
    return root


def validate(live, packet):
    _,n,h,p,locked,_,support = parse(live)
    if len(packet)!=PROOF.size+(9*len(support) if locked else 0):
        raise ValueError("proof length")
    magic,key,claim = PROOF.unpack_from(packet)
    if magic!=b"PCB1" or key!=sha256(live).digest():
        raise ValueError("wrong contract")
    steps = 0
    if locked:
        policies = json.loads(DESIGN.read_bytes())["policies"]
        roots = [tree(policies[k]["tree"]) for k in (*map(str,range(8)),"mixture")]
        minimum = None
        for i,table in enumerate(support):
            row = []
            for node in roots:
                depth = 0
                while node is not None:
                    q,left,right = node
                    node = (left,right)[table>>q&1]
                    depth += 1
                row.append(depth)
            if list(packet[PROOF.size+9*i:PROOF.size+9*(i+1)])!=row:
                raise ValueError("false depth proof")
            winners = tuple(j for j,v in enumerate(row) if v==min(row))
            if minimum is not None and minimum!=winners:
                raise ValueError("different minimizing trees")
            minimum = winners
            steps += sum(row)
    updates = len(range(16,h,16))
    fixed = 96295+n*(1024+10*(1+updates)+16*h+17*updates)
    gross = 0 if locked else n*(2346*max(0,h-32)+len(range(32,h,16))*(p+13))
    if claim!=gross-fixed:
        raise ValueError("false economic bound")
    return steps
