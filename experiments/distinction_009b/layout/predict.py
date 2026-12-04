"""Standalone stdout runner for a frozen layout and one public graph. Requires only execute.py."""
import json
import sys
from execute import matrix


def main():
    packet=json.load(sys.stdin)
    if set(packet)!={"graph","program"}:
        raise ValueError("unexpected packet keys")
    g=packet["graph"]
    if (set(g)!={"n","edges"} or type(g["n"]) is not int or not 1<=g["n"]<=32 or not isinstance(g["edges"],list)
            or len(g["edges"])>4096 or any(not isinstance(e,list) or len(e)!=3 or not all(type(x) is int for x in e)
            or e[0] not in range(4) or min(e[1:])<0 or max(e[1:])>=g["n"] for e in g["edges"])):
        raise ValueError("invalid graph")
    result,work=matrix(g,packet["program"])
    print(json.dumps(dict(matrix=result,work=work),sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()

