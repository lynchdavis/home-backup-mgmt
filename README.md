# server-backups

Backup-system playbook and configuration for the saratoga (TrueNAS NAS) → kodiak (Debian + ZFS) backup setup.

**This is not a generic tool.** It is a targeted playbook for one specific home infrastructure: a single TrueNAS source, a single Debian backup host, a small known fleet of client machines. Configuration-as-code via TrueNAS API; UI is the operational view.

> **Adding a new linux / mac / windows host?** → [PLAYBOOK § Onboarding a new host](PLAYBOOK.md#onboarding-a-new-host-a2)

## Files

- **[PLAYBOOK.md](PLAYBOOK.md)** — the operational playbook: what runs where, how to recreate from scratch, what to do when things change, gotchas captured the hard way.
- **[SARATOGA_RESTORE.md](SARATOGA_RESTORE.md)** — restore scenarios (single-file → full DR), in priority order.
- **[HOSTS_RESTORE.md](HOSTS_RESTORE.md)** — restore scenarios for the host-backup mirrors (multi-user linux + single-user Mac/Windows).
- **[IDRIVE_RESTORE.md](IDRIVE_RESTORE.md)** — restoring from the off-site (cloud) tier — the last safety net, after saratoga and kodiak's local pool are both gone.
- **[doc/GAPS.md](doc/GAPS.md)** — honest inventory of what this system doesn't do yet, tiered by severity. Living doc; review after major changes.
- **[doc/ROADMAP.md](doc/ROADMAP.md)** — open work, in priority order. Remove items as they land.
- **[CHANGELOG.md](CHANGELOG.md)** — pragmatic record of functional changes (what shipped, when, what to remove later).
- `configs/` — JSON dumps of the live TrueNAS replication / snapshot / SSH configuration. Refresh with `bin/dump-saratoga-config.py`.
- `configs/templates/` — JSON templates used to create new tasks via API.
- `bin/` — small scripts for setup, monitoring, and config dumping. No framework; each script does one thing.
- `doc/` — ADRs and explanations (e.g., `doc/NAMING.md` — name origins; `doc/CREDENTIALS.md` — credentials inventory + rotation paths; `doc/ADR-001-repo-mirror.md` — repo-mirror design; `doc/ADR-006-packaging-and-install.md` — versioned `.deb` packaging + `/opt/server-backups` install; `doc/ADR-007-backup-dashboard.md` — the read-only status dashboard; `doc/ADR-008-dashboard-config-write-phase2.md` — dashboard auth + the first Phase 2 write route; `doc/ADR-009-dashboard-repo-management.md` — the repos Discover button + manual-add-by-clone-URL; `doc/ADR-010-dashboard-manual-backups.md` — "Back up now" / repo "Sync now", pinned manual snapshots, package-list capture; `doc/ADR-011-raid-health-alert.md` — hourly storage health check (RAID controller + ZFS pool capacity) + deduped alert mail; `doc/ADR-012-backup-storage-allocation.md` — backups on the RAID-10 (`backups-00` as ZFS on an LVM volume), the WD Reds as `scratch-00`, and how backup storage is allocated and grown).
- `dashboard/` — FastAPI + htmx web dashboard for backup status (LAN-only; read-only routes need no auth, see ADR-007) plus a password-gated `/config` for the growing set of write routes (see ADR-008). Packaged and deployed via `Taskfile.yml` (see ADR-006).
- `Taskfile.yml`, `VERSION`, `packaging/` — versioned `.deb` packaging (`task package:deb`) so `bin/` and `dashboard/` install to a stable `/opt/server-backups`, independent of where this checkout lives. See ADR-006.

## Status

- **A1 — saratoga → kodiak DR backup**: operational. Daily replication via TrueNAS Replication Tasks (push), receiving on `backups-00/saratoga` ZFS pool on kodiak.
- **A2 — client-host backups**: operational. rsync-over-SSH pull from arrow-iii, pilatus, ldavis-dev-01 and meridian (linux, multi-user per ADR-002) and lynchmbp (mac, single-user per ADR-003), plus kodiak itself locally. Every-30-min cron with per-host `schedule_when_up` (default 24h). See [PLAYBOOK § Onboarding a new host](PLAYBOOK.md#onboarding-a-new-host-a2) to add another.
- **A3 — off-site**: operational. Daily iDrive upload from kodiak (ADR-005); scope in [IDRIVE_RESTORE.md](IDRIVE_RESTORE.md).
- **Dashboard**: Phase 1 (read-only) — see ADR-007. Phase 2 — see ADR-008: auth + per-host mail toggle done; ADR-010: manual "Back up now" per host (with a pinned snapshot) and repo "Sync now" done; schedule/retry/exclude editing still to come.
