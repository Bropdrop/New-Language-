"""Use a frozen feedback-selected dictionary for eight-query exploration or verified deployment."""
import argparse
import json
from hashlib import sha256
import sys

from experiments.distinction_006c.wire import digest,read,require
from ..design import artifact,hypotheses
from ..runtime import interact
from ..deployment.machine import Machine
from .experiment import NAMES,OUT,menu


def assigned(checkpoint,selector):
    if type(checkpoint) is not int or not 0<=checkpoint<8 or selector not in ("choice","with_word","without_word"):
        raise ValueError("invalid checkpoint or selector")
    manifest = dict(line.split("  ",1)[::-1] for line in (OUT.parent/"FROZEN_SELECTION.sha256").read_text().splitlines())
    for name in ("selection.json","freeze.json"):
        path = OUT/name
        require(sha256(path.read_bytes()).hexdigest()==manifest[str(path.relative_to(OUT.parents[3]))],
                "selection freeze mismatch")
    name = read(OUT/"selection.json")["checkpoints"][checkpoint][selector]
    index = NAMES.index(name)
    lib = menu(checkpoint)[index]
    model = artifact(lib,"joint")
    require(digest(model)==read(OUT/"freeze.json")["checkpoints"][checkpoint][index],"wrong frozen dictionary")
    return name,lib,model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",choices=range(8),type=int,default=0)
    parser.add_argument("--selector",choices=("choice","with_word","without_word"),default="choice")
    parser.add_argument("--mode",choices=("explore","deploy"),default="deploy")
    parser.add_argument("--budget",choices=range(8,17),type=int)
    args = parser.parse_args()
    name,lib,model = assigned(args.checkpoint,args.selector)
    if args.mode=="explore":
        if args.budget not in (None,8):
            parser.error("the frozen exploratory policy uses exactly eight queries")
        interact(model,sys.stdin,sys.stdout)
        return
    budget = args.budget or 16
    machine = Machine(hypotheses(lib),model["policy"],lib,budget)
    for _ in range(budget):
        q = machine.ask()
        message = dict(ask=q,assigned_memory=name)
        if machine.fit is not None:
            message["provisional"] = machine.result()
        print(json.dumps(message),flush=True)
        bit = sys.stdin.readline(64).rstrip("\r\n")
        if bit not in ("0","1"):
            raise ValueError("expected one binary reply")
        machine.observe(q,int(bit))
    print(json.dumps(dict(result=machine.result(),library=lib,assigned_memory=name,work=machine.work)),flush=True)


if __name__=="__main__":
    main()
