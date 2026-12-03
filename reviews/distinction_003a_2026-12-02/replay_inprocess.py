"""Reviewer-only regeneration when this host prohibits Unix sockets.

This invokes the archived deterministic discovery function with an explicit
in-process population callback to the archived persistent broker. It does not
test socket transport, process isolation, child resource caps, or model blinding.
It changes no archived code and creates no fresh or private trial allocation.
"""

import argparse
import importlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "experiments/distinction_003a"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ARCHIVE / "packet"))


def regenerate(destination):
    baseline = importlib.import_module("experiments.distinction_003a.baseline")
    service = importlib.import_module("experiments.distinction_003a.evaluator.service")
    worlds = importlib.import_module("experiments.distinction_003a.evaluator.worlds")
    pilot = importlib.import_module("experiments.distinction_003a.pilot")
    wire = importlib.import_module("experiments.distinction_003a.wire")
    destination.mkdir(parents=True, exist_ok=False)
    records = []
    for trial, world in worlds.pilot_worlds().items():
        for arm in ("guided", "random"):
            with TemporaryDirectory() as temporary:
                private = Path(temporary) / "instance"
                service.initialize(private, world)
                meter = baseline.Meter({key: 0 for key in (
                    *baseline.LIMITS, "partner_tests", "witness_tests")})
                attempts = []

                def observe(state):
                    reply = service.respond(private, wire.pack({"observe": state}))
                    if set(reply) != {"population"}:
                        raise RuntimeError("unexpected population reply")
                    return reply["population"]

                try:
                    decision = baseline.discover(arm, observe, meter, attempts)
                except baseline.Limit:
                    decision = {"stop": "resource_exhausted"}
                reply = service.respond(private, wire.pack(decision))
                if "frozen_sha256" not in reply:
                    raise RuntimeError("missing frozen decision receipt")
                records.append({"trial": trial, "arm": arm,
                                "discovery_work": dict(meter),
                                "fit_attempts": attempts,
                                "events": service.transcript(private)})
    wire.save(destination / "frozen.jsonl", records)
    wire.save(destination / "freeze.json", pilot.seal(destination))
    for filename in ("frozen.jsonl", "freeze.json"):
        if (destination / filename).read_bytes() != (ARCHIVE / "evidence" / filename).read_bytes():
            raise RuntimeError("byte mismatch: " + filename)
    print("All 12 deterministic transcripts and freeze hashes match byte for byte.")
    print("Reviewer in-process adapter; transport and isolation were not replayed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    regenerate(parser.parse_args().destination)
