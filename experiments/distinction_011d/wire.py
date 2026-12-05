from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n").encode()


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def put(folder,name,obj):
    (folder/name).write_bytes(encode(obj))


def digest(data):
    return sha256(data).hexdigest()


def stamp(folder):
    return {n:digest((folder/n).read_bytes()) for n in ("model.json","plans1.json","plans3.json")}


def need(test,reason):
    if not test:
        raise ValueError(reason)
