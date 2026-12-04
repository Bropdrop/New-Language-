"""Deterministic operation and storage proxies for a fleet of finite decision services."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTH = (9,17,13,17)
NPROGRAMS = 128 + 729*8 + 720*2 + 729*20


def record_bits(obj):
    return 8*len((json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode())


def quote(arm, design, sessions, receipts):
    raw = arm == "raw"
    result = {}
    files = ["broker.py", "world.py", "tariff.py", "raw.py"]
    if not raw:
        files += ["worker.py", "portfolio.py", "certifier.py"]
    result["deployment_source_bytes"] = sum((HERE/name).stat().st_size for name in files)
    # Source billed per byte; every persistent data bit separately.
    result["library_build"] = 0 if raw else sum(design["library_work"].values())
    result["library_storage"] = 0 if raw else design["library_bytes"]*8
    # Independent certification builds a second numerical catalogue. Census its row-level primitives.
    result["checker_build"] = 0 if raw else (64 + 729*(126+64*6+729-64) + 64*6 + 720*64*6
                                               + NPROGRAMS*64)
    result["checker_storage"] = 0 if raw else 8*design["library_bytes"]
    result.update(observations=0, search=0, checking=0, installation=0, delivery=0, service=0,
                  decisions=0)
    served = bits = 0
    for trial, receipt in zip(sessions, receipts, strict=True):
        rows = trial["rows"]
        s = trial["submission"]
        result["observations"] += len(rows)*39
        result["decisions"] += 1
        result.setdefault("worker_index_load_bytes",0)
        if not raw:
            result["worker_index_load_bytes"] += design["library_bytes"]
        if not raw:
            result["search"] += sum(s["work"].values())
            result["checking"] += sum(receipt["work"].values())
            result["delivery"] += record_bits({k:v for k,v in s.items() if k != "work"})
        use_raw = raw or (arm == "fallback" and receipt["withheld"])
        if use_raw:
            result["checking"] += 2*64  # write observations and compare all cells
            result["installation"] += 64
            result["delivery"] += 64
            result["service"] += 256*8  # six input bits, lookup, output
            bits += 64
        elif receipt["exact_program"]:
            f,m,r = s["program"]
            result["installation"] += WIDTH[f]
            bits += WIDTH[f]
            for x in range(64):
                measurement = (6,6,6+3*x.bit_count(),7+x.bit_count())[f]
                result["service"] += 4*(7+measurement+1)  # six pins, output, readout
        else:
            continue
        served += 1
    return dict(components=result,total=sum(result.values()),installed_bits=bits,
                service_calls=served*256,served=served,tasks=len(sessions))
