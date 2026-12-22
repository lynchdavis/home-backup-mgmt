#!/usr/bin/env python3
"""saratoga_api.py: the one way this repo talks to saratoga's TrueNAS API.

TrueNAS removes the /api/v2.0 REST layer in 26.04 (GAPS.md §4.4). Every
caller here uses JSON-RPC 2.0 over WebSocket through the official
`truenas_api_client` library instead, via this module:

  - Python scripts under the bin/.venv interpreter import it:
        from saratoga_api import connect
        with connect() as c:
            c.call("replication.query")
  - Everything else (bin/tourbillon under system python3, shell, a human at
    a prompt) runs the CLI wrapper bin/saratoga-api, which runs this file
    under bin/.venv:
        bin/saratoga-api replication.query
        bin/saratoga-api replication.run 2
        bin/saratoga-api --job replication.run 2      # wait for the job
        bin/saratoga-api pool.snapshot.create '{"dataset":"media","name":"x","recursive":true}'

CLI output is JSON on stdout in the library's ejson encoding. Datetimes come
out as {"$date": <ms since epoch>}, the same shape REST returned, so callers
that read REST output need no change.

Env:
  TRUENAS_API_TOKEN   required; source ~/.config/saratoga/env
  SARATOGA_WS_URI     optional; default wss://192.168.0.60/api/current
                      (the private 10 GbE link). SARATOGA_API_URL, the old
                      REST URL, is ignored.

Auth: the client is pinned to TS-25.10.3.1 (bin/requirements.txt). That
version predates the SCRAM/PLAIN split of TrueNAS 26+, so login is the
one-argument auth.login_with_api_key(key). At the 26.04 upgrade, re-pin the
client and update login() below. It's the only place that needs to change.
"""
import argparse
import json
import os
import sys
from contextlib import contextmanager

DEFAULT_URI = "wss://192.168.0.60/api/current"


class SaratogaAPIError(RuntimeError):
    pass


def _uri() -> str:
    return os.environ.get("SARATOGA_WS_URI") or DEFAULT_URI


def login(client, token: str) -> None:
    if not client.call("auth.login_with_api_key", token):
        raise SaratogaAPIError("TrueNAS rejected the API key")


@contextmanager
def connect(call_timeout: float = 30):
    """Authenticated client. Raises SaratogaAPIError on missing token or
    rejected key; connection errors propagate from the library."""
    from truenas_api_client import Client  # only in bin/.venv

    token = os.environ.get("TRUENAS_API_TOKEN")
    if not token:
        raise SaratogaAPIError(
            "TRUENAS_API_TOKEN not set (source ~/.config/saratoga/env)"
        )
    # Self-signed cert on saratoga, same trust model as the old curl -k.
    with Client(uri=_uri(), verify_ssl=False, call_timeout=call_timeout) as c:
        login(c, token)
        yield c


def _parse_param(raw: str):
    """CLI params are JSON (so 2 is an int, "x" a string, {...} a dict);
    a bare word that isn't valid JSON is taken as a string."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="saratoga-api",
        description="Call a TrueNAS middleware method on saratoga over WebSocket.",
    )
    ap.add_argument("--job", action="store_true",
                    help="method starts a job: wait for it and print its result")
    ap.add_argument("--timeout", type=float, default=30,
                    help="per-call timeout in seconds (default 30)")
    ap.add_argument("method", help="e.g. replication.query, replication.run")
    ap.add_argument("params", nargs="*", help="positional params, as JSON")
    args = ap.parse_args(argv)

    from truenas_api_client import ejson

    params = [_parse_param(p) for p in args.params]
    try:
        with connect(call_timeout=args.timeout) as c:
            kwargs = {"job": True} if args.job else {}
            result = c.call(args.method, *params, **kwargs)
    except SaratogaAPIError as e:
        print(f"saratoga-api: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # connection refused, ClientException, timeout...
        print(f"saratoga-api: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print(ejson.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
