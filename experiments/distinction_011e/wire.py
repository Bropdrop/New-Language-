from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORIG = HERE / "evidence"


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"))+"\n").encode()


def save(folder, name, obj):
    (folder/name).write_bytes(encode(obj))


def read(folder, name):
    return json.loads((folder/name).read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def manifest(base, names):
    return "".join(f"{digest((base/name).read_bytes())}  {name}\n" for name in sorted(names))
