"""Serve a single deterministic task over JSON lines. Only the next binary reply is accepted."""
import argparse
import json
import sys

from experiments.distinction_006c.wire import ARMS, digest, read, require
from ..design import HERE, artifact, hypotheses, library
from .machine import Machine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",type=int,choices=range(8),default=0)
    parser.add_argument("--memory",choices=ARMS,default="learned")
    parser.add_argument("--budget",type=int,choices=range(8,17),default=16)
    args = parser.parse_args()
    lib = library(args.checkpoint,args.memory)
    plan = artifact(lib,"joint")
    committed = read(HERE/"evidence"/"freeze.json")["checkpoints"][args.checkpoint][args.memory]
    require(digest(plan)==committed["joint"],"initial policy mismatch")
    machine = Machine(hypotheses(lib),plan["policy"],lib,args.budget)
    for _ in range(args.budget):
        q = machine.ask()
        msg = dict(ask=q)
        if machine.fit is not None:
            msg["provisional"] = machine.result()
        print(json.dumps(msg),flush=True)
        answer = sys.stdin.readline(64).rstrip("\r\n")
        if answer not in ("0","1"):
            raise ValueError("expected one binary reply")
        machine.observe(q,int(answer))
    print(json.dumps(dict(result=machine.result(),library=lib,work=machine.work)),flush=True)


if __name__=="__main__":
    main()
