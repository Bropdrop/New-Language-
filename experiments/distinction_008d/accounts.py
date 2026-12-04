"""Preregistered tick tariff. The 008C comparison retains the same primitive and durability prices."""
from pathlib import Path
from experiments.distinction_008c.statements import GRANT,RECEIPT

HERE = Path(__file__).resolve().parent


def invoice(profile,measurement,auth,reservation,reference):
    costs = dict(reference["security"])
    events,cache,compact,shared = (bit=="1" for bit in profile)
    sites = 256
    boundaries = 2*sites
    receipt_size = 71 if compact else RECEIPT.size+64
    code = ("PROTOCOL.md","gate.py","image.py","worker.py","receipt.py")
    costs["fleet_software"] += 8*sum((HERE/n).stat().st_size for n in code)
    # The consumer still imports the original receipt checker; retain its client charge.
    costs["client_software"] += sites*8*sum((HERE/n).stat().st_size for n in ("receipt.py","worker.py"))
    costs["runtime_measurement"] = measurement["file_hash_work"]+measurement["manifest_work"]
    costs["lease_service"] = (96*measurement.get("lease_attempts",0)+32*measurement.get("lease_checks",0)
                              +8*measurement.get("held_at_check",0))
    handles = measurement.get("lease_attempts",0)
    costs["lease_state_setup_and_close"] = handles*(8*(32+32+8)+64)
    # Namespace binding, index and key probes on every opening, order, and decision.
    costs["namespace"] = 8*96+64*779
    costs["db_reserved_storage_and_state"] = 8*(reservation//(2 if shared else 1)+512)
    costs["signatures"] -= (boundaries-auth["grant_verifies"])*4096
    # Do not remove any legacy scope, result or message-hashing work on cache hits.
    costs["attestation_service"] = 0
    if cache:
        stored = 32+32+GRANT.size
        costs["attestation_service"] = (boundaries*128+auth["grant_verifies"]*(8*stored+256)
                                        +stored*auth["retained_claim_sites"])
    traffic = reference["signed_bytes_transmitted"]-boundaries*(RECEIPT.size+64-receipt_size)
    costs["traffic"] = 8*traffic
    costs["buffers_parse"] = 10*traffic
    costs["log_retention"] = sum((2*receipt_size+32+32+32*compact)*i+3*32 for i in range(1,sites+1))
    costs["context_reconstruction"] = 256*boundaries if compact else 0
    security = sum(costs.values())
    return {"charges":costs,"security":security,"signed_bytes":traffic,"total":reference["original_shared"]+security,
            "minus_price":security-reference["incremental_budget_to_tie"],
            "cold_owner_security":security+(4*reservation if shared else 0)}
