"""Operator-side persistent population oracle. The socket carries a single JSON request per connection."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socketserver
import sqlite3
import threading

from ..setup_trial import specification
from ..wire import ROOT, Exhausted, Invalid, decode, digest, pack, read, save, state, validate
from .worlds import pilot_worlds, population


def initialize(directory, world):
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    save(directory/"world.json", world)
    with sqlite3.connect(directory/"trial.db") as db:
        db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, request BLOB, response BLOB, terminal INTEGER)")


def fresh(directory, registry, setup_path):
    setup = read(setup_path)
    if setup != specification(ROOT/"packet",setup["model_version"],setup["decoding_settings"]):
        raise Invalid("frozen setup differs from evaluator or public packet")
    if Path(directory).exists():
        raise Invalid("session directory already exists")
    # One registry for all future trials, including abandoned allocations.
    excluded = {w["table"] for w in pilot_worlds().values() if w["kind"] == "table4"}
    # The identity regression also has a four-cell truth table.
    for offset in range(4):
        excluded.add(sum(((i >> offset) & 1) << i for i in range(16)))
    for offset in (0,1):
        def known_rule(mask):
            a,b,c = [(mask >> (offset+j)) & 1 for j in range(3)]
            return a ^ (b | c)
        excluded.add(sum(known_rule(i) << i for i in range(16)))
    for offset in range(3):
        excluded.add(sum((((i >> offset) ^ (i >> (offset+1))) & 1) << i for i in range(16)))
    with sqlite3.connect(registry, isolation_level=None) as db:
        db.execute("CREATE TABLE IF NOT EXISTS issued (rule INTEGER PRIMARY KEY)")
        db.execute("BEGIN IMMEDIATE")
        used = excluded | {row[0] for row in db.execute("SELECT rule FROM issued")}
        available = [r for r in range(65536) if r not in used]
        if not available:
            raise Exhausted("fresh table pool exhausted")
        rule = secrets.choice(available)
        db.execute("INSERT INTO issued VALUES (?)", (rule,))
        db.commit()
    world = {"kind":"table4","table":rule}
    initialize(directory,world)
    salt = secrets.token_hex(32)
    save(Path(directory)/"salt.json",salt)
    (Path(directory)/"setup.json").write_bytes(setup_path.read_bytes())
    save(Path(directory)/"commitment.json",{"sha256":digest(bytes.fromhex(salt)+pack(world)),
                                           "setup_sha256":digest(setup_path.read_bytes())})


def transcript(directory):
    with sqlite3.connect(Path(directory)/"trial.db") as db:
        return [{"request": decode(q), "response": decode(a)} for q, a in
                db.execute("SELECT request,response FROM events ORDER BY seq")]


def respond(directory, raw):
    with sqlite3.connect(directory/"trial.db") as db:
        db.execute("BEGIN IMMEDIATE")
        history = db.execute("SELECT request,response,terminal FROM events ORDER BY seq").fetchall()
        if history and history[-1][2]:
            return {"error": "closed"}
        terminal = False
        try:
            if len(raw) > 8192:
                raise Exhausted("frame limit")
            message = decode(raw)
            if type(message) is not dict or len(message) != 1:
                raise Invalid("one action required")
            action, value = next(iter(message.items()))
            if len(history) == 39 and action not in ("stop","submit"):
                terminal = True
                raise Exhausted("request limit")
            if action == "observe":
                queried = {decode(q)["observe"] for q, a, _ in history if "population" in decode(a)}
                if len(queried) >= 32:
                    raise Exhausted("observation limit")
                if not state(value) or value in queried:
                    raise Invalid("expected new twelve-cell state")
                answer = {"population": population(read(directory/"world.json"), value)}
            elif action in ("submit", "stop"):
                terminal = True
                if action == "submit":
                    validate(value)
                elif value not in ("no_fit", "resource_exhausted"):
                    raise Invalid("invalid stop reason")
                answer = {"frozen_sha256": digest(pack(message))}
            else:
                raise Invalid("unsupported operation")
        except (ValueError, RecursionError, Exhausted) as exc:
            if "message" not in locals():
                message = {"invalid_frame_sha256": digest(raw)}
            answer = {"error": "resource_exhausted" if isinstance(exc, Exhausted) else "invalid_input"}
            if terminal:
                answer["frozen_sha256"] = digest(pack(message))
        if len(history) == 39 and not terminal:
            terminal = True
            answer = {"error":"resource_exhausted","frozen_sha256":digest(pack(message))}
        db.execute("INSERT INTO events(request,response,terminal) VALUES (?,?,?)",
                   (pack(message), pack(answer), terminal))
        return answer


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        raw = self.rfile.readline(8194)
        answer = respond(self.server.directory, raw.removesuffix(b"\n"))
        self.wfile.write(pack(answer) + b"\n")


@contextmanager
def server(directory, socket_path):
    endpoint = Path(socket_path)
    with socketserver.UnixStreamServer(str(endpoint), Handler) as service:
        service.directory = Path(directory)
        # Only the dedicated channel directory should be mounted in the guest.
        endpoint.chmod(0o666)
        try:
            yield service
        finally:
            endpoint.unlink(missing_ok=True)


@contextmanager
def background(directory, socket_path):
    with server(directory, socket_path) as service:
        thread = threading.Thread(target=service.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        try:
            yield
        finally:
            service.shutdown()
            thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    init = cmds.add_parser("fresh")
    init.add_argument("directory", type=Path)
    init.add_argument("registry", type=Path)
    init.add_argument("setup", type=Path)
    serve = cmds.add_parser("serve")
    serve.add_argument("directory", type=Path)
    serve.add_argument("socket")
    close = cmds.add_parser("close", help="operator closes an expired guest with no submission")
    close.add_argument("directory", type=Path)
    export = cmds.add_parser("export")
    export.add_argument("directory", type=Path)
    export.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "fresh":
        os.umask(0o077)
        fresh(args.directory, args.registry, args.setup)
    elif args.action == "serve":
        with server(args.directory, args.socket) as service:
            service.serve_forever()
    elif args.action == "close":
        answer = respond(args.directory, b'{"stop":"resource_exhausted"}')
        if "frozen_sha256" in answer:
            save(args.directory/"operator_close.json",{"event":len(transcript(args.directory)),
                                                      "reason":"investigator disconnected at expiry"})
        print(answer)
    else:
        events = transcript(args.directory)
        if not events or "frozen_sha256" not in events[-1]["response"]:
            parser.error("no frozen submission")
        with args.output.open("xb") as dest:
            dest.write(pack(events) + b"\n")
