"""One frozen arm. Receive only its own dictionary, dispatch table and eight-bit observations."""
import json
from pathlib import Path
import sys


def submit(own, packet):
    if set(own)!={"witnesses","programs","library"}:
        raise ValueError("unexpected policy fields")
    if type(packet) is not list or not 1<=len(packet)<=8:
        raise ValueError("invalid packet")
    results = []
    for rows in packet:
        if type(rows) is not list or not 1<=len(rows)<=960 or any(type(i) is not int or not 0<=i<256 for i in rows):
            raise ValueError("expected observation bytes")
        results.append({"witnesses":[own["witnesses"][key] for key in rows],
                        "programs":[own["programs"][key] for key in rows]})
    return results


if __name__=="__main__":
    result = submit(json.loads(Path(sys.argv[1]).read_bytes()),json.load(sys.stdin))
    print(json.dumps(result,sort_keys=True,separators=(",",":")))
