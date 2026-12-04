"""Offline conformance only, using an ephemeral TSA. No real custody authority or family data."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .timed import file_digest, qualified_freeze, timeline, verified_time
from .wire import require, save


def openssl(*args):
    subprocess.run(["openssl",*map(str,args)],capture_output=True,check=True,timeout=30)


def checks():
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        cert,key,config = d/"tsa.pem",d/"key.pem",d/"tsa.cnf"
        openssl("req","-new","-x509","-newkey","rsa:2048","-nodes","-days","1",
                "-subj","/CN=006C ephemeral conformance TSA",
                "-addext","extendedKeyUsage=critical,timeStamping","-keyout",key,"-out",cert)
        (d/"serial").write_text("01\n")
        config.write_text(f"""[tsa]
default_tsa = test
[test]
serial = {d}/serial
signer_cert = {cert}
signer_key = {key}
signer_digest = sha256
default_policy = 1.2.3.4.5
digests = sha256
ess_cert_id_alg = sha256
""")
        def stamp(artifact,name):
            query = d/"message.tsq"
            openssl("ts","-query","-data",artifact,"-sha256","-cert","-out",query)
            openssl("ts","-reply","-config",config,"-queryfile",query,"-out",d/(name+".tsr"))
        manifest = qualified_freeze()
        stamp(manifest,"design")
        r = dict(qualification_sha256=file_digest(manifest),design_token_sha256=file_digest(d/"design.tsr"))
        save(d/"reservation.json",r)
        stamp(d/"reservation.json","reservation")
        require(len(timeline("submit",d,cert,r))==2,"reservation chronology")
        save(d/"submissions.json",["synthetic transcript"])
        stamp(d/"submissions.json","submissions")
        receipt = dict(reservation_token_sha256=file_digest(d/"reservation.tsr"),
                       submission_token_sha256=file_digest(d/"submissions.tsr"))
        save(d/"release.json",receipt)
        stamp(d/"release.json","release")
        require(len(timeline("score",d,cert,r,receipt))==4,"release chronology")
        failed = {}
        def reject(name,operation):
            try:
                operation()
            except ValueError as exc:
                failed[name] = str(exc)
            else:
                raise AssertionError("invalid timestamp accepted")
        reject("token_for_different_payload",lambda:verified_time(d/"release.json",d/"submissions.tsr",cert))
        reject("unbound_submission_token",lambda:timeline("score",d,cert,r,dict(receipt,submission_token_sha256="")))
        (d/"release.tsr").unlink()
        reject("missing_release_timestamp",lambda:timeline("score",d,cert,r,receipt))
    return dict(verified_synthetic_stages=4,rejections=failed,independent_families=0)
