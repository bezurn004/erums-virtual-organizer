"""Replay recorded NDJSON messages into the ingest service.

Sends each line of each file, in order, and waits for the reply before the
next one, the way the plugin does. Use it to test the back end without the
game.

    python tools/fake_client.py samples/*.ndjson
    python tools/fake_client.py --host 127.0.0.1 --port 47700 --fresh-ids samples/deneb-session.ndjson

--fresh-ids gives every message a new id, so the same file can be replayed
and stored again (otherwise repeats are acked but stored once).
Exit code 0 when every line was acked, 1 when any was nacked or unanswered.
"""

from __future__ import annotations

import argparse
import glob
import json
import socket
import sys
import time
import uuid


def replay(lines: list[str], host: str, port: int, fresh_ids: bool, timeout: float = 10.0):
    """Send lines and return a list of (line number, reply dict or None)."""
    results = []
    with socket.create_connection((host, port), timeout=timeout) as sock:
        f = sock.makefile("rb")
        for n, line in enumerate(lines, start=1):
            if fresh_ids:
                msg = json.loads(line)
                msg["id"] = f"{msg['id']}-{uuid.uuid4().hex[:8]}"
                msg["ts"] = int(time.time())
                line = json.dumps(msg)
            sock.sendall(line.encode("utf-8") + b"\n")
            reply_line = f.readline()
            results.append((n, json.loads(reply_line) if reply_line else None))
            if not reply_line:
                break
    return results


def read_lines(patterns: list[str]) -> list[str]:
    lines = []
    for pattern in patterns:
        paths = sorted(glob.glob(pattern)) or [pattern]
        for path in paths:
            with open(path, encoding="utf-8") as f:
                lines += [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", help="NDJSON files (globs are expanded)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=47700)
    ap.add_argument("--fresh-ids", action="store_true", help="give each message a new id and ts")
    args = ap.parse_args(argv)

    lines = read_lines(args.files)
    try:
        results = replay(lines, args.host, args.port, args.fresh_ids)
    except OSError as exc:
        print(f"Could not reach ingest at {args.host}:{args.port}: {exc}")
        return 1
    acked = sum(1 for _, r in results if r and "ack" in r)
    for n, reply in results:
        if not reply or "ack" not in reply:
            print(f"line {n}: {reply or 'no reply'}")
    print(f"{acked} of {len(lines)} messages acked")
    return 0 if acked == len(lines) else 1


if __name__ == "__main__":
    sys.exit(main())
