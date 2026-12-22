#!/usr/bin/env python3
"""restructure-snapshot-naming.py: one-shot fix for the snapshot-task naming
collision in PLAYBOOK.md ("Snapshot-task scope/schedule collisions").
Replaces restructure-snapshot-naming.sh (REST, removed in TrueNAS 26.04;
GAPS.md §4.4). Applied to saratoga in 2026-05; kept so a rebuild can
re-apply it.

What it does:
  - Snapshot task 6 (tank recursive): schema -> auto-tank-%Y-%m-%d_%H-%M,
    schedule minute -> 0 (the 02:05 offset was the original workaround).
  - Snapshot task 7 (media recursive): schema -> auto-media-%Y-%m-%d_%H-%M.
  - Replication tasks 1 (tank) and 2 (media): also_include_naming_schema =
    ["auto-%Y-%m-%d_%H-%M"]. Task 1 still needs it: the per-child tasks
    (e.g. hourly tank/active) use that schema.

Idempotent: fields already at their target are skipped. Dry run by default;
pass --apply to write.

Usage:
    set -a; . ~/.config/saratoga/env; set +a
    bin/.venv/bin/python3 bin/restructure-snapshot-naming.py [--apply]
"""
import argparse
import sys

from saratoga_api import SaratogaAPIError, connect

OLD_SCHEMA = "auto-%Y-%m-%d_%H-%M"

# (namespace, id, field, wanted value). "schedule.minute" is nested and
# has to be sent as the whole schedule object.
CHANGES = [
    ("pool.snapshottask", 6, "naming_schema", "auto-tank-%Y-%m-%d_%H-%M"),
    ("pool.snapshottask", 6, "schedule.minute", "0"),
    ("pool.snapshottask", 7, "naming_schema", "auto-media-%Y-%m-%d_%H-%M"),
    ("replication", 1, "also_include_naming_schema", [OLD_SCHEMA]),
    ("replication", 2, "also_include_naming_schema", [OLD_SCHEMA]),
]


def get(c, ns: str, id_: int) -> dict:
    return c.call(f"{ns}.get_instance", id_)


def current_value(obj: dict, field: str):
    for part in field.split("."):
        obj = obj[part]
    return obj


def update_payload(obj: dict, field: str, want) -> dict:
    if field == "schedule.minute":
        return {"schedule": {**obj["schedule"], "minute": want}}
    return {field: want}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry run)")
    args = ap.parse_args()

    pending = 0
    try:
        with connect() as c:
            for ns, id_, field, want in CHANGES:
                obj = get(c, ns, id_)
                cur = current_value(obj, field)
                if cur == want:
                    print(f"  [{ns} id={id_}] {field} already {want!r} (skip)")
                    continue
                pending += 1
                print(f"  [{ns} id={id_}] {field}: {cur!r} -> {want!r}")
                if args.apply:
                    new = c.call(f"{ns}.update", id_, update_payload(obj, field, want))
                    print(f"      now {current_value(new, field)!r}")
    except SaratogaAPIError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    if pending and not args.apply:
        print(f"\nDry run: {pending} change(s) pending. Re-run with --apply to write.")
    elif not pending:
        print("\nNothing to do; saratoga already matches.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
