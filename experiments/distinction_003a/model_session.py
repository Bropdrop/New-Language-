"""Operator utilities. Export only the allowlisted packet to the investigator."""
import argparse
from pathlib import Path
import shutil

from .evaluator.score import run
from .evaluator.service import transcript
from .independent import match, replay
from .wire import ROOT, digest, pack, read
from .setup_trial import PUBLIC as PACKET, specification


def export_packet(destination):
    destination.mkdir()
    for name in PACKET:
        shutil.copyfile(ROOT/"packet"/name,destination/name)
        (destination/name).chmod(0o444)


def evaluate(directory, archive, usage_path, output):
    events = read(archive)
    match(events,transcript(directory),"operator's frozen export")
    match(events[-1]["response"].get("frozen_sha256"),digest(pack(events[-1]["request"])),"terminal receipt")
    world = read(directory/"world.json")
    salt = bytes.fromhex(read(directory/"salt.json"))
    setup = read(directory/"setup.json")
    match(setup,specification(ROOT/"packet",setup["model_version"],setup["decoding_settings"]),"trial setup")
    match(read(directory/"commitment.json"),{"sha256":digest(salt+pack(world)),
          "setup_sha256":digest((directory/"setup.json").read_bytes())},"instance and setup commitment")
    usage = read(usage_path)
    fields = {"model_version","experimental_model_calls","paid_inference_calls","input_tokens","output_tokens"}
    if set(usage)!=fields or not isinstance(usage["model_version"],str) or not usage["model_version"].strip():
        raise ValueError("identify the model and supply all four usage fields (null if unavailable)")
    match(usage["model_version"],setup["model_version"],"model identifier")
    for key in fields-{"model_version"}:
        if usage[key] is not None and (type(usage[key]) is not int or usage[key]<0):
            raise ValueError("invalid usage count")
    if any("population" in e["response"] for e in events) and usage["experimental_model_calls"]==0:
        raise ValueError("record actual model calls or null for unknown")
    records = [{"trial":"fresh","arm":"model","events":events}]
    result = run({"fresh":world},records)
    match(result,replay({"fresh":world},records),"fresh independent replay")
    operator_close = read(directory/"operator_close.json") if (directory/"operator_close.json").exists() else None
    if operator_close:
        match([operator_close["event"],events[-1]["request"]],[len(events),{"stop":"resource_exhausted"}],
              "operator timeout attribution")
    report = {"model_usage":usage,"investigator_endpoint_interactions":len(events)-int(bool(operator_close)),
              "operator_close":operator_close,"frozen_export_sha256":digest(archive.read_bytes()),
              "commitment":read(directory/"commitment.json"),"unsealed_world":world,"independent_replay":True,
              "evaluation":result}
    with output.open("xb") as handle:
        handle.write(pack(report)+b"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action",required=True)
    actions.add_parser("packet").add_argument("destination",type=Path)
    check = actions.add_parser("evaluate")
    for field in ("directory","archive","usage","output"):
        check.add_argument(field,type=Path)
    args = parser.parse_args()
    if args.action=="packet":
        export_packet(args.destination)
    else:
        evaluate(args.directory,args.archive,args.usage,args.output)
