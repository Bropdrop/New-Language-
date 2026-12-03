"""Execute the frozen predictor grammar on raw rings. No local table or evaluation outcomes."""
import json
from pathlib import Path
from struct import Struct
import sys

from .learner import evaluate, measurements


def forecast(transcripts,destination):
    proposals = [json.loads(line)["submission"] for line in transcripts.read_text().splitlines()[2::3]]
    accepted = [p for p in proposals if p["status"]=="submitted"]
    packet = Struct("<"+"i"*len(accepted))
    with destination.open("xb") as output:
        for n in range(1,17):
            for i in range(1<<n):
                _,row = measurements(format(i,f"0{n}b"))
                output.write(packet.pack(*(evaluate(p,row)[1] for p in accepted)))


if __name__=="__main__":
    forecast(*map(Path,sys.argv[1:]))
