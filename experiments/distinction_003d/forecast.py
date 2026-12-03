"""Run the public predictor on held-out inputs after submission freeze. No oracle access."""
import argparse
from pathlib import Path
import struct

from .learner import predict


def forecast(submissions, output):
    states = [format(i, f"0{n}b") for n in range(1, 7) for i in range(1 << n)]
    states.extend(("101100010110001", "0010111001011011"))
    # Read only the coefficient field. The other ten bytes are observation/diagnosis data.
    with output.open("wb") as stream:
        for weights in struct.iter_unpack("!10x9b", submissions.read_bytes()):
            stream.write(bytes(predict(weights, s) for s in states))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("submissions", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    forecast(args.submissions, args.output)
