#!/usr/bin/env bash
# Probe kernel-observed limits, not merely the resource settings requested from Docker.
set -euo pipefail
docker exec -i "$1" python - <<'PY'
import json, os, sys
from pathlib import Path
cg = Path("/sys/fs/cgroup")
memory = (cg/"memory.max").read_text().strip()
pids = (cg/"pids.max").read_text().strip()
cpu, period = (cg/"cpu.max").read_text().split()
limits = {"memory_max":memory,"pids_max":pids,"cpu_quota":cpu,"cpu_period":period}
print(json.dumps(limits,sort_keys=True),flush=True)
ok = (memory!="max" and int(memory)<=268435456 and pids!="max" and int(pids)<=64
      and cpu!="max" and int(cpu)<=int(period))
if not ok:
    sys.exit("Guest aggregate limits are unavailable. Keep the investigator disconnected.")
assert os.getuid()==65534 and os.listdir("/sys/class/net")==["lo"]
assert sorted(os.listdir("/packet"))==["CONTRACT.md","PROMPT.md","client.py","measure.py"]
assert os.listdir("/channel")==["oracle.sock"] and not Path("/var/run/docker.sock").exists()
assert os.statvfs("/work").f_blocks*os.statvfs("/work").f_frsize<=32*1024*1024
PY
