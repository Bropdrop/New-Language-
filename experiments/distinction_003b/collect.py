"""Freeze each capped investigator through anonymous pipes before any census."""
import argparse
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from experiments.distinction_003a.evaluator.worlds import population
from .allocate import commitment, worlds
from .contract import (HERE, OLD, Exhausted, Invalid, decode, digest, pack, read, save, schedule,
                       seal, valid_state, validate_proposal)
from .settings import WALL_SECONDS


class Broker:
    def __init__(self, n, world):
        self.n, self.world = n, world
        self.events, self.seen = [], set()
        self.closed = False

    def handle(self, raw):
        if self.closed:
            raise Invalid("closed trial")
        msg = {"invalid_frame_sha256": digest(raw)}
        try:
            if len(raw) > 8192:
                raise Exhausted("frame")
            msg = decode(raw)
            if type(msg) is not dict or len(msg) != 1:
                raise Invalid("one action")
            if "submit" in msg or "stop" in msg:
                self.closed = True
                if "submit" in msg:
                    validate_proposal(msg["submit"], self.n)
                elif msg["stop"] not in ("no_fit", "resource_exhausted"):
                    raise Invalid("invalid stop")
                reply = {}
            elif len(self.events) >= 39:
                self.closed = True
                raise Exhausted("requests")
            elif "observe" in msg:
                s = msg["observe"]
                if len(self.seen) >= 32:
                    raise Exhausted("observations")
                if not valid_state(s, self.n) or s in self.seen:
                    raise Invalid("bad observation")
                self.seen.add(s)
                reply = {"population": population(self.world, s)}
            else:
                raise Invalid("unknown operation")
        except (ValueError, RecursionError) as exc:
            reply = {"error": "resource_exhausted" if isinstance(exc, Exhausted) else "invalid_input"}
        if len(self.events) >= 39 and not self.closed:
            self.closed = True
            reply = {"error": "resource_exhausted"}
        if self.closed:
            reply["frozen_sha256"] = digest(pack(msg))
        self.events.append({"request": msg, "response": reply})
        return reply


def deadline(signum, frame):
    raise TimeoutError("investigator wall cap")


def trial(condition, world, stage, journal):
    name, n, seed, arm = condition
    broker = Broker(n, world)
    started = time.monotonic()
    stats = None
    with tempfile.TemporaryFile() as err, subprocess.Popen(
            [sys.executable, "-E", "-s", "-B", "policy.py", arm, str(n), seed],
            cwd=stage, env={"LC_ALL": "C"}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=err) as process:
        original = signal.signal(signal.SIGALRM, deadline)
        signal.alarm(WALL_SECONDS)
        failure = None
        try:
            while not broker.closed:
                line = process.stdout.readline(8194)
                if not line:
                    break
                reply = broker.handle(line.rstrip(b"\n"))
                journal.write(pack(broker.events[-1])+b"\n")
                journal.flush()
                process.stdin.write(pack(reply)+b"\n")
                process.stdin.flush()
            code = process.wait()
            err.seek(0)
            raw = err.read()
            if code == 0:
                stats = decode(raw)
            elif code in (-signal.SIGKILL, -signal.SIGXCPU) or b"MemoryError" in raw:
                failure = f"process_limit:{code}"
            else:
                raise RuntimeError(f"{condition}: child exit {code}: {raw!r}")
        except TimeoutError:
            process.kill()
            process.wait()
            failure = "wall_limit"
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, original)
        if failure:
            if not broker.closed:
                broker.handle(pack({"stop": "resource_exhausted"}))
                journal.write(pack(broker.events[-1])+b"\n")
            stats = dict(attempts=None, work=None, contrasts=None, exhausted=failure, rss=None)
    if not broker.closed:
        raise Invalid("child exited without terminal decision")
    runtime = dict(condition=condition, wall_seconds=time.monotonic()-started,
                   child_peak_rss_kib=stats.pop("rss"))
    return dict(condition=condition, events=broker.events, **stats), runtime


def collect(private, directory):
    directory.mkdir(exist_ok=False)
    save(directory/"commitment.json", commitment(private))
    if read(directory/"commitment.json") != read(HERE/"evidence/commitment.json"):
        raise Invalid("allocation commitment")
    rules = worlds(private)
    timings, rows = [], []
    with tempfile.TemporaryDirectory() as folder, (directory/"frozen.jsonl").open("xb") as output:
        stage = Path(folder)
        for src in [HERE/"policy.py", HERE/"settings.py", OLD/"baseline.py",
                    OLD/"packet/client.py", OLD/"packet/measure.py"]:
            shutil.copyfile(src, stage/src.name)
        for index, condition in enumerate(schedule()):
            with (directory/f"journal-{index:03}.jsonl").open("xb") as journal:
                row, runtime = trial(condition, rules[condition[0]], stage, journal)
            rows.append(row)
            timings.append(runtime)
            output.write(pack(row)+b"\n")
            output.flush()
    save(directory/"freeze.json", seal(directory, rows))
    save(directory/"discovery_runtime.json", timings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("allocation", type=Path)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    collect(read(args.allocation), args.new_directory)
