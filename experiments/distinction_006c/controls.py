"""Exercise real signature verification on synthetic custody records. No holdout families are allocated."""
from copy import deepcopy
from pathlib import Path
import subprocess
import tempfile

from .custody import ATTESTATIONS, NAMESPACE, PRINCIPAL, admission, novelty, release
from .wire import HERE, digest, frozen_design, read, require, save, validate_packet
from .verify import assess, witness


def checks():
    results = {}
    def reject(name,call):
        try:
            call()
        except (ValueError, FileNotFoundError) as exc:
            results[name] = str(exc) if isinstance(exc,ValueError) else "required record absent"
        else:
            raise ValueError(name+" incorrectly accepted")
    policy = read(HERE/"evidence"/"policy.json")
    reject("full_truth_in_learner_packet",lambda:validate_packet([[65535]*16]*2,True))
    reject("missing_family",lambda:validate_packet([[0]*16],True))
    reject("lifted_source",lambda:novelty([[0xaaaa]]))
    from experiments.distinction_006b.grid_verify import POINTS
    source_rule = read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"][0]
    reject("renamed_development_rule",lambda:novelty([[65535^source_rule]]))
    entry = policy["checkpoints"][0]["restart"]
    seq = tuple(x[0] for x in POINTS)
    from .verify import byte
    key = byte(seq)
    reject("changed_prediction",lambda:assess(entry,[[0]],[seq],[key],[witness(key)]))
    reject("invented_witness",lambda:assess(entry,[[]],[seq],[key],[[0,1]]))
    corrupt = list(seq)
    corrupt[1] ^= 1
    metric,_ = assess(entry,[[]],[tuple(corrupt)],[key],[None])
    require(metric["refuted"]==1 and metric["exact"]==0 and metric["lossless_bits"]==19,"reserved failure lost")
    results["fit_observations_fail_reserved"] = "refuted; charged header, tag and literal fallback"
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        private = d/"synthetic_key"
        subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-f",str(private)],check=True)
        trusted = d/"allowed_signers"
        trusted.write_text(PRINCIPAL+" "+private.with_suffix(".pub").read_text())
        def sign(name):
            path = d/name
            (d/(name+".sig")).unlink(missing_ok=True)
            subprocess.run(["ssh-keygen","-Y","sign","-f",str(private),"-n",NAMESPACE,str(path)],
                           capture_output=True,check=True)
        packet = [[0]*16,[255]*16]
        save(d/"observations.json",packet)
        opening = dict(salt="a"*64,families=[])
        reservation = dict(version=1,run_id="b"*64,design_sha256=frozen_design(),packet_sha256=digest(packet),
                           opening_sha256=digest(opening),attestations={k:True for k in ATTESTATIONS},
                           families=[dict(id=str(j)*64,tasks=16,realization_sha256="e"*64) for j in (1,2)])
        for key in ("custodian","provenance_record","freeze_publication_record","access_record","sampling_record"):
            reservation[key] = "synthetic conformance fixture only"
        save(d/"reservation.json",reservation)
        reject("unsigned_self_attestation",lambda:admission(d,trusted))
        sign("reservation.json")
        require(admission(d,trusted)==(reservation,packet),"valid test signature refused")
        wrong_key = d/"wrong_signers"
        wrong_key.write_text("")
        reject("untrusted_key",lambda:admission(d,wrong_key))
        modified = deepcopy(reservation)
        modified["attestations"]["family_independent_of_search"] = False
        save(d/"reservation.json",modified)
        reject("changed_signed_reservation",lambda:admission(d,trusted))
        sign("reservation.json")
        reject("disclosed_family_despite_signature",lambda:admission(d,trusted))
        submissions = []
        reject("premature_release",lambda:release(d,trusted,reservation,submissions))
        receipt = dict(stage="submissions_frozen_before_opening",submission_sha256=digest(submissions),
                       reservation_sha256=digest(reservation),freeze_publication_record="synthetic receipt")
        save(d/"release.json",receipt)
        sign("release.json")
        reject("substituted_submission_after_freeze",lambda:release(d,trusted,reservation,[1]))
        save(d/"opening.json",dict(salt="0"*64,families=[]))
        reject("changed_opening",lambda:release(d,trusted,reservation,submissions))
        # Positive round trip of the same interface that a real custodian would use.
        # These arbitrary functions and this ephemeral signer are deliberately public test fixtures.
        from .custody import orbit
        from .run import isolated_submission
        from .verify import score
        import hashlib
        used = {orbit(t) for t in read(HERE.parent/"distinction_006b"/"evidence"/"grid.json")["tables"]}
        chosen = []
        for t in range(65536):
            if all(any((t>>i ^ t>>(i^(1<<j)))&1 for i in range(16)) for j in range(4)):
                code = orbit(t)
                if code not in used:
                    chosen.append(t)
                    used.add(code)
                    if len(chosen)==32:
                        break
        tables = [chosen[:16],chosen[16:]]
        fixture_packet = [[byte(tuple((t>>j)&1 for j in range(16))) for t in fam] for fam in tables]
        fixture_opening = dict(salt="1"*64,families=[])
        (d/"realizations").mkdir()
        for meta,fam in zip(reservation["families"],tables,strict=True):
            identifier = meta["id"]
            fixture_opening["families"].append(dict(id=identifier,tables=fam))
            dossier = dict(id=identifier,tables_sha256=digest(fam),world_specification="synthetic",
                           independent_replay="synthetic",fidelity_certificate="synthetic",exposure_review="synthetic")
            path = d/"realizations"/(identifier+".json")
            save(path,dossier)
            meta["realization_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        reservation.update(packet_sha256=digest(fixture_packet),opening_sha256=digest(fixture_opening))
        save(d/"reservation.json",reservation)
        sign("reservation.json")
        save(d/"observations.json",fixture_packet)
        checked,observations = admission(d,trusted)
        submitted = isolated_submission(observations)
        receipt.update(reservation_sha256=digest(checked),submission_sha256=digest(submitted))
        save(d/"release.json",receipt)
        sign("release.json")
        save(d/"opening.json",fixture_opening)
        truth = release(d,trusted,checked,submitted)
        summary = score(policy,observations,submitted,truth,True)
        require(summary["family_count"]==2 and summary["reserved_bits"]==256,"incomplete custody replay")
        results["synthetic_custody_round_trip"] = "two artificial families; zero acceptance credit"
        submitted[0]["checkpoints"][0]["oracle"] = []
        reject("oracle_in_investigator_output",lambda:score(policy,observations,submitted,truth,True))
    return results
