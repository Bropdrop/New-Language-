from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EVIDENCE = HERE / "evidence"


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"))+"\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def save(folder, name, obj):
    (folder/name).write_bytes(encode(obj))


def read(folder, name):
    return json.loads((folder/name).read_bytes())


def need(test, message):
    if not test:
        raise ValueError(message)


def stamp(folder, names):
    return {name:digest((folder/name).read_bytes()) for name in names}
