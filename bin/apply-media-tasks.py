#!/usr/bin/env python3
"""apply-media-tasks.py: create the media snapshot + replication tasks on
saratoga. Mirrors the tank task pattern. Replaces apply-media-tasks.sh
(REST, removed in TrueNAS 26.04; GAPS.md §4.4).

Dry run by default: it prints what it would create and changes nothing.
Pass --apply to create the tasks.

Refuses to run if saratoga already has a snapshot task on dataset `media`
or a replication task with the template's name. The old script would have
created duplicates; this one checks first.

Templates:
    configs/templates/snapshot-task-media.json
    configs/templates/replication-task-media.json  (SNAPSHOT_TASK_ID is
        replaced with the new snapshot task's id)

Usage:
    set -a; . ~/.config/saratoga/env; set +a
    bin/.venv/bin/python3 bin/apply-media-tasks.py            # dry run
    bin/.venv/bin/python3 bin/apply-media-tasks.py --apply
Then run bin/.venv/bin/python3 bin/dump-saratoga-config.py and commit configs/.
"""
import argparse
import json
import sys
from pathlib import Path

from saratoga_api import SaratogaAPIError, connect

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = REPO_ROOT / "configs" / "templates"


def load_templates(snap_id_placeholder: int = 0):
    snap = json.loads((TEMPLATES / "snapshot-task-media.json").read_text())
    repl_text = (TEMPLATES / "replication-task-media.json").read_text()
    repl = json.loads(repl_text.replace("SNAPSHOT_TASK_ID", str(snap_id_placeholder)))
    return snap, repl


def conflicts(c, snap: dict, repl: dict) -> list[str]:
    found = []
    for t in c.call("pool.snapshottask.query", [["dataset", "=", snap["dataset"]]]):
        found.append(f"snapshot task id={t['id']} already covers dataset '{t['dataset']}'")
    for t in c.call("replication.query", [["name", "=", repl["name"]]]):
        found.append(f"replication task id={t['id']} already named '{t['name']}'")
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="create the tasks (default: dry run)")
    args = ap.parse_args()

    snap, repl = load_templates()
    try:
        with connect() as c:
            existing = conflicts(c, snap, repl)
            if existing:
                print("Refusing: these tasks already exist on saratoga:")
                for line in existing:
                    print(f"  - {line}")
                return 1

            if not args.apply:
                print("Dry run. Would create:")
                print(f"  snapshot task: dataset={snap['dataset']} recursive={snap['recursive']} "
                      f"schema={snap['naming_schema']} at {snap['schedule']['hour']}:"
                      f"{snap['schedule']['minute'].zfill(2)}")
                print(f"  replication task: '{repl['name']}' -> {repl['target_dataset']}")
                print("Re-run with --apply to create them.")
                return 0

            print("=== 1. Create media periodic snapshot task ===")
            snap_task = c.call("pool.snapshottask.create", snap)
            snap_id = snap_task["id"]
            print(f"  -> snapshot task id: {snap_id}")

            print("=== 2. Create media replication task ===")
            _, repl = load_templates(snap_id)
            repl_task = c.call("replication.create", repl)
            print(f"  -> replication task id: {repl_task['id']}")
    except SaratogaAPIError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print()
    print("Replication runs automatically after each snapshot. To seed now, see")
    print("PLAYBOOK.md section 8 (first seed needs a parent snapshot), then:")
    print(f"  bin/saratoga-api replication.run {repl_task['id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
