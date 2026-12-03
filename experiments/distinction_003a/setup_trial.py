"""Freeze a future trial's setup before allocating its private instance."""
import argparse
from pathlib import Path
from .wire import ROOT, digest, pack

PUBLIC = ("client.py","measure.py","CONTRACT.md","PROMPT.md")


def specification(packet, model, settings):
    if not model.strip() or not settings.strip():
        raise ValueError("record the actual model identifier and decoding settings")
    hashes = {name:digest((packet/name).read_bytes()) for name in PUBLIC}
    if hashes != {name:digest((ROOT/"packet"/name).read_bytes()) for name in PUBLIC}:
        raise ValueError("packet differs from published version")
    sources = ("PROTOCOL.md","wire.py","setup_trial.py","model_session.py","evaluator/service.py",
               "evaluator/worlds.py","evaluator/score.py","independent.py","guest.sh","preflight.sh")
    return {"contract":"003A/1","model_version":model,"decoding_settings":settings,
            "packet_sha256":hashes,"operator_files_sha256":{f:digest((ROOT/f).read_bytes()) for f in sources},
            "shell":"guest-only","network":"none","max_wall_seconds":900,"scratch_mib":32,
            "cpu":1,"memory_mib":256,"pids":64,"queries":32,"terminal_attempts":1}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet",type=Path)
    parser.add_argument("model")
    parser.add_argument("settings")
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    if sorted(p.name for p in args.packet.iterdir())!=sorted(PUBLIC):
        parser.error("exported packet file inventory mismatch")
    data = pack(specification(args.packet,args.model,args.settings))+b"\n"
    with args.output.open("xb") as handle:
        handle.write(data)
    print(digest(data))
