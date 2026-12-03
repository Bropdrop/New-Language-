"""Optional OS boundary probe, on a disposable identity fixture with no model."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import uuid

from .evaluator.service import background, initialize
from .model_session import export_packet
from .wire import ROOT

PROBE = """
import json, os, socket, sys
from pathlib import Path
sys.path.insert(0,'/packet')
from client import request
assert sorted(os.listdir('/packet')) == ['CONTRACT.md','PROMPT.md','client.py','measure.py']
assert os.listdir('/channel') == ['oracle.sock']
assert not Path('/workspace/New-Language-').exists() and not Path('/var/run/docker.sock').exists()
assert os.getuid() == 65534
assert os.listdir('/sys/class/net') == ['lo']
assert request({'observe':'101010101010'}) == {'population':6}
assert request({'rule':True}) == {'error':'invalid_input'}
assert 'frozen_sha256' in request({'submit':{'feature':[], 'prediction':[[1,'W']], 'witness':None}})
assert request({'observe':'000000000000'}) == {'error':'closed'}
print('packet, mounts, loopback-only network, population oracle and freeze passed')
"""


def main():
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        private, channel, packet = (tmp/s for s in ("private","channel","packet"))
        initialize(private,{"kind":"identity"})
        channel.mkdir()
        export_packet(packet)
        name = "distinction-probe-"+uuid.uuid4().hex[:12]
        with background(private,channel/"oracle.sock"):
            try:
                subprocess.run(["bash",str(ROOT/"guest.sh"),name,str(packet),str(channel)],check=True)
                subprocess.run(["docker","exec",name,"python","-c",PROBE],check=True)
                gate = subprocess.run(["bash",str(ROOT/"preflight.sh"),name])
                if gate.returncode:
                    raise SystemExit(gate.returncode)
            finally:
                subprocess.run(["docker","rm","-f",name],capture_output=True)


if __name__=="__main__":
    main()
