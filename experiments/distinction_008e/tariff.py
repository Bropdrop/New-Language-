"""Posted 008C prices. Distinct installed-platform and cold-application charges."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def invoice(meters, sizes, traces, items, reference, source_bytes, peer_bytes):
    def H(size):
        return size+64*((size+72)//64)

    refs = reference["security"]
    sites, orders, grants, transitions = 256, 266, 8, 512
    tx = 1+orders+transitions
    grant, cmd, receipt = 175, 110, 145
    traffic = orders*cmd+sites*grant+transitions*receipt
    # Worker, issuer validation, contract parsing and the complete receiver are delivered.
    charges = {"fleet_software":8*source_bytes,
               "client_software":8*sites*((HERE/"broker.py").stat().st_size+
                                (HERE.parent/"distinction_008d/worker.py").stat().st_size),
               "role_generation_provision_retire":refs["role_generation_provision_retire"],
               "repeat_semantic_issuance":refs["repeat_semantic_issuance"],
               "runtime_measurement":meters["image"]["sha_ticks"],
               "journal_io_and_checks":2*tx*8448,
               "signatures":4096*(grants+orders+transitions + orders+2*transitions + tx+tx-1),
               "traffic":8*traffic,"buffers_parse":10*traffic,
               "retained_grants_and_admin_evidence":8*(grants*grant+orders*cmd),
               "db_reserved_storage_and_state":8*(sum(sizes)+512),
               "state_checkpoint_hashing":meters["checkpoint"]["state_sha_ticks"],
               "state_checkpoint_serialization":10*meters["checkpoint"]["state_bytes"],
               "checkpoint_head_and_metadata":256*(128+96)+tx*256,
               "log_retention":sum(2*i*receipt*2+64*i+3*32 for i in range(1,sites+1)),
               "profile_enrollment":H(4+96+32+peer_bytes)+2*8448,
               "message_hashing":sum(2*(H(it["descriptor"])+H(it["packet"])+3*H(grant))
                                     +H(len(t)) for it,t in zip(items,traces,strict=True))+grants*H(grant)}
    sec = sum(charges.values())
    return {"charges":charges,"security":sec,"total":reference["original_shared"]+sec,
            "minus_price":sec-reference["incremental_budget_to_tie"],"signed_bytes":traffic}
