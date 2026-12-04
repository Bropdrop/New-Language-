"""Portable frozen investigator. Only an assigned policy and one binary reply per query are required."""
import json
from pathlib import Path
import sys


def interact(artifact, incoming, outgoing):
    node = artifact["policy"]["root"]
    transcript = []
    def emit(message):
        outgoing.write(json.dumps(message,sort_keys=True,separators=(",",":"))+"\n")
        outgoing.flush()
    while "ask" in node:
        q = node["ask"]
        emit(dict(ask=q,representation=node["representation"],candidates=node["candidates"]))
        answer = incoming.readline(64).rstrip("\r\n")
        if answer not in ("0","1"):
            raise ValueError("expected exactly one binary reply")
        label = int(answer)
        transcript.append([q,label])
        node = node["answers"][label]
    emit(dict(result=node,transcript=transcript,library=artifact["library"]))


if __name__=="__main__":
    interact(json.loads(Path(sys.argv[1]).read_bytes()),sys.stdin,sys.stdout)
