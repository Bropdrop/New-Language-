"""Run matched discovery processes. This stage has no reserved evaluation path."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from .evaluator.service import background, initialize, respond, transcript
from .evaluator.worlds import pilot_worlds
from .wire import ROOT, digest, read, save


@contextmanager
def investigator_stage():
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for filename in ("measure.py", "client.py"):
            shutil.copyfile(ROOT/"packet"/filename, stage/filename)
        shutil.copyfile(ROOT/"baseline.py", stage/"baseline.py")
        yield stage


def freeze(directory):
    records = []
    timings = []
    for trial, world in pilot_worlds().items():
        for arm in ("guided", "random"):
            with TemporaryDirectory() as tmp, investigator_stage() as stage:
                instance = Path(tmp)/"instance"
                endpoint = Path(tmp)/"oracle.sock"
                initialize(instance, world)
                start = time.monotonic()
                with background(instance, endpoint):
                    try:
                        proc = subprocess.run([sys.executable, "-E", "-s", "-B", "baseline.py", arm],
                                              cwd=stage, env={"ORACLE_SOCKET": str(endpoint), "LC_ALL": "C"},
                                              capture_output=True, text=True, timeout=90)
                    except subprocess.TimeoutExpired:
                        proc = None
                if proc is None or proc.returncode:
                    if proc is not None and proc.returncode not in (-9, -24) and "MemoryError" not in proc.stderr:
                        raise RuntimeError(proc.stderr)
                    respond(instance, b'{"stop":"resource_exhausted"}')
                    stats = {"fit_attempts": [], "discovery_work": None, "maxrss_kib": None}
                else:
                    stats = json.loads(proc.stdout)
                timings.append({"trial": trial, "arm": arm, "wall_seconds": time.monotonic()-start,
                                "investigator_peak_rss_kib": stats.pop("maxrss_kib")})
                records.append({"trial": trial, "arm": arm, **stats, "events": transcript(instance)})
    save(directory/"frozen.jsonl", records)
    save(directory/"freeze.json", seal(directory))
    save(directory/"discovery_runtime.json", {"scope": "Linux child peak RSS; wall includes staging server lifecycle",
                                             "runs": timings})


def seal(directory):
    return {"protocol_sha256": digest((ROOT/"PROTOCOL.md").read_bytes()),
            "transcripts_sha256": digest((directory/"frozen.jsonl").read_bytes()),
            "terminal_sha256": [row["events"][-1]["response"]["frozen_sha256"]
                                for row in read(directory/"frozen.jsonl")]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    freeze(parser.parse_args().directory)
