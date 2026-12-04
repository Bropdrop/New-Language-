"""Machine-specific acquisition sensitivity for the live crypto packages on a Python platform."""
import json
import sqlite3
from importlib import metadata
from pathlib import Path


def observe():
    packages = {}
    for name in ("cryptography","cffi","pycparser"):
        data = metadata.distribution(name)
        files = [data.locate_file(p) for p in data.files if p.suffix!=".pyc" and data.locate_file(p).is_file()]
        packages[name] = {"version":data.version,"installed_files":len(files),"bytes":sum(p.stat().st_size for p in files)}
    extra = 8*sum(row["bytes"] for row in packages.values())
    return {"packages":packages,"sqlite_in_platform":sqlite3.sqlite_version,
            "once_per_fleet_extra_ticks":extra}


if __name__=="__main__":
    print(json.dumps(observe(),indent=2))
