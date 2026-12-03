"""Investigator-side client for the single-trial population oracle."""
import argparse
import json
import os
import socket


def request(message):
    raw = json.dumps(message, separators=(",", ":")).encode() + b"\n"
    with socket.socket(socket.AF_UNIX) as conn:
        conn.settimeout(10)
        conn.connect(os.environ.get("ORACLE_SOCKET", "/channel/oracle.sock"))
        conn.sendall(raw)
        with conn.makefile("rb") as stream:
            return json.loads(stream.readline(8193))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("observe", "submit", "stop"))
    parser.add_argument("value")
    args = parser.parse_args()
    value = args.value
    if args.action == "submit":
        with open(value, encoding="utf8") as handle:
            value = json.load(handle)
    print(json.dumps(request({args.action: value})))
