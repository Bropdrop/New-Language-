"""Frozen deployment arms and itemized reference-machine tariff."""
ARMS=("learned","raw","matched0","matched1","matched2","matched3","source_free","free_probe_map",
      "learned_direct","raw_direct","overlap_direct","topology_only")
LABEL_FREE=("source_free","free_probe_map","overlap_direct","topology_only")
RAW=("raw","raw_direct")
DIRECT=("learned_direct","raw_direct","overlap_direct","topology_only")
BAYES=tuple(a for a in ARMS if a not in DIRECT)
SOURCE_FITS=tuple(a for a in ARMS if a not in LABEL_FREE and a not in RAW)
COMMON=("contract.py","allocation.py","run.py","target.py","invoice.py","verify.py","independent.py","replay.py","controls.py")
# The same science broker, certifier and replay source budget is charged to every independent deployment.
def modules(arm):
    extra=["wire.py","distribution.py","policy.py"]  # shared public semantics and world service dependencies
    if arm in SOURCE_FITS:
        extra.append("source.py")
    return COMMON+tuple(extra)
