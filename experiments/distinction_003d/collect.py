"""Operator-only collection. The investigator gets nine populations and returns one submission."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RECORD = struct.Struct("!9BB9b")


def histogram(state):
    windows = [0]*16
    for i in range(len(state)):
        word = sum((state[(i+j) % len(state)] == "1") << j for j in range(4))
        windows[word] += 1
    return [(word, k) for word, k in enumerate(windows) if k]


def collect(plan_file, destination):
    states = json.loads(plan_file.read_text())["states"]
    windows = [histogram(s) for s in states]
    # The table order stays in the parent. Records on disk use ascending table IDs.
    order = sorted(range(65536), key=lambda t: sha256(b"003D/evaluator/"+t.to_bytes(2,"big")).digest())
    records = bytearray(65536*RECORD.size)
    with TemporaryDirectory() as directory:
        shutil.copyfile(HERE/"learner.py", Path(directory)/"learner.py")
        with subprocess.Popen([sys.executable, "-I", "-B", "learner.py"], cwd=directory,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                              env={"LC_ALL":"C"}) as child:
            try:
                def exchange(message):
                    child.stdin.write(json.dumps(message, separators=(",",":"))+"\n")
                    child.stdin.flush()
                    return json.loads(child.stdout.readline())
                if exchange(states) != {"observe":states}:
                    raise ValueError("unexpected observation schedule")
                for table in order:
                    labels = [sum(k*((table >> w) & 1) for w, k in h) for h in windows]
                    witness, weights = exchange(labels)
                    if (type(witness) is not int or not 0 <= witness <= 3 or len(weights) != 9
                            or any(type(c) is not int or abs(c) > 64 for c in weights)):
                        raise ValueError("invalid learner submission")
                    RECORD.pack_into(records, table*RECORD.size, *labels, witness, *weights)
                child.stdin.close()
                if child.stdout.read() or child.wait() != 0:
                    raise RuntimeError("unexpected investigator exit")
            finally:
                if child.poll() is None:
                    child.kill()
    destination.mkdir(exist_ok=True, parents=True)
    receipt = {"format":"per table in ascending order: 9 unsigned population bytes, 1 unsigned first differing pair (0=none), 9 signed grouped coefficients",
               "tables":65536, "observations_per_table":9, "population_disclosures":589824,
               "observed_cell_updates_equivalent":65536*9*14,
               "plan_sha256":sha256(plan_file.read_bytes()).hexdigest(),
               "learner_sha256":sha256((HERE/"learner.py").read_bytes()).hexdigest(),
               "records_sha256":sha256(records).hexdigest(), "record_bytes":RECORD.size}
    (destination/"submissions.bin").write_bytes(records)
    (destination/"freeze.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    collect(args.plan, args.destination)
