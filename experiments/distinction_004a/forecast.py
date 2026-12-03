"""Execute frozen public predictors on initial states. Inputs contain no allocation."""
import json
from pathlib import Path
from struct import Struct
import sys

from .public import measurements, values


def main(transcripts, destination):
    proposals = []
    for line in transcripts.read_text().splitlines():
        event = json.loads(line)
        if "terminal" in event and event["terminal"]["status"]=="submitted":
            proposals.append(event["terminal"])
    record = Struct("<"+"i"*len(proposals))
    with destination.open("xb") as out:
        for n in range(1,17):
            for index in range(1<<n):
                _,row = measurements(format(index,f"0{n}b"))
                out.write(record.pack(*(values(p,row)[1] for p in proposals)))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
