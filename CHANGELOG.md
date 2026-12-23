# Changelog

Pragmatic record of functional changes to this backup system. Conceptual
material (name origins, design rationale) lives in `doc/`. Operational
how-to lives in `PLAYBOOK.md`.

Most-recent first.

## 2026-12-22 (4)

### Docs reviewed against the live systems (no code change, no release)

- `GAPS.md` and `ROADMAP.md` cut down to current state and open work. Section
  numbers in GAPS are unchanged. New: §2.6 (`hosts/kodiak` and `hosts/meridian`
  are not in the iDrive backup set), §2.7 (no alert for long-offline hosts),
  §2.8 (iDrive credentials missing from `CREDENTIALS.md`).
- `PLAYBOOK.md`: snapshot times and names, pool creation on the RAID-10 LV, and
  the outdated "no off-site", "no sanoid" and "no host backups" notes corrected.
- Restore docs: current snapshot names, and tourbillon's real key path.
- `doc/SESSION-PROMPT.md` removed; its open tasks are in `ROADMAP.md`.

## 2026-12-22 (3)

### v0.8.3: postinst rebuilds bin/.venv from empty, so pins take effect

v0.8.2's re-pin never reached /opt. `truenas_api_client` always reports
version `0.0.0`, so the postinst's `pip install -r` counted the installed
TS-25.10.3.1-era copy as satisfying the new pin and skipped it. The
postinst now runs `python3 -m venv --clear` for `bin/.venv`. The
dashboard venv is unchanged; its pins have real version numbers.

## 2026-12-22 (2)

### v0.8.2: re-pin truenas_api_client to TS-25.10.10; drop SARATOGA_API_URL

- **`bin/requirements.txt`: `TS-25.10.3.1` → `TS-25.10.10`.** saratoga
  runs 25.10.7 with 25.10.10 pending. The client diff between the two tags
  is one connection close-race fix; auth is unchanged. Verified on
  25.10.7: CLI, dump (byte-identical), `tourbillon status`, restructure
  dry run.
- **`SARATOGA_API_URL` removed.** v0.8.1 stopped reading it. The line is
  deleted from `~ldavis/.config/saratoga/env` and
  `~tourbillon/.config/saratoga/env` (ops change, outside the repo).

## 2026-12-22 (1)

### v0.8.1: every saratoga API caller moved off REST (closes GAPS.md §4.4)

TrueNAS removes the `/api/v2.0` REST API in 26.04. The September
migration had moved only `dump-saratoga-config`. A full sweep found more
REST callers, all moved now:

- **`tourbillon status` / dashboard saratoga panel.**
  `saratoga_replication_summary()` called REST on every dashboard refresh.
  It now runs `bin/saratoga-api replication.query`. Output and error
  shape are unchanged.
- **New `bin/saratoga_api.py` + `bin/saratoga-api`.** One shared
  connect/login path (WebSocket, `truenas_api_client` in `bin/.venv`), plus
  a CLI that replaces the curl recipes. Its JSON keeps REST's
  `{"$date": ms}` datetimes. `SARATOGA_WS_URI` overrides the default
  `wss://192.168.0.60/api/current`. `SARATOGA_API_URL` is no longer read.
- **`apply-media-tasks.sh` → `.py`, `restructure-snapshot-naming.sh` →
  `.py`.** Both are dry run unless `--apply`. apply-media now refuses if
  the media tasks already exist (the old script made duplicates).
- **`dump-saratoga-config.py`** uses the shared `connect()`. Output is
  byte-identical.
- **`configs/templates/snapshot-task-media.json`** schema is now
  `auto-media-%Y-%m-%d_%H-%M`, matching live task 7. The old value would
  have recreated the 2026-05 naming collision.
- **Docs:** the PLAYBOOK §6–9 recipes and API quick reference, and the
  CREDENTIALS auth shape, are rewritten for `bin/saratoga-api`. GAPS §4.4
  and ROADMAP are marked closed.

Verified live: `tourbillon status` (text and JSON), its no-token and
unreachable-host errors, the dump, the dry runs, and every method name
(`core.get_methods`). The create/update paths were tested against a fake
client only, so live config wasn't touched. `task test`'s two happy-path
cases fail only because test host arrow-iii is offline.

Found along the way: saratoga runs **25.10.7**, not the 25.10.3.1 the
client is pinned to (still compatible). 25.10.10 is pending.

Also on 2026-12-22, ops only (no code change): the private 10 GbE DAC
between the two hosts had no link from the 2026-12-19 recabling until
12:01 EST today. Both replication tasks failed on 12-20, 12-21 and 12-22
("Unable to connect to port 22 on 192.168.0.61"). After the cable fix they
were run by hand, and tank and media are current through
`@auto-*-2026-12-22_02-00`.

## 2026-12-17 (1)

### v0.8.0: dashboard "Back up everything now"

- **`/config` → Back up everything** (auth-gated, new panel at the top):
  one button queues what the scheduled job would run if every host and
  repo were due at once. That means a forced sync of every configured host
  plus all repo mirrors.
  - **No snapshots are pinned.** Pinning stays a per-host decision made
    with **Back up now**.
  - Offline hosts come back `unreachable` and don't alert, same as cron.
    Mail goes out only on failure, through the existing
    `tourbillon-requests.service` wrapper.
  - Progress shows where it already did: in each host's "Back up now"
    cell (marked "no snapshot") and in the Repo mirrors "Sync now" block.
    Both reload when the button is pressed, so they start polling.
  - Requests already queued or running are left alone and counted as
    "already in progress".
- **New CLI: `tourbillon requests all [--json]`.** The button calls this.
- **Host requests carry a `snapshot` flag.** `hosts request` still pins
  by default; `requests all` queues `snapshot: false`.
  - If a pinned "Back up now" arrives while an unpinned run for that host
    is queued or syncing, the active run is upgraded in place.
  - The runner reads snapshot/label back from the status file after the
    sync, so the pin happens without a second sync.

## 2026-12-16 (1)

### v0.7.2: manual snapshots show their size

- **Dashboard, Manual snapshots panel:** a new **Size** column before
  "Space held" shows the snapshot's ZFS `referenced` value, which is how
  much data it captures.
  - "Space held" (`used`) is only what deleting the snapshot would free.
    It's 0 B right after "Back up now", because every block is still
    shared with the live mirror. On its own that read like the backup
    was empty.
  - The API already returned `referenced_bytes`; only the template
    changed.
- **`tourbillon hosts snapshots`** prints both values: `<size> size
  <held> held`.
- The release also packages the 2026-12-11 changes to
  `bin/bootstrap-tourbillon-user.sh` and `bin/dump-saratoga-config.py`.

## 2026-12-11 (1)

### Added `meridian` (RHEL, 192.168.1.71), no release

- **`configs/hosts/meridian.toml`:** a new RHEL workstation (Ryzen,
  RTX 5060 16GB, local LLM tooling). It backs up `/home` and `/etc`.
  - Its address is static while it's booted into Linux; it moved from
    `.122`.
  - It dual-boots Windows. Only the Linux side is backed up, and while
    it's in Windows the probe reads it as offline and skips the sync.
  - `extra_excludes` keeps model weights out of kodiak and iDrive:
    `.cache/huggingface/`, `.ollama/models/`, the LM Studio caches,
    `.cache/llama.cpp/`, `.cache/torch/` and `.cache/vllm/`.
  - Bootstrap and first sync are still pending.
- **`bin/bootstrap-tourbillon-user.sh` handles SELinux.** When SELinux is
  enabled, the script registers `/var/lib/tourbillon/.ssh` as
  `ssh_home_t`.
  - Without the label, `.ssh` inherits `var_lib_t` and an enforcing sshd
    won't read `authorized_keys`, so key auth fails.
  - `ssh-copy-id` runs `restorecon` after writing the key, which applies
    the label.
  - The step needs `semanage` (`policycoreutils-python-utils`); the
    script warns if it's missing.
- **`/etc/hosts` on kodiak (not packaged):** added `192.168.1.71 meridian`.
- **More meridian excludes after the first sync.** That sync carried 8.0 GB,
  most of it re-downloadable. Added `/ldavis/models/`, `*.gguf` and
  `cuda_*_linux.run`.
  - The backup doesn't delete files from kodiak's copy just because they're
    newly excluded, so the 3.9 GB llama-2 GGUF and the 4.1 GB CUDA installer
    were removed from the mirror by hand. No snapshots existed yet.
  - meridian's dataset went from 8.4 GB to 561 MB.

### `dump-saratoga-config.py` drops run state, no release

- **The task dumps keep only the settings.** `replication-tasks.json` and
  `snapshot-tasks.json` no longer carry `state` or `job`, at the top level
  or in the snapshot tasks a replication task embeds.
  - Those fields hold last-run times, last snapshot names and job log
    excerpts. Every dump changed them, so the files showed a diff even when
    no setting had changed, and they don't help re-create the tasks.
- **Re-dumped from saratoga.** With run state removed from both sides, the
  settings match the previous commit exactly, so nothing changed on
  saratoga since September.
- **`PLAYBOOK.md`** now describes the two files as task definitions rather
  than live state.

## 2026-11-26 (1)

### Post-migration cleanup (ADR-012), no release

- **Old copies on `scratch-00` destroyed.** That covered `hosts`, `repos`,
  `saratoga` and the 13 old `idrive-staging` clones, about 3.5 TB.
  - This ran on 2026-11-25/26, after seven daily TrueNAS pushes had landed
    on the new `backups-00`.
  - Before destroying, each of the 34 datasets was checked to share
    snapshot GUIDs with a newer copy on `backups-00`.
  - The only snapshot without a match was the 96K `@empty` placeholder on
    the `saratoga` container, which TrueNAS doesn't replicate.
  - `scratch-00` is now an empty pool. Its root `@empty` snapshot was
    removed on 2026-11-27.
- **Migration snapshots removed.** The `@migrate-1` and `@migrate-2`
  snapshots on `backups-00/hosts` and `backups-00/repos` (14 in all) are
  gone.
- **Reds self-tested.** Both ran a SMART extended self-test, completed
  without error on 2026-11-26. They show 0 reallocated, pending and
  uncorrectable sectors.
- **Host housekeeping on kodiak (not packaged):**
  - `/etc/sudoers.d/ldavis` set to mode 0440, since `visudo -c` flagged
    it at 0644.
  - The stale `/etc/sudoers.d/tourbillon.bak-20260930` was removed.
  - The old HGST's EFI entry, Boot0001, was already gone, presumably
    pruned by the firmware.

## 2026-11-25 (1)

### v0.7.1: drive health reads SMART when run as the tourbillon user

- `_run_smartctl()` falls back to `sudo -n` when smartctl's output has no
  `=== START OF` section, not only on a non-zero exit. The tourbillon
  user is in the `disk` group, so smartctl could open the Reds but not
  send ATA pass-through, printed "Probable ATA device behind a SAT layer"
  and exited 0. `tourbillon status` run as tourbillon showed both drives
  as unavailable. The dashboard (CAP_SYS_RAWIO) and the weekly summary
  (run by the operator) were unaffected.
- Host change, not packaged: `/etc/sudoers.d/tourbillon` smartctl rules
  now name both Reds by `/dev/disk/by-id` path. The old `/dev/sdb` lines
  were stale since the Reds' kernel names moved.

## 2026-11-22 (1)

### v0.7.0: iDrive covers all of `tank`, not a hand-kept list of children

An audit found about 300 GB that lives directly in the `tank/archive`
parent dataset: `archives/`, `backups/`, `videos/` (103 GB of family video),
`applications/` and `RepositoryBackups/` (the CyFIR Bitbucket backups).
None of it was off-site. The clone list named child datasets only. See
ADR-005 "Update 2026-11-22" and GAPS §1.2.

- **`bin/idrive-refresh-clones.sh` discovers its sources.** Every leaf
  dataset under `backups-00/saratoga/tank`, plus any parent with >1 MiB
  of its own data. New clones: `tank-archive`, `tank-staging`,
  `tank-scratch` (16 in all, was 13). Children of a cloned parent show
  up as empty dirs, so nothing uploads twice.
- **New `bin/idrive-coverage-audit.sh`** (run with sudo). Collects the
  ZFS inventory, the iDrive backup set, exclude lists, schedule and recent
  logs (credentials are never copied), the contents of the unmounted
  saratoga datasets (via temporary read-only clones, destroyed on exit),
  and a photo/video scan outside the photo archive. Refuses to clone
  during the 01:45–06:30 replication window.
- **Scope changes (operator decisions):** `backups-00/repos` and
  `data-00/backups/host-backups/dev-01-cyfir` are now pushed. The iDrive
  backup set gets one entry per path (added by hand in the iDrive menu).
- Docs: ADR-005 update, GAPS §1.2, IDRIVE_RESTORE.md scope.

**Operator steps after install:** add the five new paths to the iDrive
backup set. Then set `canmount=noauto` on `backups-00/saratoga/tank/staging`
and unmount it. It was the one replicated saratoga dataset left mounted,
against the PLAYBOOK §3 rule; the `tank-staging` clone replaces it.

## 2026-11-19 (1)

### v0.6.1: "next scrub" shows the pool's own timer

- `next_scrub_dict()` took the first `zfs-scrub*` timer systemd listed,
  so once `scratch-00` got its monthly scrub (due 00:21, ahead of
  `backups-00` at 00:37) the `backups-00` pool section in `tourbillon
  status`, the dashboard and the weekly summary showed `scratch-00`'s
  timer. It now takes a pool (default `backups-00`) and lists only
  `zfs-scrub*@<pool>.timer`.

## 2026-11-18 (1)

### v0.6.0: backups move to the RAID-10; the WD Reds become scratch (ADR-012)

`backups-00` sat on a single 4 TB WD Red: no redundancy (GAPS §1.1), and
95% full with about a week of headroom. KodiakArray01 (RAID-10, 6× 8 TB
SAS) had 16.7 TB unallocated. ADR-012 sets the rule: backups live on
redundant storage that is not the hardware they protect.

- **Storage.** New LV `kodiak-datapool-00/backups-00` (6 TB) carrying a
  ZFS pool, built as `backups-new` and filled by `zfs send -R` while
  backups kept running. At a short cut-over the pools swap names by
  export/import: the RAID-10 pool becomes `backups-00` at
  `/kodiak00/backups-00`. TrueNAS replication, iDrive's backup set,
  sudoers, sanoid and the scripts see no change in name or path.
  saratoga resumes incrementally, with no re-seed. The bulk copy took
  12.5 h on 2026-11-17. The cut-over on 2026-11-18 paused backups for
  9 minutes (09:01–09:10 EST).
- **scratch-00.** The original Red plus a second one (S/N
  WD-WCC4E2TJ6UVU, bay 4) form a striped pool, `scratch-00` (about
  7.25 TB, no redundancy), mounted at `/kodiak00/scratch-00`. It holds
  scratch only, never a backup.
- **tourbillon.** `repos sync` and `repos status` honor `target_dataset`
  in `configs/repos/defaults.toml`. `repos_target_root()` resolves the
  dataset's mountpoint, which replaces the hardcoded
  `/kodiak00/backups-00/repos`. It falls back to that path if `zfs`
  can't answer. Hosts already took `target_dataset` from config. The
  privileged sudoers and helper paths stay pinned to `backups-00/hosts`
  on purpose.
- **Pool error counters.** `pool_status_dict` read the READ/WRITE/CKSUM
  counters only from vdevs named `ata-…` or `/dev/…`. The LV-backed pool
  therefore showed `?` in `status`, the dashboard and the weekly summary.
  It now reads `zpool status -P` and sums every leaf vdev (both disks of
  a stripe), abbreviated counts like `1.2K` included.
- **Drive health covers both Reds.** `DRIVE_DEVICES` lists them by
  stable ID. Override it with `TOURBILLON_DRIVE_DEVICES`
  (whitespace-separated), which replaces 0.5.2's
  `TOURBILLON_DRIVE_DEVICE`.
  - Each drive is labeled with the pool it belongs to, read from
    `zpool status -P`, rather than a fixed name.
  - A pulled drive reports "device not present".
  - `status --json` has a `drives` list in place of `drive`.
  - Shown in `tourbillon status`, the dashboard and the weekly summary.
    The summary also reads the old single-`drive` JSON, and warns when a
    drive returns no SMART data.
- **Packaging.** New drop-in
  `/etc/systemd/system/zfs-import-cache.service.d/server-backups-lvm.conf`
  orders the ZFS import after the LV appears (`Wants=`/`After=` its
  device unit). Without it, `backups-00` could miss the boot-time import.
- **Docs.** ADR-012 (new), NAMING (`backups-00` now names the backup pool
  wherever it lives; `scratch-00` added), PLAYBOOK "Final shape" (layout
  and how to grow it), GAPS §1.1 resolved, README.

## 2026-11-16 (1)

### v0.5.2: drive-health check follows the WD Red by stable ID

kodiak's boot drive moved from the HGST Travelstar 1.5 TB (RAID-card
JBOD slot 252:4) to a Samsung 860 DCT 1.92 TB SSD in the old DVD bay,
on motherboard SATA, by live `pvmove`. After the reboot the kernel
renamed the disks: the SSD is `/dev/sda`, the RAID volume `/dev/sdb`, and
the WD Red (`backups-00`) `/dev/sdc`. tourbillon's SMART check hardcoded
`/dev/sdb`, so it would have read the RAID volume instead of the Red.

- `DRIVE_DEVICE` defaults to
  `/dev/disk/by-id/ata-WDC_WD40EFRX-68WT0N0_WD-WCC4E1DKPPNP` and can be
  overridden with `TOURBILLON_DRIVE_DEVICE`. `smart_attrs_dict` records
  the resolved `kernel_name` too, and `tourbillon status`, the dashboard
  and the weekly summary show that name.
- Packaging comments no longer name `/dev/sdb`. PLAYBOOK notes the
  rename.
- Also on 2026-11-16: KodiakArray01 back to Optimal after the slot 3
  replacement (WD Ultrastar DC HC320, HUS728T8TAL5204), and patrol read
  re-enabled.

## 2026-11-06 (1)

### v0.5.1: pool-capacity alert, host errors survive an offline probe

Prompted by a `repos sync` mail: `No space left on device`. `backups-00`
had sat at 96% for weeks with no alert and had crossed ZFS's reserved slop
space (1/32 of the pool, ~116 GB), so writable space was 0 on every dataset
even though `zpool list` still showed 115 GB free. Every write to the pool
— repo mirrors, host backups, saratoga replication — fails at that point.

- **Pool capacity joins `tourbillon health`** (ADR-011): every imported ZFS
  pool, no sudo. ≥ 95% full, or zero writable space (`zfs get available`),
  is a problem — mailed by the same hourly `--alert` job, one combined
  fingerprint with the RAID check, so a creeping percentage doesn't
  re-mail. ≥ 90% is a warning: shown in `tourbillon status`, the dashboard
  and the weekly summary (WARN), never mailed.
- State file renamed `$STATE/raid.json` → `$STATE/health.json`;
  `status --json` key `raid` → `health`; cron/mail tag `raid health` →
  `storage health`; mail heading "STORAGE PROBLEM".
- **Fix: an unreachable probe no longer erases the previous error.**
  lynchmbp's 9.4 h sync on 2026-11-06 failed (most likely ENOSPC while the
  pool was full) and the next probe, with the laptop asleep, reset
  `last_error` to null — so `hosts status` showed "unreachable" instead of
  the failure. Only a successful sync clears `last_error` now, and the
  unreachable note shows it.
- **Space reclaimed** (operator, by hand): destroyed kodiak's copies of the
  May 24 – Sep 27 snapshots of `saratoga/media/music/{aac,flac}` (42
  snapshots; saratoga still holds them; Oct 4 onward kept, so incremental
  replication is unaffected) → 59.9 GB writable. A stopgap at ~6 GB/day;
  the `backups-00` disk replacement is the real fix.

## 2026-11-05 (2)

### v0.5.0: RAID controller health alert (ADR-011), kodiak self-backup

Found while sizing a Black Friday disk purchase: kodiak's main array
(`KodiakArray01`, RAID 10 over six 8 TB HGST SAS drives on the MegaRAID
9361-8i — `data-00` / `media-00`) has been **degraded since 2026-07-25**;
slot 252:3 (S/N `2EGLRHKV`) failed with unrecoverable read errors. No hot
spare, so its mirror partner in 252:5 is the only copy of a third of the
array. Nothing noticed: the OS sees one healthy virtual disk, and the
existing drive/pool checks look at `/dev/sdb` and ZFS `backups-00`, neither
of which is on the array.

- **`tourbillon health`** (was not-yet-implemented): live controller check —
  any VD not `Optl`, any drive not `Onln`/`JBOD`/`UGood`/hot-spare
  (including `Rbld`, with progress), or the check itself failing, is a
  problem. Records `$STATE/raid.json`; `--json` for the structured result.
- **Hourly alert** (tourbillon crontab, `:15`):
  `mail-on-output.sh -V "raid health" tourbillon health --alert` — mails on
  a new or changed problem, a reminder every 24h while it persists, and once
  on recovery; silent otherwise.
- **Visibility:** RAID section in `tourbillon status`, the dashboard status
  panel, and the weekly summary (a problem or a stale check is a FAIL).
- **New root grant:** `/usr/lib/server-backups/raid-status` (root-owned,
  accepts only `summary` / `rebuild`, each one fixed read-only
  `storcli … J nolog` command) via `/etc/sudoers.d/server-backups`.
- **storcli is hand-installed**, not a package dependency (Broadcom has no
  apt repo): v007.2705 from Broadcom's zip, single binary at
  `/opt/MegaRAID/storcli/storcli64`. If missing, the check alerts.

### kodiak backs itself up (`configs/hosts/kodiak.toml`)

kodiak's boot disk (slot 252:4 — a 7.5-year-old 2.5" laptop drive, no
redundancy) holds `/etc`, `/home`, the crontabs and tourbillon's own state
including every host's SSH key, and nothing backed it up.

- **`local = true`** host field: no SSH leg — the kodiak-side `sudo -n rsync`
  (the grant every host sync already uses) reads the paths directly, the
  probe always succeeds, and the package capture runs locally. Refuses a
  path that contains the backup destination. No bootstrap needed.
- **`extra_excludes = [...]`** host field: per-host `--exclude` patterns on
  top of the shared `excludes_file`.
- kodiak mirrors `/etc /root /home /usr/local /var/lib/tourbillon
  /var/spool/cron` into `backups-00/hosts/kodiak` (a different disk, slot
  252:0), excluding a 22 GB one-off copy of pilatus's home that pilatus's
  own mirror already covers. First sync 2026-11-05: 717 MB in 23s, 413 MB
  on disk.

## 2026-11-05 (1)

### v0.4.0: dashboard "Back up now", repo "Sync now", package-list capture (ADR-010)

Prompted by wanting a backup right after a host update — and, more to the
point, right *before* a distro upgrade.

- **`/config` → Hosts → Back up now** (auth-gated): forced sync of one host,
  then a pinned snapshot `backups-00/hosts/<host>@manual-<UTC ts>[-label]`.
  Kept until deleted from the new **Manual snapshots** panel (or
  `tourbillon hosts snapshot-rm`); sanoid's autoprune never touches them.
  Without the snapshot a "pre-upgrade backup" would be overwritten by the
  next `rsync --delete` mirror of a broken host.
- **`/config` → Repo mirrors → Sync now**: forced sync of all repos or one.
- **Package lists on every host sync** (`capture_packages = true` in
  `configs/hosts/defaults.toml`): `apt-mark showmanual`, dpkg
  selections/versions, rpm, pacman, brew formulae/casks/leaves, flatpak,
  snap, os-release / sw_vers → `<host dataset>/_packages/`. Unprivileged
  over the existing SSH key; best-effort (warning, never failure).
- **How it runs:** the dashboard can't run syncs (its `NoNewPrivileges=true`
  blocks the kodiak-side `sudo -n rsync`), so it only queues a request;
  `tourbillon-requests.path` → `tourbillon-requests.service` drains it as
  `tourbillon`, under `mail-on-output.sh "manual backup"` — **mail on
  failure only**. Reuses the per-host sync lock (a request waits while cron
  is mid-sync on that host); repos gained the same per-repo lock, which
  cron's `repos sync` now honors too.
- **New root grant:** `/usr/lib/server-backups/zfs-manual-snapshot`
  (root-owned, validates `create|destroy <host> manual-…`) via
  `/etc/sudoers.d/server-backups` — not a `zfs destroy …*` sudoers
  wildcard, whose `*` would also match injected arguments.
- New CLI: `hosts request`, `hosts snapshots`, `hosts snapshot-rm`,
  `hosts sync --snapshot [LABEL]`, `repos request`, `requests run|status`.
  `hosts status --json` gains `running`, `manual`, `last_packages_at`.
- HUD shows a `syncing` / `queued` badge per host.

Found while testing: the macOS `sw_vers` section was silently dropped
(underscore failed the section-name check) — renamed `sw-vers`.

## 2026-09-30 (11)

### Rotated GitHub + Bitbucket tokens (closing GAPS.md §4.6's exposure)

Following up on the credential exposure from the dashboard repo-
management work earlier today (§4.6 — `GITHUB_TOKEN`/`BITBUCKET_TOKEN`
logged in plaintext to kodiak's journal via a systemd `EnvironmentFile=`
format mismatch). Unlike the still-outstanding TrueNAS token exposure
from a week earlier (§4.5, deferred by operator decision), the operator
chose to rotate immediately here.

GitHub's new PAT (`kodiak-tourbillon-mirror-v2`) rotated cleanly, no
issues. Bitbucket took three attempts to get right — worth recording
since it'll bite whoever rotates this token next:
1. First new token had **no scopes selected at all** — `401: API Token
   provided has no Bitbucket scopes`.
2. Second had **Admin-tier scopes instead of Read** — `403: credentials
   lack required privilege scopes` (`granted: admin:project/workspace/
   repository:bitbucket`, `required: read:repository:bitbucket`).
   Atlassian's scope picker isn't hierarchical — checking Admin does not
   include Read; they're separate checkboxes.
3. Third attempt, with the Read checkboxes explicitly checked instead of
   Admin, worked.

Also worth recording: the operator initially couldn't find personal API
tokens at all — Bitbucket *workspace* settings has its own "Access
Tokens" feature that's gated behind a paid plan, a red herring for what
we actually needed (the *personal* Atlassian-account API token, a
separate and normally-free feature reachable only via the avatar menu →
Manage account → Security, not the workspace settings gear icon).

Verified before revoking anything: both the discovery listing API
(`repos discover --no-commit --json`, confirming exact previous counts —
21 GitHub, 24 Bitbucket, 0 orphans) and an actual `repos sync --force`
clone/fetch for one repo per provider succeeded with the new tokens.
Old tokens (both the original leaked ones and the two failed rotation
attempts) revoked after that confirmation.

`doc/CREDENTIALS.md` updated: rotation-history notes on both tokens
(recording the scope-picker gotchas for next time), corrected/expanded
navigation instructions for finding Bitbucket's personal API token
settings, and refreshed Created/Last-rotated dates. `doc/GAPS.md` §4.6
closed.

## 2026-09-30 (10)

### Dashboard: repo Discover button + manual add (v0.3.0) — and two latent bugs it surfaced

New repo-management capability on `/config` (ADR-009), plus a correction
to something shipped earlier today.

**New**: `POST /api/repos/discover` (auth-gated) runs `tourbillon repos
discover --json` from the dashboard — same GitHub/Bitbucket enumeration
the CLI always did, now reachable without SSH. New `tourbillon repos add
<slug> <clone_url>` registers a repo discover can't find (a different git
host, or a private instance) via an explicit `clone_url` config field
consumed by a generalized `sync_one_repo()` — no third hardcoded
provider; credentials embed directly in the URL if the repo is private.
A genuinely local-only repo (no remote) is explicitly out of scope —
that's an A2 host-backup path problem, not a repos-mirror one.

**Correction — the v0.2.0 mail-toggle write route was never actually
verified.** Building this feature against the real deployed dashboard
(running as `tourbillon`) rather than a local dev server (which I'd been
running as `ldavis`, with full write access) surfaced that `configs/` and
`.git/` had **no write grant for `tourbillon` at all**. Every "verified
live" claim for the mail toggle in this morning's earlier entry was based
on testing that never actually exercised production permissions — it
silently `PermissionError`'d from the moment it shipped. Fixed with a
scoped POSIX ACL (`setfacl -R -m u:tourbillon:rwX -d -m u:tourbillon:rwX`
on exactly `configs/` and `.git/`, not broad group membership, to keep
the grant as narrow as this codebase's existing service-user model) and
added to `postinst`. Re-verified both the mail toggle and the new repo-add/
discover paths as the actual `tourbillon` user this time — genuinely
working now.

**Also found**: Bitbucket's `role=owner` API filter silently returns zero
results with this account's current Atlassian API token (a scoped-token
migration quirk), making `repos discover` report all 24 real Bitbucket
repos as false-positive orphans. Fixed by dropping the filter —
`BITBUCKET_WORKSPACE` already scopes the query to the operator's own
workspace, so it was redundant anyway. Caught 5 genuinely new GitHub
repos (`canary`, `data-organizer`, `norm`, `service-template`, `spider`)
in the process and committed their configs.

**Also repeated `GAPS.md` §4.5's exact incident**: wiring
GITHUB_TOKEN/BITBUCKET_TOKEN into the dashboard's environment via
`EnvironmentFile=` caused systemd to log the full token values to the
journal — the identical failure shape as the TrueNAS-token exposure a
week earlier, which should have been checked before touching
`EnvironmentFile=` again. Fixed by sourcing that specific file through a
real shell (`ExecStart=/bin/bash -c 'source ... ; exec uvicorn ...'`)
instead of systemd's stricter parser, which doesn't accept the `export`
prefix that file's other (shell-sourced, cron) use requires. `GAPS.md`
§4.6 documents the exposure; rotation is an open operator decision, not
resolved here.

Shipped as v0.3.0.

## 2026-09-30 (9)

### Dashboard: repos panel grouped by provider, collapsible (v0.2.4)

Grouped the 40-repo flat list from v0.2.3 by provider (GitHub/Bitbucket)
into native `<details>`/`<summary>` disclosure sections — a real HTML
element, not custom JS, so the expand/collapse and down-arrow come for
free with no added script. Added a `provider` field to
`repo_status_row()`'s output (`bin/tourbillon`) so the template doesn't
need to re-parse the slug. Each group's `<summary>` shows a per-provider
count; a group auto-opens by default if it has any non-ok repo, closed
otherwise, so problems stay visible without clicking. Within each
group, the provider prefix is stripped from the displayed slug (redundant
once grouped).

Verified live: 16 GitHub + 24 Bitbucket = 40, matching the top-line
summary.

## 2026-09-30 (8)

### Dashboard: repo mirrors panel now lists individual repos (v0.2.3)

The repos panel was collapsing to a one-line "all repos ok — 40 total,
281.7 MB" summary whenever nothing was broken, only showing per-repo
rows for failures. `/api/repos` already returns all 40 repos' full
data (`tourbillon repos status --json` was never filtered) — the
collapsing was purely a template choice in `partials/repos.html`.

Changed it to always render the full per-repo table (slug, state,
last-OK age, size), sorted alphabetically, same as the hosts panel
already does — no backend change needed. Kept the one-line summary at
top for an at-a-glance count. Verified live: all 40 repos now render
as individual rows.

## 2026-09-30 (7)

### Dashboard: cache-bust static assets (v0.2.2)

The v0.2.1 sidebar restyle looked broken in the operator's browser after
deploying: nav rendered as a plain bulleted list with no sidebar
styling, while the panel box and headings looked fine. Diagnosed from a
screenshot as a stale cached `style.css` — the browser had the
pre-sidebar stylesheet (which still styles `.panel`/`.subtitle`/`header
h1` since those selectors existed in both versions) paired with the new
post-sidebar HTML markup (`.layout`/`.sidebar`/`.nav-links`, which the
old CSS has no rules for at all) — exactly the visual signature
observed. A plain reload doesn't bypass cache, and clearing "site
settings" clears cookies/permissions, not the disk cache, so neither
step the operator tried actually forced a re-fetch.

Fixed at the root instead of asking for another manual cache-clear:
`dashboard/api/main.py` now reads the top-level `VERSION` file at
startup and exposes it as a Jinja global (`ASSET_VERSION`);
`base.html`/`index.html`/`config.html` append it as a `?v=` query
string on `style.css` and `htmx.min.js`. Every version bump now
produces URLs the browser has never seen, forcing a fresh fetch
automatically — no more relying on the operator to hard-refresh after a
UI change. `VERSION` itself wasn't previously packaged into
`/opt/server-backups` at all; added to `Taskfile.yml`'s `package:deb`.

Verified live: rendered page now requests `/static/style.css?v=0.2.2`,
a URL that was never cached, so it always fetches fresh content.

## 2026-09-30 (6)

### Dashboard UI restyle: left sidebar nav + small inline logo (v0.2.1)

Cosmetic pass, no functional change. The dashboard had grown a second
page (`/config`, added this session) with no shared chrome between it
and the status page — each was a standalone HTML file with its own
`<head>`/header, so navigating between them felt like two different
apps.

Factored a `base.html` layout (Jinja2 `{% extends %}`/`{% block %}`)
that every page now extends: a persistent left sidebar with a small
inline SVG mark (a simple tourbillon-esque rotating-cage motif, drawn
directly in the template — no icon font, no CDN, consistent with
ADR-007's vendored-htmx/no-CDN principle), two nav links (Status,
Config) with an active-page highlight, and a footer showing "Sign in"
or "Log out" depending on session state. `index.html`, `config.html`,
and `login.html` all now extend this base instead of duplicating a full
`<html>` document each.

`style.css` gained the sidebar/layout rules (responsive — collapses to
a top bar under 700px), form/button styling (there was none before;
`<input>`/`<button>` were unstyled browser defaults), and cleaned up a
couple of duplicate `.panel` spacing rules along the way.

Verified live: nav highlights the correct page, Sign in/Log out state
tracks the session cookie correctly, and every existing panel
(status/hosts/repos, and the v0.2.0 config-hosts toggle) still renders
and functions identically.

Shipped as v0.2.1 (patch — no new capability, just presentation).

## 2026-09-30 (5)

### Dashboard Phase 2, step 1: auth + per-host mail toggle (v0.2.0)

First Phase 2 write capability, per ADR-008. ADR-007 required basic
password auth before any write route ships — built that foundation and
the first write route on top of it in one pass.

**Auth**: single shared password (not per-user accounts — matches this
tool's actual one-operator shape). Bcrypt hash + a random session-signing
key in `~tourbillon/.config/dashboard/env`, same pattern ADR-004
established for the saratoga/GitHub/Bitbucket tokens. Session is a
signed cookie (`itsdangerous`, 12h expiry, httponly + samesite=strict) —
no server-side session store. New one-time setup script:
`bin/dashboard-set-password.sh` (postinst never generates this — same
reasoning as every other secret in this codebase).

**Design gap found while building this**: `hosts sync` runs every host
in one cron firing, and `mail-on-output.sh` mails on that single
process's exit code — there was no per-host granularity to toggle at
all. Fixed by giving hosts a `mail_enabled` field (default true,
`configs/hosts/defaults.toml`) and having `cmd_hosts_sync` track
`failed_alerting` (only counts a host's failure if `mail_enabled` is
true) separately from `failed` (all failures, unchanged, still visible
everywhere). **The exit code — what actually drives the cron mail —
now reflects `failed_alerting`, not `failed`.** A muted host's failure
still lands in its state file and still shows FAILED in
`tourbillon status`/the dashboard; it just won't page you for that host.

New CLI writer: `tourbillon hosts set-mail <name> <on|off>` — a targeted
TOML line replace/append (`set_host_toml_bool()`), not a general TOML
writer, to avoid mangling the hand-commented config files. The dashboard
just shells out to it, same principle as every read route already used.

New routes, all auth-gated, all additive: `/login`, `/logout`, `/config`,
`/partials/config-hosts`, `POST /api/hosts/{name}/mail`. Every Phase 1
route (`/`, `/api/*`, `/partials/status|hosts|repos`) is byte-for-byte
unchanged and still fully unauthenticated.

New deps: `bcrypt`, `itsdangerous`, `python-multipart` (FastAPI's form
parsing).

Verified live end-to-end: wrong password rejected, correct password
sets a working session, `/config` and the write endpoint both correctly
401/redirect when unauthenticated, a real toggle persists to the actual
host TOML file, logout clears the session, and Phase 1's routes
(including the v0.1.1 Drive-panel fix) survived the upgrade untouched.
**Gap**: didn't induce an actual host-sync failure to confirm the exit-
code suppression end-to-end — reasoned through the code path and tested
every other piece, but that specific scenario wasn't drilled live.

Shipped as v0.2.0 (`task version:bump:minor`), packaged, installed.
New ADR: `doc/ADR-008-dashboard-config-write-phase2.md`. `CREDENTIALS.md`
and `README.md` updated.

## 2026-09-30 (4)

### Cleaned up `data-00`'s identified junk (~42GB reclaimed)

Followed through on the local-deletion backlog item from the 2026-09-29
old-machine-backups review. Before deleting anything described as a
"tutorial" or "cloned repo," verified the actual public/upstream source
via `git remote -v` and README inspection rather than trusting the
earlier classification at face value:

- `iTerm2-Color-Schemes` (both copies) — confirmed
  `github.com/mbadolato/iTerm2-Color-Schemes.git`.
- `learn-react` — 8 of 9 sub-projects confirmed as clones of distinct
  public GitHub repos via their own remotes; the 9th
  (`old_portal_elements`) has no `.git` but every piece cites its own
  tutorial/template source in its README.

Deleted: `Leigh Backup 2015-08-16/AcronisBackups/System__8_5_2010.tib`
(33GB, 16-year-old Windows Acronis image, already confirmed empty of
real content), `Alex Backup/Downloads/` (8.2GB software installers),
both `iTerm2-Color-Schemes` copies (91MB), and all of `learn-react`
(596MB). ~42GB reclaimed immediately — `data-00` is plain ext4, so
unlike the lynchmbp ZFS cleanup there's no snapshot-retention delay;
`df` confirms the drop right away (36% → 35% used).

`doc/ROADMAP.md`'s backlog item marked done.

## 2026-09-30 (3)

### Dashboard: fixed the Drive health panel (v0.1.1)

Checked in on the dashboard built earlier this session — pool capacity
was already fully wired end-to-end (`pool_status_dict()` →
`gather_status_data()` → `/api/status` → `status.html`) and rendering
correctly (95%, 3.5TB/3.6TB). The adjacent Drive health panel, however,
was silently blank: `smart_attrs_dict()` shells out via `sudo -n
smartctl`, and the `tourbillon` service user had no passwordless sudo
rule for it.

Added a narrow sudoers entry
(`tourbillon ALL=(root) NOPASSWD: /usr/sbin/smartctl -A -i /dev/sdb` +
`-l selftest /dev/sdb`) — necessary but not sufficient. The dashboard's
systemd unit sets `NoNewPrivileges=true`, which blocks *any* setuid-based
privilege escalation (sudo included) at the kernel level, regardless of
sudoers config. Confirmed via `sudo -u tourbillon smartctl ...` working
fine from a normal shell but still failing from inside the actual
running service.

Real fix: granted the service `AmbientCapabilities=CAP_SYS_RAWIO` +
`CapabilityBoundingSet=CAP_SYS_RAWIO` directly in
`tourbillon-dashboard.service` — ambient capabilities are set by systemd
at process start, not gained via exec, so they aren't blocked by
`NoNewPrivileges`. Also needed `tourbillon` added to the `disk` group
(`postinst`, `usermod -aG disk tourbillon`) since `/dev/sdb` is
`root:disk` mode 660 — the capability alone doesn't bypass the file-open
permission check.

`bin/tourbillon`'s `smart_attrs_dict()` now tries `smartctl` directly
first (works via the ambient capability under the dashboard service, or
trivially as root) and falls back to `sudo -n smartctl` only if that
fails (covers interactive CLI use by an operator with sudo rights, e.g.
running `tourbillon status` by hand — that path doesn't have the
capability and still needs the sudoers rule kept in place).

Bumped to v0.1.1, repackaged, reinstalled. Verified live: Drive panel
now shows model, serial, power-on hours, and reallocated/pending/
uncorrectable counts correctly.

## 2026-09-30 (2)

### First host triage pass (hondajet/lynchmbp): found + fixed a real exclude-file bug worth 767GB

Ran the first host triage pass called for in `data-organizer/HOST-HYGIENE.md`,
starting with lynchmbp given its size. Inventoried the 989GB mirror
(`du --max-depth=2`) and found `Library/Application Support/` was 79% of
the total.

Root cause: `configs/hosts/excludes/mac-user.txt` and `lynchmbp.txt` had
three patterns written with a **trailing inline comment**
(`Library/Application Support/MobileSync/   # iOS device backups, often huge`).
rsync's `--exclude-from` only treats `#` as a comment when it's the
*first* character of a line — a trailing comment becomes part of the
literal pattern and matches nothing. Confirmed via a synthetic rsync
`--exclude-from` dry-run reproduction, both before (all three patterns
transferred) and after the fix (all three correctly excluded).

Affected patterns: `MobileSync/` (iOS device backups — the big one,
767GB), `**/target/` (Rust build dirs, ~8.4GB across 7 projects), and
`.Trashes/` (0 actual impact on this host). New device backups had kept
landing as recently as 2026-09-23 — the exact date of the "hondajet
468GB catch-up sync" the roadmap had attributed to organic growth. This
bug is almost certainly the real driver of `backups-00` sitting at 95%
full, not genuine capacity pressure.

Inspected `MobileSync/`'s actual contents (device name/model/date via
each backup's `Info.plist`) before deciding what to do with it: 7 device
folders — 5 generations of the operator's own phone ("Skynet II,"
2019→2026) and 2 copies of "Alex's iPhone" (one an exact byte-identical
duplicate of the other, both 239GB, one literally named "... Alex Copy").

**Fixed going forward**: moved all three comments onto their own line
(matching every other pattern in the file), in both the shared
`mac-user.txt` template (protects any future Mac host) and the deployed
`lynchmbp.txt`.

**Operator decisions on the content** (not a blanket exclude):
- `**/target/`, `.Trashes/` — stay excluded everywhere, no override.
- `MobileSync/` — deliberately **reverted for `lynchmbp.txt`
  specifically** (kept in `mac-user.txt`'s default for future hosts).
  Operator wants iOS device backups to keep syncing to kodiak locally
  (disk headroom is fine) but not to iDrive. Implemented via iDrive's
  `15) Exclude options` → user exclude list — a real, separate exclude
  mechanism distinct from the backup-set include list. (Earlier sessions'
  "iDrive has no exclude/filter syntax" conclusion was correct for the
  backup-set editor specifically, but incomplete for the tool as a
  whole — this menu had gone unexplored until now.) Added the MobileSync
  path to that list; confirmed "exclude is updated," applies globally on
  top of the existing single-directory `hosts/lynchmbp/` backup-set
  entry with no restructuring needed.
- The duplicate "Alex Copy" folder — deleted from kodiak outright
  (239GB), per explicit instruction.

**Caveat surfaced**: `rm -rf` on this dataset doesn't free pool space
immediately — 30 days of daily sanoid snapshots mean the deleted
duplicate (present since 2026-09-21) is still referenced by ~9 days of
existing snapshots and reclaims gradually over the next ~3 weeks, not
instantly. The already-uploaded MobileSync bytes sitting in iDrive's
cloud storage are similarly not auto-removed by the new exclude — that
only stops future uploads. iDrive's "Archive cleanup" menu looked like a
candidate for reclaiming that cloud quota but turned out to govern
old-file-version retention, not backup-set/exclude reconciliation — left
unexecuted, scope unclear.

Full triage note:
`data-organizer/manifests/lynchmbp-host-triage-2026-09-30.md`.
`GAPS.md` §2.5 (new) and `ROADMAP.md` updated, including a flag on the
parked "mirror the pool" backlog item to re-check real capacity pressure
once the snapshot-retention window clears, before committing to a drive
purchase.

## 2026-09-30

### Verified iDrive bulk/directory restore (was an untested assumption)

`IDRIVE_RESTORE.md`'s Scenario 2 (bulk restore) documented directory-path
restore as *assumed, not verified* — the single-file drill on 2026-09-29
only proved one file round-trips correctly, not that a directory path in
the restore set recurses the full tree.

Tested deliberately with a small-but-genuinely-nested directory:
`hosts/lynchmbp/ldavis/.gk6xplus/` (160 files, 4 levels deep, 1.2MB).
Edited the restore set via the same `tmux`-driven interactive menu, added
the directory path, ran restore. Result: 160/160 restored, 0 failed,
every file's `sha256sum` matched the live copy exactly, and the full
nested directory structure was preserved on disk under `Restore_Data/`
(unlike the single-file case, which flattens to just the basename).

This confirms the restore *mechanism* handles recursion correctly.
Remaining unknown is purely scale (a multi-hundred-GB restore's
throughput/memory behavior) — not a correctness question anymore.

Also reconfirmed while in the restore-settings menu: still only `kodiak`
registered as a restore source (the old pre-kodiak workstation device
stays decommissioned) — `IDRIVE_RESTORE.md`'s "Known limitations" bullet
on this was stale (said "hasn't been explicitly reconfirmed" despite this
being confirmed 2026-09-29) and has been corrected.

Test artifacts deleted after verification. `IDRIVE_RESTORE.md` and
`doc/ROADMAP.md` updated.

## 2026-09-29 (4)

### Reviewed the "~50GB old-machine-backups" bucket; added a curated ~5.2GB subset to iDrive

The label was substantially wrong. Actually inspecting contents (`du`,
`find`) instead of trusting the old classification:

- **`Leigh Backup 2015-08-16` (33GB) is 99.7% a single 16-year-old Windows
  Acronis full-system-image** (`System__8_5_2010.tib`) — every folder that
  would hold real content (Pictures, Documents, Quicken, Outlook,
  Personal) is completely empty. This "backup" never actually captured
  personal data. Also a former family member's data — excluded from
  iDrive entirely, for personal reasons independent of the junk finding.
- **`Alex Backup` (14GB)**: 8.2GB is `Downloads/`, pure software
  installers (Steam, Chrome, GIMP, antivirus), 0 personal value. Real
  content: `OneDrive/` (4.5GB, school papers/essays) + `Videos`/
  `3D Objects` (~650MB, personal video projects).
- **`ldavis-FP-mbp` (822MB)**: only 20 of ~3300 files in `Downloads/` are
  real personal photos (54MB); the rest is AppleDouble (`._`) metadata
  junk plus a duplicate public `iTerm2-Color-Schemes` GitHub-repo clone.
- **`2018-05-06` (1.1GB, operator's own old machine)**: dominated by a
  `learn-react` tutorial project (596MB) and the same duplicate repo
  clone (62MB); ~1.5MB of possibly-original scratch work, likely
  superseded. Not added.
- **`logs` (320MB)**: not personal data — `data-organizer`'s own
  migration operational logs, misclassified into this bucket. Not added.

**Added to iDrive**: `Alex Backup/OneDrive/`, `Alex Backup/Videos/`,
`Alex Backup/3D Objects/`, and the 20 individual real photo files from
`ldavis-FP-mbp/Downloads/` (iDrive's backup-set format has no exclude
syntax, so file-level entries were the only way to include just the real
content without the surrounding junk). ~5.2GB total, confirmed persisted
("Backupset is updated," 42 total paths). Letting tonight's 03:30 cron
handle the upload rather than manually triggering (learned from the
hosts-add: manual triggers conflict with idrivecron's background CDP
services).

**Not backed up, and now precisely identified as safe local-deletion
candidates** (operator's stated future intent, not actioned today): the
35GB Acronis image, Alex's 8.2GB of installers, the two duplicate
`iTerm2-Color-Schemes` clones (~91MB), and the 596MB tutorial project.
Tracked in `doc/ROADMAP.md`'s Backlog.

`GAPS.md` §2.4 and `ROADMAP.md` updated — this closes out the last open
item under the `data-00` coverage gap.

## 2026-09-29 (3)

### Confirmed — old iDrive workstation device decommissioned (closes ADR-005's last open item)

Answers an operator question about what "the old workstation iDrive
device" actually was: the operator's own Mac, pre-kodiak — it ran the
iDrive Personal desktop client directly, SMB-mounted saratoga's shares
locally, and pushed to iDrive from the Mac itself
(`saratoga → SMB mount → workstation → iDrive Personal client → iDrive`,
per ADR-005's own historical-flow diagram). ADR-005 step 8 called for
deleting that device once kodiak took over the off-site push.

Checked the live account (`13) Restore settings` → item 1's device list):
**only `kodiak` (Linux) is registered.** Confirmed decommissioned, nothing
left to clean up. `GAPS.md` §1.2 and `ROADMAP.md` updated — every follow-up
under the off-site-copy item is now closed.

## 2026-09-29 (2)

### Added — iDrive restore drill + `IDRIVE_RESTORE.md` walk-thru doc (closes the ADR-005 restore-verification gap)

The last piece of ADR-005's original plan: "an automated/manual test that
pulls a known file from the off-site copy and verifies it, PLUS a walk-thru
doc for a real DR."

- **No scriptable CLI exists** for iDrive restore — confirmed
  `/opt/IDriveForLinux/bin/idrive --help` only exposes
  `--about`/`--speed-test`. Restore has to go through the same interactive
  terminal menu as the backup-set edits.
- **Drove it via `tmux`** (same technique as the recent backup-set
  changes): `7` Edit restore set → added
  `tank/archive/writing/Personal/2020-08-JLD-Journal.pdf` (the same file
  already used for the saratoga ZFS restore drill), `8` Restore now → 1
  file restored, 0 failures, landed at the default restore location.
  `sha256sum` matched the known-good hash exactly. Test artifact deleted
  afterward.
- Using the same file as the ZFS drill was deliberate — an exact hash
  match across two completely independent restore mechanisms (local
  `zfs send/recv` vs. a cloud pull) is stronger end-to-end proof than
  either alone.
- **New [`IDRIVE_RESTORE.md`](IDRIVE_RESTORE.md)** — scope (what's
  actually up there vs. deliberately excluded), the "this is the last
  resort" mental model, the verified single-file scenario with exact
  menu steps, a bulk/directory-restore scenario flagged explicitly as
  **untested** (don't assume it works the same way under real pressure),
  a periodic restore-confidence-builder test, and the 2 known permanently-
  failing files (macOS icon cache, see 2026-09-29's earlier entry).
- `GAPS.md` §1.3 and `ROADMAP.md` updated. One thing spun out as a
  deliberate follow-up, not done today: verifying bulk/directory restore
  actually recurses (tested only a single file so far).

## 2026-09-29

### Confirmed — host backups fully landed on iDrive; 2 stable, harmless failures identified

Follow-up to CHANGELOG 2026-09-27's `backups-00/hosts/*` addition. The
operator forwarded IDrive's automated run-report email, prompting a check.

- **Confirmed landed**: the 2026-09-29 run report shows 1,346,937 files
  considered, **1,346,363 already present** — up from 195,325 before the
  hosts fix, confirming the ~1TB host bulk upload (lynchmbp alone 994GB)
  completed. It landed via the regular 03:30 cron on 2026-09-28 (a
  262MB run log — the giveaway for a big first-time upload), not the
  cancelled manual trigger from 2026-09-27.
- **2 files failed** in both the 2026-09-28 initial upload and the
  2026-09-29 incremental run — the *same two files* both times, per
  `grep -n "FAILED\]" LOGS/*`:
  `~/Library/Group Containers/group.com.apple.chronod/chronod/icons/Ƭ$::...::com.{imdb,dice}...heic`
  — macOS's own regenerable app-icon cache, with unusual `::`-containing
  filenames that iDrive's client can't parse. Stable and narrow (not
  spreading to other files), not user data. Closed as a known, accepted
  limitation — nothing to fix on our side.
- Hit a transient tool-side issue mid-investigation (a `sudo`-command
  safety classifier was briefly unavailable); retried successfully a few
  attempts later. Unrelated to iDrive/backups — noted only because it
  briefly blocked the `sudo`-dependent log reads.
- `GAPS.md` §1.2 and `ROADMAP.md` updated to close this out fully.

## 2026-09-27

### Added — `backups-00/hosts/*` to the iDrive backup set (closes the ADR-005 scope-drift gap); decided against the old LynchMBP snapshots

Closes the "hosts excluded despite ADR-005's design" follow-up from
CHANGELOG 2026-09-24's off-site re-diagnosis.

- **Added all 4 host paths** (`arrow-iii`, `pilatus`, `lynchmbp`,
  `ldavis-dev-01`) directly to the live iDrive backup set — same
  mechanism as the `data-00` fix (all `backups-00/hosts/*` datasets are
  `canmount=on`, normally mounted, no ZFS snapshot-clone workaround
  needed). Confirmed via the same `tmux`-driven `./idrive` wizard: saved,
  "Backupset is updated," 19 total paths.
- **Operator decision**: the two migration-era LynchMBP snapshots in
  `data-00` (`host-backups/2024-02-07-LynchMBP` 313G,
  `host-backups/2026-05-19-LynchMBP` 695G — parked for review since
  2026-09-24) will **not** be added to iDrive. The live
  `backups-00/hosts/lynchmbp` mirror (now covered above) is sufficient;
  closed with a decision, not left parked.
- **Manual trigger hit a real snag**: starting a backup run immediately
  (rather than waiting for tonight's cron) stalled — `idrive --backup`
  logged "Unable to start CDP client server" and made no further progress
  (4 seconds of CPU time over 3.5 minutes), almost certainly a conflict
  with `idrivecron`'s own already-running background CDP server/client
  processes (alive since 2026-09-19). Cancelled rather than fight it —
  the regularly-scheduled cron path has a 99+ run unbroken success record
  and doesn't hit this conflict, so the new host paths (lynchmbp alone is
  994GB) will land via tonight's 03:30 run instead.
- `GAPS.md` §1.2 and §2.4, and `ROADMAP.md`, updated to reflect both the
  fix and the decision.

## 2026-09-26

### Added — `tests/saratoga-restore-drill.sh` + monthly cron (closes the scripting follow-up from GAPS.md §1.3)

Scripts the manual zfs send/recv restore-drill pass from 2026-09-23 into a
proper cron-run test, mirroring `restore-drill.sh`'s shape for the
ZFS-native case (no rsync, no host involved).

- **`tests/saratoga-restore-drill.sh`**: same 4 steps as the manual pass
  (`zfs create` a throwaway dataset, `zfs send | zfs recv` the latest
  snapshot into it, spot-check a regular file via `file` + sha256, always
  `zfs destroy -r` via trap). Auto-pick mode tries leaf datasets under
  `backups-00/saratoga` smallest-first and skips one that's technically
  non-empty but holds no real files (e.g. an `active/personal` leaf that's
  just per-dataset overhead) rather than treating that as a failure — it
  wasn't a deliberate pick. An explicitly-named dataset with no files IS a
  failure, since that's a deliberate choice. `--verbose`/`--help` flags,
  silent-on-success, exit 0/1/2 matching `check-saratoga-replication.sh`'s
  contract (`tests/README.md` updated with the new row).
- **Cron entry** at `40 6 1 * *` (5 min after the pilatus host drill),
  pinned to `tank/archive/writing` rather than auto-pick — same dataset
  every month, so drift over time is comparable. Added to
  `configs/cron/ldavis-crontab` and installed live.
- **Bug caught while testing, worth remembering**: `send_rc=${PIPESTATUS[0]}`
  followed by `recv_rc=${PIPESTATUS[1]}` as two separate statements fails
  with "unbound variable" under `set -u` — the first assignment is itself
  a simple command, which resets `PIPESTATUS` to its own 1-element result
  before the second assignment can read index 1. First test run silently
  mis-skipped every candidate dataset because of this (each attempt died
  on the unbound-variable reference before reaching the real logic).
  Fixed by capturing the whole array atomically in one statement:
  `pipe_rc=("${PIPESTATUS[@]}")`.
- Verified: all of auto-pick (lands on `tank/archive/writing`, matching
  the original manual pass's exact file and sha256), explicit-good,
  explicit-nonexistent (exit 2), explicit-with-no-files (exit 1, not
  skipped), `--help`, and the packaged install + exact cron invocation via
  `mail-on-output.sh`.

## 2026-09-24 (6)

### Confirmed — data-00 videos/archive upload to iDrive completed, 0 failures

The manual run triggered in CHANGELOG 2026-09-24 (5) finished the same
day: **52,781 files, 177.07GB, 0 failures.** `videos/` and `archive/` are
now fully landed on iDrive alongside the existing saratoga `tank/*`
content (195,325 files total considered, 142,544 already present from
before). `idrivecron.service` unaffected throughout.

## 2026-09-24 (5)

### Added — `data-00/videos` + `data-00/archive` to the live iDrive backup set (178GB, previously unbacked-up and irreplaceable)

Follow-up to CHANGELOG 2026-09-24 (4)'s finding that `data-00` isn't part
of any backup mechanism.

- **Miscategorization corrected**: `videos/` (99GB — real family footage,
  birthdays/dance recitals, 2004-2007) and `archive/` (79GB — per-person
  personal document archives) were lumped into "reproducible bulk" in
  earlier `GAPS.md` reviews alongside ISOs/VM images/applications. They're
  not reproducible. `GAPS.md` §2.4 and the "Adjacent storage" section
  corrected with a full, accurate inventory breakdown.
- **Fixed the same day**: added both paths directly to the live iDrive
  backup set. Unlike saratoga's `canmount=noauto` ZFS datasets, `data-00`
  is a plain always-mounted ext4 filesystem — no snapshot-clone workaround
  needed, no `backups-00` pool capacity touched at all (relevant given the
  pool is at 95% — this sidesteps that constraint entirely). Confirmed 5TB
  iDrive quota with only 1.68TB used, plenty of headroom.
- **Mechanism**: iDrive's backup-set is stored encrypted
  (`BackupsetFile.enc`) and only editable via the interactive `./idrive`
  terminal wizard (Main menu → "Edit backup set" → opens a plain-text vi
  buffer of paths, one per line). Drove it via `tmux` (send-keys +
  capture-pane) so each step could be narrated and verified before
  committing — appended the two new paths, saved, reopened to confirm
  persistence ("Backupset is updated", 15 total paths), exited cleanly.
  iDrive's own backup-set scan kicked off automatically on save.
- **Not yet done**: the ~50GB old-machine-backups bucket (small, same fix
  applies) and the ~1TB of migration-era LynchMBP snapshots (needs a scope
  decision first, given the size). Both tracked in `doc/ROADMAP.md`.

## 2026-09-24 (4)

### Documented — saratoga pre-migration history; found iDrive's scope excludes host backups

Two findings from an operator question about the old pre-migration backup
copy.

- **History recorded** (`GAPS.md` "Adjacent storage" section): before the
  TrueNAS-CORE → SCALE rebuild, a full ad hoc local backup of saratoga's
  NFS exports existed at `/kodiak00/backups-00/saratoga/` (12 exports,
  ~2.67TB). Confirmed via ZFS dataset creation timestamps that **it no
  longer exists** — the `backups-00` pool was created 2026-05-23 21:47
  ("freshly wiped" per the 2026-05-24 entry above), one day after the
  pre-migration-state capture. Only the small OS-side reference capture
  (`saratoga-pre-migration-state/`, on the separate unaffected `data-00`
  volume) survives. The current `backups-00/saratoga/{tank,media}`
  datasets are the sole surviving copy of saratoga's data on kodiak —
  expected per ADR-001's design, not an accidental loss, but now on record.
- **`data-00`'s inventory corrected**: two migration-era laptop snapshots
  (`host-backups/2024-02-07-LynchMBP` 313G,
  `host-backups/2026-05-19-LynchMBP` 695G) were not itemized in earlier
  reviews — the "irreplaceable, unbacked-up" bucket in `data-00` is over
  1TB, not the ~50GB previously cited. `host-backups/saratoga/` confirmed
  as just an empty stub now (the 1.5TB photography copy there was reclaimed
  in May).
- **Found while cross-checking**: answering "is the complete TrueNAS set
  going to iDrive?" — no. Diffed the live iDrive backup-set content list
  against the full `backups-00/saratoga` structure: only `tank/active/*` +
  `tank/archive/*` (~1.65TB) is covered. `media/*` (~547GB) is excluded by
  design (matches ADR-005's "irreplaceable subset" scoping). But
  `backups-00/hosts/*` is **also** excluded, despite ADR-005's own design
  explicitly including hosts — a real drift between documented design and
  live config, not a deliberate choice. `GAPS.md` §1.2 and `ROADMAP.md`
  updated with the precise coverage breakdown.

## 2026-09-24 (3)

### Corrected — off-site (iDrive) has been operational since June; earlier "failing" diagnosis was wrong

Follow-up to CHANGELOG 2026-09-24 (2)'s off-site re-diagnosis, which itself
turns out to have been mistaken — corrected the same day after digging
further, per the operator flagging it as a priority to chase down.

- The earlier conclusion ("very likely not landing on iDrive") was drawn
  from a truncated `dashboard.log` tail showing a daily
  `FileNotFoundError`. Following through to the actual per-run logs
  (`Backup/DefaultBackupSet/LOGS/*_Success_*`) instead: **99 total daily
  runs since 2026-06-01, every single one named `_Success_` — zero
  failures, ever.**
- The initial full upload completed **2026-06-01**: 142,374 files, 1.63TB,
  0 failures. Every day since, the incremental run correctly finds ~0
  new/modified files (steady state) and reports success — today: 142,544
  files considered, 142,544 already present, 0 failed, 0 newly
  transferred.
- The `FileNotFoundError` is iDrive's own client trying to open a per-run
  `error.txt` detail file that's only created when there ARE failures.
  Since there weren't any, the open fails, logs a harmless warning, and
  the run completes successfully regardless — cosmetic log noise in
  iDrive's closed-source client. Nothing in this codebase to fix.
- **`GAPS.md` §1.2 closed** — the "zero off-site copy" Tier-1 catastrophic
  gap has actually been resolved since June, just never marked as such.
  `doc/ROADMAP.md` updated to match, with two smaller follow-ups spun out:
  the never-exercised iDrive restore drill (already tracked in §1.3), and
  confirming the old workstation's iDrive device was decommissioned per
  ADR-005's transition plan.

**Lesson for next time:** a log tail showing an error string isn't the
same as confirming a job actually failed — the per-run authoritative
result (here, the renamed `_Success_`/`_Failed_` log files) should be the
first thing checked, not the last.

## 2026-09-24 (2)

### Found — off-site (iDrive) has been silently failing daily; pool-mirroring paused

Two threads from a single operator question ("is backups-00 backed up to
iDrive?").

- **Investigated the pool-mirror drive question first.** Checked for a
  spare drive on kodiak per the operator's memory of adding one "a few
  months back": confirmed via `lsblk`/`cat /sys/block/sdb/queue/rotational`
  that `sdb` is a spinning HDD (not the remembered SSD) and is kodiak's
  live OS boot disk (`/`, `/var`, `/home`, swap) — not available, and
  wouldn't be a good idea to reuse even if it were (couples the OS and one
  mirror half's failure domains). `sdc` is the already-in-use
  `data-00`/`media-00` MegaRAID array. `sda` is `backups-00` itself — the
  drive being protected, not a spare. No spare drive exists anywhere on the
  box; confirmed free SATA controller ports exist for whenever a new one is
  bought. **Paused at operator's request** — drive-size decision (4TB vs
  8TB) moved to `doc/ROADMAP.md`'s Backlog.
- **Re-diagnosed the off-site (iDrive) gap while answering the actual
  question**, and it's materially different from what `GAPS.md` §1.2
  documented: the "GUI rejects headless invocation" blocker is stale —
  `idriveforlinux 1.7.0` is installed and `idrivecron.service` runs as a
  healthy, enabled systemd daemon, and ADR-005's 13
  `backups-00/idrive-staging/*` clone datasets are mounted and present.
  But (`bin/idrive-status.sh`): the daily 03:30 backup job has hit
  `IOError: getfilecontent... FileNotFoundError` and died immediately every
  day for at least 5 consecutive days (2026-09-20 through 2026-09-24) — no
  `idevsutil` worker process running, no evidence of a completed run.
  **Practical answer to the operator's question: no, `backups-00` is very
  likely not actually landing on iDrive right now**, despite the daemon
  looking active. Root cause (the specific missing path) not yet
  investigated. `GAPS.md` §1.2 and `ROADMAP.md` Tier 1 updated to reflect
  this instead of the stale headless-GUI narrative.

## 2026-09-24

### Migrated — `dump-saratoga-config` off the deprecated TrueNAS REST API (closes half of GAPS.md §4.4)

Coverage-gap work. Also found and paused a second coverage-gap item on
capacity grounds (below).

- **`bin/dump-saratoga-config.py`** (replaces `dump-saratoga-config.sh`) —
  rewritten from bash+curl+jq to Python using the official
  `truenas_api_client` library (JSON-RPC 2.0 over WebSocket; not on PyPI,
  installed from GitHub, pinned to tag `TS-25.10.3.1` matching saratoga's
  actual TrueNAS version — the first attempt used `master`, which targets
  the newer SCRAM/PLAIN auth split for TrueNAS 26+ and failed auth outright
  against today's server; the version-matched tag's simpler
  `auth.login_with_api_key(token)` is what actually works today).
- **New `bin/.venv`** (`bin/requirements.txt`) — bin/ scripts were
  previously dependency-free by design; this is the first exception, and
  narrowly scoped to just this one script. `PLAYBOOK.md`'s invocations
  updated to the explicit `bin/.venv/bin/python3 bin/dump-saratoga-config.py`
  form (the shebang's system python3 doesn't have the dependency).
- **Verified against live saratoga**: all four `.query` calls return data
  identical in substance to the old REST version (the diff was 100%
  legitimate content drift between the stale dump and today's live state),
  plus one deliberate format improvement — TrueNAS date fields now
  serialize as readable ISO-8601 strings instead of the raw
  `{"$date": <epoch-ms>}` wrapper REST+jq passed through verbatim. Nothing
  else in the repo parses these files (they're git-diff-reviewed by a
  human), so this is a pure improvement, not a compat break.
- **`bin/apply-media-tasks.sh` deliberately deferred** — one-shot,
  non-idempotent, task-*creation* script; no safe way to test a migrated
  version without side effects on live saratoga config, and no current
  need (the task it creates already exists). Revisit at the next new task
  of this shape, or before an actual 26.04 upgrade.
- Packaging updated (`Taskfile.yml`, `postinst`) to build `bin/.venv` on
  install the same way `dashboard/.venv` already is.

### Paused — `/kodiak00/data-00` irreplaceable-subset migration (capacity)

Investigated moving the ~50GB irreplaceable `data-00/backups/*` subset into
`backups-00/historical/` (`GAPS.md` §2.4, the other coverage-gap item).
Stopped before touching anything: `backups-00` is at **95% capacity, only
181GB free** — up sharply from 88% yesterday. Confirmed the cause is
legitimate, not a leak: `backups-00/hosts/lynchmbp` grew from 526.6GB to
994GB in yesterday's catch-up sync (the fix from CHANGELOG 2026-09-23 (5)
working as intended, landing over a month of backlog in one shot). Adding
another ~50GB to an already-95%-full pool isn't wise. Paused pending the
pool-mirror decision already tracked in `doc/ROADMAP.md` Tier 1.

## 2026-09-23 (5)

### Fixed — hondajet's sync reliability: routing ruled out, `rsync --timeout` added, sync now succeeds

Closes the "Active" thread from earlier today (the concurrency pile-up).

- **Investigated the routing gap** between hondajet's two networks
  (`192.168.1.x` home, `192.168.68.x` other) as a possible fix for the
  `Broken pipe` failures: kodiak's gateway (`192.168.1.1`) ICMP-redirects
  toward `192.168.1.5` for `192.168.68.x` traffic (a second router/AP
  presumably bridges it), but pinging through that path returns
  "Destination Host Unreachable." No visibility or access to fix this from
  kodiak — it's a home-router configuration matter, ruled out as a code fix.
- **`bin/tourbillon`**: added `--timeout` to the rsync invocation
  (`rsync_one_path()`), new `rsync_timeout` field in
  `configs/hosts/defaults.toml` (default `300s`). More important than it
  looks: the per-host lock added earlier today means a *truly hung*
  transfer would now hold its lock forever and lock the host out of every
  future attempt — nothing previously bounded that.
- **Result**: the next sync attempt succeeded outright. `tourbillon hosts
  status` shows `lynchmbp: ok`, last success 3.8h ago, 994.3 GB (up from
  526.6 GB — over a month of accumulated changes finally landed). Whether
  it was the removed contention, a stable network window, or both is
  unclear, but the host is caught up.
- Repackaged and reinstalled (`task package:deb` + `dpkg -i`) as with the
  earlier fixes today.

## 2026-09-23 (4)

### Done — saratoga-side restore drill (closes the last open half of GAPS.md §1.3)

First-ever execution of the `zfs send | zfs recv` restore test GAPS.md had
scoped since 2026-05-24 but never run. Manual, not yet scripted/cron'd.

- Picked `backups-00/saratoga/tank/archive/writing` (smallest real dataset,
  416K) and its latest snapshot. `sudo zfs create backups-00/restore-test`
  → `zfs send | zfs recv` into it → clean exit.
- Spot-checked a restored PDF: valid per `file`, original 2021 mtime
  preserved, sha256 recorded. `sudo zfs destroy -r backups-00/restore-test`
  cleaned up.
- **Didn't** mount the live source dataset to diff against directly — it's
  deliberately `canmount=noauto` (the exact policy the 2026-05-31 incident,
  above, established as load-bearing). Used `zfs recv`'s own embedded
  stream-checksum guarantee (a corrupted stream fails the receive, it
  doesn't silently succeed) plus the file-validity spot-check instead.
- **Follow-up, not done today**: turn this into
  `tests/saratoga-restore-drill.sh` (mirrors `restore-drill.sh`'s shape) and
  add to the monthly cron alongside the two host drills — today's run was
  manual only, so this doesn't yet run itself.

## 2026-09-23 (3)

### Documented — GAPS.md refresh + TrueNAS token exposure (rotation deferred)

Doc-only pass, closing out today's session:

- **`doc/GAPS.md` §2.1** rewritten — was still "LynchMBP not yet
  bootstrapped" (stale since well before this session); now reflects that
  it's bootstrapped and operational, with the concurrency pile-up (fixed,
  see the entry below) and the still-open sync-reliability question (the
  laptop's dual-network `Broken pipe` failures) folded in.
- **`doc/GAPS.md` §4.5** (new) — the TrueNAS API token was exposed in
  kodiak's systemd journal while debugging the dashboard's
  `EnvironmentFile=` setup (a malformed env line caused systemd to log it
  verbatim). Fixed the file format so it can't recur; rotation itself is
  **deferred by operator decision** — closed home network, not considered
  a realistic target. Documented rather than silently dropped.
- **`doc/GAPS.md`** "Last reviewed" bumped to today; "Recommended next
  moves" refreshed (several items had quietly been done since May: cron
  mail, LynchMBP bootstrap).
- **This changelog**: backfilled a 2026-09-19 entry (below) for the
  TrueNAS REST API deprecation finding, which had only ever lived in
  `GAPS.md` §4.4.

## 2026-09-23 (2)

### Fixed — `hosts sync` had no per-host lock; 11 concurrent rsyncs piled up against lynchmbp

Surfaced while verifying the packaging work below: hondajet (lynchmbp) had
just become reachable after being off/away for over a month, and its first
real sync attempt (09:35) ran long enough that every subsequent `5,35 * * *
*` cron firing launched a brand-new, fully independent `rsync --delete`
against the same host and destination — 11 of them running concurrently by
14:35, each holding its own live SSH connection, none ever finishing.
Multiple concurrent `--delete` passes racing against the same destination
is a real data-integrity risk, not just wasted bandwidth (one instance can
delete a file another is mid-transfer on).

- **Killed** the 10 redundant duplicates (kept the oldest, most-progressed
  one). Safe: `--partial` was already in the rsync flags, so no data was
  lost — everything resumes from where it left off. The original attempt
  itself errored out shortly after (`rsync: [generator] write error: Broken
  pipe (32)`) — separate, network-flakiness issue (see hondajet's dual-IP
  note above), not the concurrency bug.
- **`bin/tourbillon`**: new `acquire_host_lock()` — a non-blocking
  per-host `flock` (`STATE_HOSTS/<host>.lock`) acquired for the full
  duration of `sync_one_host()`. A host that's still mid-sync when the next
  cron firing lands is now skipped cleanly ("sync already in progress"),
  same bucket as "not due" — no state write, no error, no pile-up. Verified
  via a real held lock (`flock ... -c "sleep 8"` as the `tourbillon` user)
  blocking a concurrent `hosts sync --force` call, then releasing normally.
- Repackaged and reinstalled (`task package:deb` + `dpkg -i`) to get the fix
  onto `/opt/server-backups` immediately rather than waiting for the next
  scheduled deploy.

## 2026-09-23

### Added — Packaging (ADR-006) + read-only backup dashboard (ADR-007)

Two related additions, both triggered by the incident below: a versioned
`.deb` packaging story so this class of bug can't recur, and the dashboard
it was built to support.

- **`VERSION` + `Taskfile.yml` + `packaging/deb/`** — `task package:deb`
  builds a `server-backups_<version>_all.deb` that installs `bin/` and
  `dashboard/` to `/opt/server-backups`, independent of wherever this dev
  checkout lives. `configs/` is deliberately never packaged — `postinst`
  symlinks it in from the dev checkout, so config edits (host TOMLs,
  excludes, cron dumps) stay zero-ceremony, git-tracked, no-rebuild-needed,
  exactly as before. Modeled on `~/development/bundler-proto`'s Taskfile,
  trimmed to Debian-only/no-compile-step for this repo's shape. Reuses the
  existing `tourbillon` service user (ADR-004) rather than inventing one.
  Full rationale, including why this isn't a repeat of the 2026-05-24
  Taskfile.yml removal, in `doc/ADR-006-packaging-and-install.md`.
- **`bin/tourbillon`**: `git_commit_paths()` (used by `repos discover`'s
  auto-commit) no longer assumes its own directory is the git root —
  resolves it from the paths being committed instead. Needed because under
  the packaged layout, `REPO_ROOT` (`/opt/server-backups`) isn't a git
  working tree; only `configs/`, reached through the symlink, is.
- **`bin/tourbillon`**: `--json` added to `hosts status`, `hosts issues`,
  `repos status`, `repos issues` (previously only top-level `status` had
  it), same idiom as the existing `status --json`. No change to default text
  output.
- **`dashboard/`** (new) — read-only FastAPI + htmx web dashboard, LAN-only,
  no auth. Three panels (saratoga replication + pool/scrub/drive, hosts,
  repos) mirroring the CLI's own groupings, each polling its own
  `/partials/*` route every 30s. The API tier (`dashboard/api/`) never
  re-implements state logic — every route shells out to
  `tourbillon <cmd> --json`, cached 30s. Deployed as `tourbillon-dashboard`
  systemd unit, running as the `tourbillon` user, venv built by the
  package's `postinst`. Scope is backups only (data-organizer excluded).
  Explicitly deferred to Phase 2: editable config (cron timing, retries,
  include/exclude, a per-host mail toggle) and the basic-password auth that
  must land before any of it ships. Full rationale in
  `doc/ADR-007-backup-dashboard.md`.
- **Verified**: `task vet`, dev-mode `uvicorn` smoke test against live
  kodiak state (all three panels render real saratoga/hosts/repos data
  correctly), then `task package:deb` + install on kodiak itself.

### Fixed — cron broke after the repo moved to `systems-tools/`

The operator moved this repo (and `data-organizer`) into a new
`~/development/systems-tools/` parent directory. Every cron entry, several
bootstrap-script invocations, and numerous doc usage examples referenced the
old `~/development/server-backups/...` path by absolute reference — all
silently broken (cron couldn't even find the scripts to report a failure).

- **Fixed in place**: all three live crontabs (`ldavis`, `root`, `tourbillon`)
  reinstalled with corrected paths; `configs/cron/*` dumps, `bin/bootstrap-
  from-kodiak{,-single-user}.sh`'s functional `sudo -u tourbillon` invocations,
  and doc usage examples (`PLAYBOOK.md`, `CHANGELOG.md`, ADRs, `doc/GAPS.md`,
  `doc/SESSION-PROMPT.md`) all repointed at the new path.
- **Left alone, deliberately**: `SYSTEM-ARCHITECTURE.md` and
  `data-organizer/claude-reorg-prompt.txt` are frozen historical snapshots —
  correcting their paths would misrepresent what those docs describe as of
  when they were written.
- **`data-organizer/excludes/lynchmbp.txt`** (a separate, pre-existing
  duplicate of `server-backups/configs/hosts/excludes/lynchmbp.txt`) was
  found stale and unused, and deleted — see that repo's `HOST-HYGIENE.md`.
- **`lynchmbp.toml`**: the operator's laptop ("hondajet") roams between two
  networks with two different DHCP IPs. `bin/tourbillon`'s `host` config
  field now accepts a list of candidate addresses — `ssh_probe()` tries each
  in order and `sync_one_host()` pins whichever answered before handing off
  to rsync. Doesn't cross a real routing gap between the two subnets, but
  removes the manual-edit step whenever the host is on a network kodiak can
  already reach.

## 2026-09-19

### Found — Saratoga REST API deprecated; two scripts need JSON-RPC/WebSocket migration

Surfaced via a saratoga UI notification: the deprecated TrueNAS REST API
was used to authenticate once in the prior 24h from `192.168.0.61`
(kodiak's private 10GbE IP) — our own tooling, not an external caller.
TrueNAS is removing the REST API in **26.04** in favor of JSON-RPC 2.0 over
WebSocket.

- **`bin/dump-saratoga-config.sh`** and **`bin/apply-media-tasks.sh`** both
  call `https://192.168.0.60/api/v2.0` directly with a bearer token
  (`TRUENAS_API_TOKEN`). Neither degrades gracefully — the endpoint
  disappears outright once saratoga is upgraded, so both would just start
  failing.
- **Fix (not started):** port both scripts to TrueNAS's JSON-RPC 2.0/
  WebSocket API. Different transport and auth handshake, not a config
  tweak — bounded but real work. Do before any saratoga upgrade to 26.04
  or later. Full detail in `doc/GAPS.md` §4.4.

## 2026-05-26

### Added — `bin/idrive-refresh-clones.sh` (snapshot-clone mount strategy)

The script that lets iDrive scan saratoga data without breaking A1 replication. Per the 2026-05-31 incident: live `backups-00/saratoga/*` datasets MUST stay unmounted, but iDrive needs files on a filesystem. Solution: clone the latest sanoid autosnap of each saratoga child dataset, mount the clones under `backups-00/idrive-staging/*`, point iDrive at the clones. Refresh daily.

- **`bin/idrive-refresh-clones.sh`**:
  - Source list of saratoga children to clone (photography + 8 archive subdirs + 4 active subdirs).
  - For each: destroy yesterday's clone (best-effort unmount first), clone the latest snapshot to `backups-00/idrive-staging/tank-archive-photography` (etc.), mount at `/kodiak00/backups-00/idrive-staging/tank-archive-photography`.
  - `--dry-run` flag prints all the zfs operations without doing them. `--verbose` reports per-dataset progress. Default is cron-friendly silent on full success.
  - Designed for daily cron at ~02:30 (after A1 lands fresh snapshots at 02:00, before `idrivecron.service` fires).
  - Exit non-zero if any dataset failed (cron mail will surface via mail-on-output wrapper).
  - Tested with `--dry-run` against current state — found expected snapshots, planned correct clone + mount commands. Real first run waits for the live iDrive setup.

The cron entry to add (when iDrive is ready):

```
30 2 * * *  /home/ldavis/development/systems-tools/server-backups/bin/idrive-refresh-clones.sh
```

(Runs as root since zfs ops need it. Either /etc/cron.d/ entry or root's crontab.)

### Incident — A1 saratoga replication broke (2026-05-31 02:00), recovered

The "just mount the saratoga datasets so iDrive can scan them" approach from ADR-005 finally bit. Replication worked for ~3 days after we mounted them (kodiak-side, in prep for iDrive setup), then today's 02:00 run hit `zfs recv -F` trying to unmount the destinations and failing (tnreplicate isn't root; can't unmount on Linux). Both tank + media replication tasks went to ERROR state in TrueNAS.

Recovery:
- Recursively unmounted every saratoga dataset on kodiak (deepest-first; ZFS-on-Linux has no `unmount -R`, so iterated `zfs list | tac | xargs zfs unmount`).
- Set `canmount=noauto` on all saratoga children (was only on the parent before). Prevents accidental future remount via `zfs mount -a` or boot.
- A1 will run normally at tonight's 02:00; TrueNAS state will reset to FINISHED.

Lessons:
- PLAYBOOK §3's "canmount=noauto everywhere on saratoga" rule is load-bearing. The "exception for iDrive" in ADR-005's mount strategy was wrong.
- iDrive integration when resumed must use the snapshot-clone fallback (clone a sanoid autosnap → mount the clone → iDrive reads from clone → rotate). Documented in ADR-005's mount section.

**iDrive setup itself is on pause** for a different reason: the `.deb`-installed iDrive 1.7.0 is an Electron GUI app and rejects headless invocation ("No graphical display detected"). The older `.bin.gz` installer with `idevsutil_dedup` CLI that ADR-005 was designed around appears deprecated. Web search for current iDrive headless support is the next step. If no good answer, ADR-005 may need to pivot to iDrive e2 + rclone (or Backblaze B2 + restic).

### Polished — cron-mail subject lines + HTML weekly summary

Two related quality-of-life upgrades for the mail notification stack:

- **`bin/mail-on-output.sh`** — generic wrapper for cron entries. Runs the wrapped command, silently exits if there's no output AND exit code is 0 (cron-friendly), otherwise self-mails via msmtp with a meaningful subject:
  - `kodiak: <tag> FAILED (exit N)` on non-zero exit
  - `kodiak: <tag> — output captured (exit 0)` when the command produces output but succeeds (e.g., `tourbillon repos sync --quiet` reporting that a repo actually got synced)
  Preserves the wrapped command's exit code so `set -e` callers see the real result. Tested across all three cases (silent, success-with-output, failure).
- **Both crontabs updated** to invoke their existing commands via `mail-on-output.sh`. Cron's default `Cron <user@host> command_text...` subject no longer ends up in gmail — every alert now has a useful Subject line scannable at-a-glance.
- **`bin/weekly-summary.sh` rewritten as multipart/alternative** (text/plain + text/html). Gmail and modern clients render the HTML version (status badge with green/red color cue, formatted blocks for the status rollup and issues section, footer noting "heartbeat — absence is itself a signal"). Text-only readers (mutt, plain SMTP, etc.) see a cleaned-up ASCII version that mirrors the same structure with less visual clutter than the previous all-ASCII version. The Subject line gains a "— ATTENTION" suffix when any subsystem reports issues (visible at-a-glance in the inbox list).

The on-failure cron mails still fire immediately. The weekly heartbeat still arrives Sunday morning. Difference is that everything now lands with a Subject line the reader can act on without opening the message.

### Reclaimed — 2.1 TB on `/kodiak00/data-00/` (migration-staging photography)

Cleaned up the two photography subtrees that the `data-organizer` migration checklist had marked verified-redundant since 2026-05-22 but never deleted:

- `/kodiak00/data-00/backups/host-backups/saratoga/photography/` — 1.5 TB, 108,051 files. Pre-migration working copy. 99.97% hash-verified redundant per checklist; the 1 truly-unique file (`2019 Stephen Davis school.png`) was rescued into the canonical `PhotoArchive` during the original verification.
- `/kodiak00/data-00/photography/` — 625 GB, 12,592 files. Staging tree from the same migration; verified fully redundant.

Pre-reclamation safety checks (in addition to the original 2026-05-22 hash verification):

- Confirmed A1 replica `backups-00/saratoga/tank/archive/photography` has 1.61 TB live (untouched).
- Confirmed the rescued unique file is present at the reorganized A1 path.
- Sample staging file sha256-matches its byte-identical copy in A1 under reorganized path structure (`2002/.../DSC00083_edited-2.JPG` → `PhotoArchive_0000_2009/2002/.../same`).

Results: data-00 went from 92% full (331 GB free) to 36% full (2.5 TB free). A1 photo replica untouched. Both `MIGRATION-CHECKLIST.md` items marked complete.

`doc/GAPS.md` updated:
- "State at review" notes the new data-00 layout
- New §2.4 captures the remaining `data-00/` exposure — ~50 GB of irreplaceable old-machine backups (Alex/Leigh/2018/FP-mbp/saratoga-pre-migration) still live on a single unbacked-up disk. Worth migrating into `backups-00/historical/` to fold under the same snapshot + future-iDrive coverage as the rest.

### Polished — cron mail subjects + HTML-tabular weekly summary

Two related quality-of-life upgrades to the notification stack.

**Subject lines (mail-on-output wrapper):**
- **`bin/mail-on-output.sh`** — generic wrapper for cron entries. Captures stdout+stderr, silently exits if there's no output AND rc=0 (cron-friendly). Otherwise self-mails via msmtp with a meaningful subject:
  - `kodiak: <tag> FAILED (exit N)` on non-zero exit
  - `kodiak: <tag> — output captured (exit 0)` on success-with-output
  Preserves the wrapped command's exit code.
- Both crontabs updated to wrap every entry: `saratoga check`, `restore drill arrow-iii`, `restore drill pilatus` (ldavis); `repos sync`, `hosts sync` (tourbillon). `weekly-summary.sh` stays self-mailing (would double-send otherwise).
- Tested across silent / success-with-output / failure paths.

**Weekly summary now uses real HTML tables (not pre-formatted text):**
- **`tourbillon status --json`** — new flag on the existing status command. Emits the same data as the text version but as structured JSON (saratoga tasks, repo counts, **per-host rows**, pool, drive). Internal `gather_status_data()` helper assembles the dict; both `--json` and the formatted-text path call the same underlying summary functions, so output never drifts.
- **`bin/weekly-summary-build.py`** (new) — reads JSON on stdin, emits a complete multipart/alternative MIME envelope on stdout. The HTML side uses real `<table>` elements with inline styles (Gmail-safe), color-coded status badges (green/amber/red pills), proper section headings, key-value cards for pool + drive. The text/plain side mirrors the same structure with monospace-friendly layout for terminal-only readers.
- **`bin/weekly-summary.sh`** rewritten as a three-stage pipeline: `tourbillon status --json | weekly-summary-build.py | msmtp`. Each stage independently testable.
- Subject modulates by health: default suffix for `OK`, `— caveats` for `WARN` (e.g., a host's interval has elapsed but cron will catch it next firing), `— ATTENTION` for `FAIL` (real errors).
- Verified: 16 KB MIME message accepted by Gmail (vs ~5 KB of the previous all-`<pre>` version) — extra bytes are the table markup, not bloat.

The on-failure cron mails still fire immediately. The weekly heartbeat still arrives Sunday morning. Difference: every alert now has a Subject line you can act on without opening the email, and the heartbeat itself is readable at a glance instead of dumped as a 1990-line-printer scroll.

### Added — `bin/weekly-summary.sh` Sunday-morning heartbeat email

The on-failure cron mails tell you "something just broke." Missing from that pattern: a positive heartbeat that confirms the alerting chain itself is still functioning. Without it, "I haven't heard anything in 3 weeks" is ambiguous — everything's fine, or cron/msmtp died.

- **`bin/weekly-summary.sh`** — self-mails via msmtp to lynchdavis0@gmail.com with subject `kodiak weekly backup summary YYYY-MM-DD`. Body = `tourbillon status` + `hosts issues` + `repos issues` + msmtp log tail (so the digest itself is evidence of msmtp's continued health).
- **`configs/cron/ldavis-crontab`** — new entry `0 8 * * 0` (Sundays 08:00). Self-mailing means cron's awkward "Cron <ldavis@kodiak> ..." subject doesn't land in gmail; useful Subject does.
- **Verified** with a manual run today — `msmtp` accepted with `250 OK`, summary email delivered.
- Existing on-failure cron mails (sync errors, restore-drill failures, saratoga staleness) are unchanged — those still fire immediately. The weekly summary is purely additive.

### Added — ADR-005 + install helper for off-site tier (iDrive Personal on kodiak)

Captures the design + transition plan for closing GAPS.md §1.2 (zero off-site copy). Execution is queued — this commit is documentation + helper script only.

- **`doc/ADR-005-off-site-tier-idrive.md`** — full architecture:
  - Why iDrive Personal vs e2 / Glacier / B2 (already-paid 5 TB; free retrieval; competitive total cost for this volume).
  - Why kodiak-only push (not also saratoga): kodiak already has full A1 replica; TrueNAS doesn't speak iDrive Personal natively.
  - Backup-set scope: photography (1.61 TB) + non-photo archive (~10 GB) + active (~520 MB) + hosts (~17 GB). ~1.65 TB total — fits in 5 TB plan with 3 TB headroom.
  - Mount strategy for the canmount=noauto saratoga datasets, with snapshot-clone fallback documented.
  - Transition plan: keep workstation device alive on iDrive during kodiak's initial sync, decommission after; avoids the "no off-site during cutover" failure mode.
  - Alternatives + future scope (e2 migration, multi-cloud, freshness drill).
- **`bin/install-idrive-on-kodiak.sh`** — helper:
  - Pre-flight (curl/gzip/perl present, /opt has space, ZFS mount status of saratoga subtree printed).
  - Downloads iDrive Linux client.
  - Extracts + chmods.
  - Hands off to iDrive's interactive installer.
  - Prints the post-install configuration template (backup sets, manual first-push command, cron entry shape, what's NOT yet done).
  - Explicitly NOT scripting iDrive's interactive prompts — those will change, and we'd rather type them than guess wrong.
- **`doc/GAPS.md` §1.2** updated to reflect "design committed, execution pending."

Implementation slices still to do (per ADR-005):
1. Mount saratoga archive subtree (`zfs set canmount=on` + `zfs mount`).
2. Run interactive installer; configure backup sets.
3. First manual push (~24-72h).
4. Restore drill from iDrive.
5. Daily cron entry.
6. Decommission workstation device on iDrive.
7. Reclaim `/kodiak00/data-00/` redundant subtrees (~2.1 TB) per `data-organizer/MIGRATION-CHECKLIST.md`.
8. CREDENTIALS.md update for iDrive account + private encryption key.

### Added — msmtp + gmail forwarder for cron mail (closes GAPS.md §4.3)

Cron mail now reaches the operator's external inbox instead of piling up at `/var/mail/ldavis` for nobody to read.

- **`msmtp` + `msmtp-mta`** installed. `/usr/sbin/sendmail` symlink now points at `/usr/bin/msmtp`. exim4 stopped + disabled (still installed for quick rollback).
- **`~ldavis/.msmtprc` + `~tourbillon/.msmtprc`** — per-user msmtp configs (mode 600). Per-user keeps the gmail app password's exposure narrow (each user reads only their own .msmtprc). Configured for `smtp.gmail.com:587` with TLS + auth.
- **Gmail app password** (16-char, generated at https://myaccount.google.com/apppasswords, labeled "kodiak msmtp"). Documented in `doc/CREDENTIALS.md` with rotation path.
- **Crontabs updated**: `MAILTO=lynchdavis0@gmail.com` in both `configs/cron/ldavis-crontab` and `configs/cron/tourbillon-crontab`. Cron hands the message directly to msmtp with an external recipient — no `.forward` or alias-resolution needed.
- **Verified**: three test sends (ldavis manual, tourbillon manual, tourbillon cron-style) all accepted by gmail with `250 2.0.0 OK`; both operator-side emails arrived.
- **New failure mode flagged in GAPS.md**: if the app password is revoked, msmtp logs a 535 auth error and the cron mail is lost (no queue/retry). Future-improvement: a check that greps `~/.msmtp.log` for recent auth failures.

### Reorganized — verification scripts moved to `tests/`

Verification scripts (the ones that run on a schedule and produce yes/no health verdicts) were sharing `bin/` with operator-facing CLI / setup / teardown / apply scripts. Two different categories living in one place; now split.

- **`tests/`** (new directory): scripts that *verify* the backup system is healthy. Silent on success, alarms on failure. Cron-friendly.
- **`bin/`** (unchanged in role): scripts the operator runs to *do* something — invoke the CLI, bootstrap a host, apply config.
- **Moved**:
  - `bin/check-saratoga-replication.sh` → `tests/check-saratoga-replication.sh`
  - `bin/restore-drill.sh` → `tests/restore-drill.sh`
- **Added — `tests/test-restore-drill.sh`** — self-test of the restore drill. Runs the drill in four shapes (happy verbose, happy silent, nonexistent host, symlink file) and confirms each behaves correctly. Captures the four ad-hoc test cases that surfaced during the original drill development. Not on cron (hits live hosts); run manually after changing the drill script.
- **Added — `tests/README.md`** — table of what's in tests/, exit-code contracts, conventions (silent on success, `--verbose` flag, `set -uo pipefail`, no side effects).
- **Crontab** (ldavis) updated to point at the new paths; `configs/cron/ldavis-crontab` likewise. PLAYBOOK + GAPS + ADR-004 references updated.

### Added — `bin/restore-drill.sh` + monthly cron (closes GAPS.md §1.3 for hosts)

GAPS.md §1.3 flagged that no actual restore drill had ever been performed — the docs described it but nobody ran it. Fixed: scripted the drill end-to-end and wired it to cron so it runs without anyone remembering.

- **`bin/restore-drill.sh <host> [<file>]`** — three checks anchored on sha256:
  1. Mirror copy on kodiak hashes to X.
  2. Live source on the target hashes to X (mirror == source as of last sync).
  3. Reverse-rsync the mirror to /tmp on the target → hashes to X (the restore-direction pipeline works).
  Refuses symlinks (they can cross-path outside the backed-up subtree — found this the hard way during the first manual drill against `/etc/os-release` → `../usr/lib/os-release`, where `/usr` isn't in the backup). Silent on success (cron-friendly); `--verbose` shows all three hashes.
- **`configs/cron/ldavis-crontab`** — new monthly entries: `30 6 1 * *` (arrow-iii) and `35 6 1 * *` (pilatus). Silent on success; cron mails any failure via `MAILTO=ldavis`.
- **First drills executed 2026-05-27** against both hosts — both passed with matching three-way hashes.
- **GAPS.md** updated to reflect §1.3 closed for hosts; saratoga-side drill (zfs send|recv test) still open as a follow-up.

### Fixed — `tourbillon status` works for the operator without sudo

After the ADR-004 migration, `tourbillon status` as the operator (ldavis) reported "40 never / 2 never" for everything because the CLI was reading state from `$HOME/.local/state/tourbillon` — i.e., ldavis's empty home, not tourbillon's where state actually lives. Running as tourbillon got correct A2 state but missed the saratoga env (still in ldavis's home, used by A1). Neither user produced a complete view in one invocation.

- **`bin/tourbillon`**: state path no longer derived from `Path.home()`. New constant `TOURBILLON_STATE_DIR` defaults to `/var/lib/tourbillon/.local/state/tourbillon` regardless of which user is running the CLI (env var override available for testing). Read-only commands (`status`, `*_issues`, etc.) now work for any user with read access to the state subtree.
- **Filesystem perms**: `/var/lib/tourbillon` opened from `700` to `755`; the state subtree pre-created at `755`. Secrets (`~tourbillon/.ssh/` at `700`, `~tourbillon/.config/tourbillon/env` at `600`) stay tight. State files contain timestamps + sizes + repo names — no secrets, safe to be operator-readable.
- **`bin/bootstrap-kodiak-tourbillon.sh`**: now does the perm-opening + pre-creates the state subtree at the right modes, so a kodiak rebuild gets this for free.

Operator can now run a full status check as themselves with one command:
```
source ~/.config/saratoga/env && bin/tourbillon status
```
Shows saratoga DR, repos, hosts, pool, and drive in one screen.

### Added — `pilatus` (linux, 192.168.1.59) bootstrapped + first-seeded; preflight checks in bootstrap-from-kodiak scripts

Second host onboarded under the post-ADR-004 model, and the validation of the hardening work from earlier today. Where arrow-iii's bootstrap took ~an hour of debugging (chpasswd hang, missing rsync, missing kodiak sudoers, stale chown), pilatus's took ~5 minutes including the 18 GB first seed.

- **`configs/hosts/pilatus.toml`** — `host = "192.168.1.59"`, `paths = ["/home", "/etc"]` (same shape as arrow-iii; everything else inherited from `defaults.toml`).
- **`/etc/hosts`** on kodiak updated: `pilatus` now points at the LAN IP `192.168.1.59`. The previous `192.168.7.50 pilatus tbm930` line was split — pilatus moved to the LAN IP; `tbm930` kept at `192.168.7.50` (different host, same VPN/subnet).
- **First seed**: 18.0 GB transferred in 2.7 minutes (~110 MB/s, gigabit saturated). 83,376 files under `/home` (three user homes: ldavis, cyfirdev, stephen — numeric uids preserved), 1,269 under `/etc`. ZFS dataset auto-created and chowned to tourbillon via the sudoers entries from earlier today.
- **`bin/bootstrap-from-kodiak.sh` + `-single-user.sh`** — added a `preflight()` function that runs before any state-changing step. Checks: (a) per-host `configs/hosts/<host>.toml` present, (b) kodiak `tourbillon` service user exists, (c) hostname resolves OR `<ip>` arg given, (d) target port 22 reachable. All checks run; failures accumulate; script bails with the full list (no fix-one-retry-fix-next dance). Surfaced by the operator during pilatus setup: "shouldn't all of these tests, pre-flight be scripted?" — yes, fixed.

Host backup fleet now:
```
HOST        STATE   SIZE       NOTE
arrow-iii   ok      628.0 MB   minimal-use linux
pilatus     ok      14.5 GB    /home with 3 users
```

Cron will sync each at their `5,35`-of-an-hour window once their 24h interval elapses; both currently fresh.

### Added — canonical crontabs checked in under `configs/cron/`

Following the ADR-004 refactor and arrow-iii first-seed, the two live crontabs (ldavis's saratoga monitoring entry; tourbillon's A2 sync entries) only existed in the running cron daemon — not in the repo. A kodiak rebuild would have meant retyping them from CHANGELOG archaeology.

- **`configs/cron/ldavis-crontab`** — the operator's crontab. One entry: daily `0 8` saratoga replication freshness check.
- **`configs/cron/tourbillon-crontab`** — the service user's crontab. Two entries: `*/30` repos sync (sources env file), `5,35` hosts sync.
- **PLAYBOOK section 9b** (new) — install commands: `crontab configs/cron/ldavis-crontab` and `sudo crontab -u tourbillon configs/cron/tourbillon-crontab`. One operation each, no per-line retyping.

Both files are the exact `crontab -l` output at commit time, including comment headers, so reading the file is the same experience as reading the live crontab. No drift.

### Hardened — bootstrap scripts capture every gap surfaced by arrow-iii's first seed

While attempting to re-bootstrap arrow-iii under the ADR-004 model, hit four undocumented gotchas in a row. Captured each one into the setup scripts so a kodiak rebuild (or any subsequent host onboarding) doesn't repeat the dance:

- **`bin/bootstrap-tourbillon-user.sh`** — major hardening:
  - **Pre-flight checks** for required tools (openssl, visudo, useradd, usermod, passwd). If any is missing, fail with a clear message rather than hang halfway.
  - **rsync auto-install** if missing. Minimal Debian installs don't ship rsync — without it the backup pulls just fail with cryptic "command not found" inside the rsync protocol stream. Now installed via apt-get (or dnf) before anything else proceeds.
  - **Replaced `chpasswd` with `usermod -p` + openssl-precomputed sha512crypt hash.** chpasswd goes through PAM and hangs indefinitely on some Debian stacks (sssd, fingerprint helpers, etc.) — caught us twice during arrow-iii bootstrap, each time freezing the script after the "creating user" message. usermod writes /etc/shadow directly with no PAM detour. Sentinel "→ password set" log line makes the milestone visible.
  - **Final summary** now prints sudoers path, rsync binary path + version, and the one-time password block — separate from the rest of the output so it's easy to copy.

- **`bin/bootstrap-kodiak-tourbillon.sh`** (new) — one-shot kodiak-side setup. Idempotent. Captures everything that *was* done by hand during the ADR-004 migration session so a fresh kodiak can stand up A2 without reading the changelog archaeology:
  - Creates the `tourbillon` system user (locked password).
  - Installs `/etc/sudoers.d/tourbillon` with the three narrow NOPASSWD entries the runtime needs: `zfs create backups-00/hosts/*`, `chown tourbillon:tourbillon /kodiak00/backups-00/hosts/*`, `rsync`.
  - `chown -R tourbillon:tourbillon` on `/kodiak00/backups-00/{repos,hosts}` if those datasets exist (PLAYBOOK section 3 creates them).
  - Final summary lists what the script did NOT do (env file, crontab, per-host keys) so the operator can complete those steps.

- **`bin/tourbillon`** (`ensure_host_dataset`) — fixed a latent bug: after `sudo zfs create` of a child dataset, the mountpoint was being chowned to `ldavis:ldavis`. Pre-ADR-004 that was correct; now it should be `tourbillon:tourbillon`. The chown command is in the sudoers added by `bootstrap-kodiak-tourbillon.sh`. The bug was latent because the host-sync code path had never actually been exercised end-to-end before — arrow-iii is the first host to actually first-seed.

- **PLAYBOOK section 3** — now references `bin/bootstrap-kodiak-tourbillon.sh` as the one-shot prereq for the dataset creation steps. Removes the inline useradd / sudoers / chown commands (now lived in the script). Operator-readable; less drift potential.

The four gotchas, in order of how we hit them on arrow-iii:
1. Bootstrap script hangs at `chpasswd` after `useradd` — PAM-related, indistinguishable from a deadlock.
2. Operator pastes a recovery chain into the wrong terminal (Mac instead of arrow-iii ssh) — chain's `usermod` silently fails on macOS but the rest of the chain runs, producing a misleading "PASSWORD: ..." output. (Not a script bug per se but documented as a cautionary tale.)
3. rsync not installed on arrow-iii — Debian minimal install doesn't include it.
4. `sudo: a password is required` for both `zfs create` and `rsync` on kodiak — tourbillon's sudoers on kodiak hadn't been provisioned (was implied but never installed as part of the migration).

### Refactor — kodiak-side service user (ADR-004): A2 stops running as `ldavis`

Architectural drift correction surfaced during the bumpy arrow-iii bootstrap: A1 had an explicit "service user, not the operator" design (`tnreplicate`), but A2 implementation drifted into running as `ldavis` (cron entries, SSH keys, dataset ownership, token env all on the operator's interactive account). The operator caught it; this refactor brings A2 in line with A1.

- **`doc/ADR-004-kodiak-side-service-user.md`** — captures the decision: dedicated `tourbillon` system user on kodiak owns all A2 runtime state. Same name as the CLI binary and the target-side service account (one concept, three manifestations). Pairs with `tnreplicate` for A1.
- **Created `tourbillon` system user on kodiak** (uid 996, home `/var/lib/tourbillon`, password locked). Access via `sudo -u tourbillon` from ldavis; no interactive SSH login enabled.
- **Migrated runtime state**: `~ldavis/.config/tourbillon/env` (github + bitbucket tokens) → `~tourbillon/.config/tourbillon/env`; `~ldavis/.local/state/tourbillon/` (42 state files: 40 repos + arrow-iii host) → `~tourbillon/.local/state/tourbillon/`. Verified env-readable + sample state-readable as the new user before deleting originals.
- **Reassigned ZFS dataset ownership**: `/kodiak00/backups-00/repos` (40 repo mirrors, ~278 MB) and `/kodiak00/backups-00/hosts` are now owned by `tourbillon:tourbillon`. Repo data untouched in content; only ownership flipped.
- **Migrated cron entries**: removed the A2 `*/30` repos-sync and `5,35` hosts-sync from ldavis's crontab; installed equivalents on `tourbillon`'s crontab (MAILTO=ldavis preserved so failure mails still reach the operator). The A1 monitoring entry (`0 8` `check-saratoga-replication.sh`) stays on ldavis — it's monitoring, not running backups.
- **Refactored bootstrap scripts** (slice 6 in ADR-004) — both flows now accept an optional `<ip>` argument and auto-add `<ip> <hostname>` to kodiak's `/etc/hosts` if hostname doesn't resolve yet. Eliminates the manual "edit /etc/hosts first" step the operator hit during the arrow-iii session. Both scripts also pass `-o StrictHostKeyChecking=accept-new` to `ssh-copy-id` and every subsequent `ssh` call — auto-trusts the target's host key on first sight (TOFU done right), eliminating the manual `ssh-keyscan` dance. Keygen + ssh-copy-id + verify + lock all happen as the kodiak `tourbillon` user via `sudo -u tourbillon -H`.
- **Discarded orphan**: `~ldavis/.ssh/id_ed25519_tourbillon_arrow-iii{,.pub}` — the target side had been cleaned via the new `bin/cleanup-tourbillon-host.sh`, making this kodiak-side keypair dead. Fresh keypair will be generated under `~tourbillon/.ssh/` when arrow-iii is re-bootstrapped.
- **Docs updated**: CREDENTIALS.md (env + key paths now point at `~tourbillon/`), PLAYBOOK.md (dataset setup section now creates `tourbillon` user and chowns datasets to it), ADR-002 + ADR-003 (cross-references added pointing at ADR-004 since both ADRs were written assuming ldavis was the runtime user).
- **New utility**: `bin/cleanup-tourbillon-host.sh` (committed earlier today, 85d5b87) — undoes everything `bootstrap-tourbillon-user.sh` installs on a target. Used to wipe arrow-iii so it can be re-bootstrapped cleanly under the new model.

This refactor was triggered by the operator's question during the arrow-iii bootstrap:

> we made a decision that ldavis is NOT the user of the backups, didn't we? i thought we created a user backups since backup was taken.

They were right. The principle from A1 had never been carried over to A2.

Smoke tests after migration: `sudo -u tourbillon bin/tourbillon repos sync --quiet` and `sudo -u tourbillon bin/tourbillon hosts sync --quiet` both exit 0. Cron crontab `-l -u tourbillon` shows expected entries. arrow-iii bootstrap under the new model still pending (clean target + refactored scripts ready).

### Added — A2 host backups, slice 5d (`tourbillon status` Hosts rollup)

- **`bin/tourbillon`**: new `hosts_summary_dict()` parallel to `repos_summary_dict()`. One-pass walk over per-host configs + state. Returns counts (with `unreachable` as its own slot — powered-off ≠ failed), total mirror size, oldest/newest sync ages.
- New `== Host backups (backups-00/hosts) ==` section in `print_status()`, between Repos and Pool. Output style matches Repos: one-line tally, oldest/newest if any. Friendly "(no hosts configured)" line when the directory is empty.
- Top-level `tourbillon status` now covers all three subsystems (saratoga DR, repos, hosts) on one screen.

### Added — A2 host backups, slice 5a (HOSTS_RESTORE.md)

- **`HOSTS_RESTORE.md`** — restore companion to `SARATOGA_RESTORE.md`. Covers single-file recovery, directory tree restore, full host rebuild for both multi-user and single-user modes. Mac and Windows path variants documented. Includes a quick-reference table at the bottom. Named `HOSTS_RESTORE` (not `LINUX_RESTORE`) since it covers all OS variants.
- README pointer updated to include the new doc.

### Added — A2 host backups, slice 5b + 5c (sanoid policy + cron wiring)

- **Sanoid policy for `backups-00/hosts`** — recursive snapshot retention (30 daily / no hourly/monthly), same template shape as `backups-00/repos`. Recursive so each per-host child dataset (created at first-seed time) gets its own snapshot timeline automatically. Config in `configs/sanoid/sanoid.conf` and deployed to `/etc/sanoid/sanoid.conf`.
- **Cron entry on `ldavis`** at `5,35 * * * *` — `tourbillon hosts sync --quiet`. 5-minute offset from the repos sync (`*/30`) so they don't fire at the same minute. Silent on the normal "host offline / nothing due" case; one-line summary when work happens; failures to stderr → cron mail.

The host-backup subsystem now runs autonomously the moment a host gets bootstrapped + first-seeded. Until arrow-iii is bootstrapped, the half-hour cron firings silently record "unreachable" and exit clean. Sanoid will start producing per-host snapshots automatically when each host's child dataset comes online.

### Added — A2 host backups, slice 4 (single-user mode + declarative defaults)

- **`doc/ADR-003-host-backups-single-user-mode.md`** — captures the multi-user-vs-single-user architectural fork. One config knob (`sudo_required`) distinguishes the two modes. Includes Windows readiness checklist (OpenSSH Server + cwRsync) for the day a Windows target arrives.
- **`configs/hosts/defaults.toml` rewritten as declarative**: every settable field appears in the file with its default value + a one-line comment. No defaults hidden in code. `ssh_key` is now a templated default `~/.ssh/id_ed25519_tourbillon_{host}` (the `{host}` placeholder is substituted with the per-host config's basename at runtime).
- **`configs/hosts/excludes/mac-user.txt`** — new exclude file for single-user macOS targets. Ported wholesale from `~/development/systems-tools/data-organizer/excludes/lynchmbp.txt` (battle-tested during the migration). Trash (`~/.Trash/`) is INCLUDED per the `safety-nets-for-scratch` policy; 30-day kodiak-side snapshot retention covers the recovery case.
- **`configs/hosts/excludes/linux-user.txt`** — minor additions caught during the diff against lynchmbp.txt: `*.egg-info/` (Python build artifacts), `.cargo/git/` (Rust git checkout cache).
- **`bin/tourbillon` updates**:
  - `resolve_ssh_key()` reads the templated `ssh_key` value from config and substitutes `{host}`. No more code-only fallback (the default is now in `defaults.toml`).
  - `rsync_one_path()` honors `sudo_required`: omits `--rsync-path='sudo /usr/bin/rsync'` when false. Single-user hosts get a plain `rsync --server` invocation as their existing user.
- **`bin/bootstrap-from-kodiak-single-user.sh`** — wrapper script for single-user host onboarding. Generates per-host keypair → ssh-copy-id to the operator's existing user → verify → print per-host config template. No target-side script needed; no password-lock dance (the user's password stays the operator's own).
- **`doc/CREDENTIALS.md`** — updated to cover both bootstrap flows (multi-user vs single-user) under the per-host keypair entry.

### Revised — slice 1 backup-user model (per-host keys, ssh-copy-id flow)

Slice 1 originally landed with a single shared SSH key (`~/.ssh/id_ed25519_backup`) authorized on every host's `backup` user. Reviewed and revised to a per-host key model — compromise of one host's key opens only that one host. Same files / same patterns; the only "structural" change is one-key → key-per-host plus the username choice.

- **`tourbillon` is the target-side user** (replaces the `backup` placeholder, which collided with Debian's default `backup` user uid=34 anyway).
- **Per-host SSH keypair**, kodiak-side, at `~/.ssh/id_ed25519_tourbillon_<hostname>`. Generated at bootstrap; one keypair per target host.
- **`bin/bootstrap-tourbillon-user.sh`** (target-side, replaces the old `bootstrap-backup-user.sh`) — creates the `tourbillon` user with a randomly-generated temporary password + the narrow sudoers entry (NOPASSWD on `rsync --server *` and `passwd -l tourbillon`). Prints the password for one-time use by ssh-copy-id.
- **`bin/bootstrap-from-kodiak.sh`** (new, kodiak-side) — generates the per-host keypair, runs `ssh-copy-id` (interactive paste of the temp password once), verifies key-auth works, then locks the target's tourbillon password (key-only thereafter). One-shot per host.
- **`configs/hosts/defaults.toml`**: `ssh_user = "tourbillon"`. `ssh_key` is no longer in the file — tourbillon derives it as `~/.ssh/id_ed25519_tourbillon_<config-basename>` automatically. Per-host configs can override if a non-default path is wanted.
- **`bin/tourbillon`**: new `resolve_ssh_key(host_cfg)` helper does the convention-based lookup. `hosts ping` already uses it.
- **Deleted the slice-1 `~/.ssh/id_ed25519_backup`** (had never been distributed) and removed `bin/bootstrap-backup-user.sh` from the repo.
- **`doc/CREDENTIALS.md`** updated: per-host keypair model with the new bootstrap flow.

### Added — A2 host backups, slice 3 (tourbillon hosts sync — real rsync)

- **`tourbillon hosts sync`** — full implementation. SSH-probes each candidate host first; on reachable hosts, ensures the per-host ZFS dataset (`backups-00/hosts/<name>`) exists (auto-creates if missing, chowns to ldavis), then rsync-pulls each configured `paths` entry from the target.
  - rsync flags: `-avHAX --delete --numeric-ids --partial --stats` with `--exclude-from=configs/hosts/excludes/linux-user.txt`.
  - Target-side runs as root via `--rsync-path='sudo /usr/bin/rsync'` matching the narrow sudoers entry the bootstrap installs.
  - Kodiak-side rsync runs via `sudo -n` so file ownership on the mirror reflects source uids/gids.
  - Per-path subdir on kodiak: `/kodiak00/backups-00/hosts/<host>/<basename(path)>/` (e.g., `/home/` → `.../arrow-iii/home/`).
  - Exit codes 23 (partial: permission-on-one-file) and 24 (file-vanished-during-walk) treated as soft warnings, not failures.
  - Flags: `--name HOST` `--force` (skip interval check) `--dry-run` (probe only) `--quiet` (cron-friendly silence on no-op).
  - State writes: `last_attempt_at` / `last_reachable_at` or `last_unreachable_at` / `last_success_at` / `last_size_bytes` (from `zfs list -p -o used`) / `last_duration_s` / `last_error`.

### Note — bin/tourbillon at 1762 lines (refactor candidate)

After slice 3 the single-file CLI is past the "consider splitting" threshold I'd flagged at ~1200. Still readable (well-sectioned with `# ----------` headers), but worth refactoring into `src/tourbillon/{repos,hosts,status,providers,...}.py` modules when the next big chunk lands. Not blocking; on-deck.

### Added — A2 host backups, slice 2 (tourbillon hosts CLI plumbing)

- **`tourbillon hosts ping <host>`** — SSH-probe a configured host's reachability right now. Exits 0 if reachable, 1 otherwise. The probe uses `BatchMode=yes` + short ConnectTimeout so it can't hang.
- **`tourbillon hosts status [--name HOST]`** — read-only table of every configured host. Columns: HOST, STATE (ok/due/unreachable/FAILED/NEVER), LAST OK, LAST SEEN, SIZE, NOTE. Pure state-file read; no SSH probes inline.
- **`tourbillon hosts issues [--quiet]`** — filtered to non-ok hosts. Cron-friendly with --quiet (silent when all clean).
- **`tourbillon hosts sync`** — stubbed; lands in slice 3.
- **`configs/hosts/arrow-iii.toml`** — first per-host config. `host = "192.168.1.65"`, `paths = ["/home", "/etc"]`, defaults inherited. Active immediately (status shows it as NEVER state pending bootstrap + first seed).

### Added — A2 host backups, slice 1 (foundations)

- **`doc/ADR-002-host-backups-linux.md`** — design for the linux host backup subsystem. Builds on ADR-001's patterns; per-host TOML configs + state files; rsync over SSH with intermittent-reachability handling; dedicated `backup` user on each target. Five decisions resolved during initial review.
- **`bin/bootstrap-backup-user.sh`** — run-on-target script that creates the `backup` user, installs the kodiak-side pubkey into `authorized_keys`, and drops a narrow sudoers entry (`NOPASSWD: /usr/bin/rsync --server *`). Idempotent.
- **`configs/hosts/defaults.toml`** — system-wide defaults (`paths = ["/home"]`, `schedule_when_up = "24h"`, ssh user/key, target dataset).
- **`configs/hosts/excludes/linux-user.txt`** — shared rsync excludes for user home backups. Skips language toolchain caches, browser data, IDE state, VM/container disks, build artifacts. Trash is INCLUDED per the `safety-nets-for-scratch` policy.
- **SSH keypair `kodiak-backup`** (outbound) at `~/.ssh/id_ed25519_backup`. ed25519, no passphrase. Single key across all hosts. Documented in `doc/CREDENTIALS.md`.
- **ZFS dataset `backups-00/hosts`** (canmount=on, recordsize=128K, ldavis-owned). Each linux host gets a child dataset created at first-seed time.

## 2026-05-25

### Added
- `bin/tourbillon status` — top-level rollup, one-screen "is everything OK?" view. Four sections: Saratoga DR (replication state via TrueNAS API), Repo mirrors (counts + oldest/newest sync age), Pool health (`zpool list` + `zpool status` summary, next-scrub timer firing), Drive health (`smartctl` key attrs + last self-test). Each section degrades gracefully (prints `(unavailable) …` with the reason) if its data source isn't reachable.
- `bin/tourbillon repos status` — per-repo table (state, age of last success, size, error/interval). `--name SLUG` / `--provider {github,bitbucket}` filters; summary line at the bottom (`N ok | N due | N failed | N never | total MB`).
- `bin/tourbillon repos issues` — filtered view that only shows repos NOT in `ok` state. Exits non-zero when issues exist. `--quiet` for cron-style "silent on healthy" use.
- **Monthly `zpool scrub` on `backups-00`** — enabled via the shipped `zfs-scrub-monthly@backups-00.timer` (systemd, ships with `zfsutils-linux`). Fires on the 1st of each month with up to 1h jitter, uses `zpool scrub -w` so the unit blocks until completion. ~7-8h wall clock per run on the 4 TB drive. Next fire: 2026-06-01. Catches silent corruption proactively, even though single-disk pool can't self-repair.
- **Sanoid policy on `backups-00/repos`** — 30 days of daily snapshots, no hourly/monthly. Config at `configs/sanoid/sanoid.conf` in the repo, deployed to `/etc/sanoid/sanoid.conf`. `sanoid.timer` (every 15 min) handles the rest. First snapshot taken on install. Closes the time-machine loop on the repo data; the saratoga-side datasets keep their TrueNAS-replication-task retention as before.
- `bin/tourbillon repos sync` — clones (first-time) or updates (incremental, `--prune`) mirrors for every repo in `configs/repos/`. `--name SLUG`, `--provider`, `--force`, `--dry-run`, `--quiet` supported. State written per-repo at `~/.local/state/tourbillon/repos/{provider}/{owner}/{name}.json`. Default cadence 24h via `interval` field on the per-repo config (overrideable for active dev).
- `tourbillon repos sync --quiet` — for cron use. Silent on the normal "nothing due" case so cron sends no mail; one-line summary to stdout when work happens; failure lines + summary to stderr.
- Cron entry on `ldavis` (kodiak): `*/30 * * * *  . $HOME/.config/tourbillon/env && tourbillon repos sync --quiet`. Sync now runs autonomously.
- `bin/tourbillon repos discover` — enumerates upstream repos via the GitHub + Bitbucket REST APIs, auto-creates per-repo TOML configs under `configs/repos/`, auto-commits the new configs (local-only, never pushed). Orphan detection (config present, no upstream) reported in output.
- `bin/tourbillon` — argparse-driven CLI skeleton; other subcommands (`status`, `health`, `logs`, `perf`, `repos status/prune`) stubbed.
- ZFS dataset `backups-00/repos` (recordsize 128K, canmount=on, owned by `ldavis`) — destination for bare-repo mirrors.
- `configs/repos/` populated by first `discover` run: 40 repos catalogued (16 GitHub + 24 Bitbucket).
- `bin/restructure-snapshot-naming.sh` — idempotent API-driven fix for the snapshot-task naming collision. Renames parent-scope task schemas to distinct values (`auto-tank-*`, `auto-media-*`).
- `~/.config/saratoga/env` — persisted location for `TRUENAS_API_TOKEN` (mode 600, kodiak-local, not git-tracked) so future shells and cron find the API token.
- `~/.config/tourbillon/env` — persisted location for GitHub + Bitbucket credentials (mode 600, kodiak-local). Atlassian API tokens (ATAT-prefixed) are the migration path off deprecated Bitbucket app passwords.
- `doc/` directory — name origins and explanations. `doc/NAMING.md` covers tourbillon, backups-00, tnreplicate. `doc/CREDENTIALS.md` lists every secret + rotation paths. `doc/ADR-001-repo-mirror.md` records the design decision for the repo-mirror subsystem.
- Tourbillon chosen as the name for the operator CLI (rationale in `doc/NAMING.md`).

### Changed
- Snapshot task 6 (`tank` recursive): `naming_schema` from `auto-%Y-%m-%d_%H-%M` to `auto-tank-%Y-%m-%d_%H-%M`; `schedule.minute` returned to `0` (the 02:05 offset workaround dropped).
- Snapshot task 7 (`media` recursive): `naming_schema` to `auto-media-%Y-%m-%d_%H-%M`.
- Replication tasks 1 and 2: `also_include_naming_schema` adds the legacy `auto-%Y-%m-%d_%H-%M` for the 2-week transition.

### Documented
- Step 6 of PLAYBOOK setup section now specifies `~/.config/saratoga/env` as the canonical token storage location.
- (Parallel-session commit `f98328c`) Snapshot-task scope/schedule collision gotcha — wired into Final-Shape, Adding-a-new-target step 2, and the dead-ends table.

### Operational reminders
- **2026-06-08**: drop `also_include_naming_schema` entries from replication tasks 1 and 2 once the old `auto-%Y-%m-%d_%H-%M` snapshots have aged out via 2-week retention. The calendar entry exists for a reason; future-us is encouraged to use it.
- **2027-05-24**: rotate the Bitbucket/Atlassian API token before it expires. Path + details in `doc/CREDENTIALS.md`. Aim for at least a week of overlap.

## 2026-05-24

### Added — A1 saratoga DR backup operational
- `backups-00` ZFS pool on `/dev/sdb` (WD Red 4TB, freshly wiped): `ashift=12`, `compression=lz4`, mountpoint `/kodiak00/backups-00`.
- Destination datasets `backups-00/saratoga{,/tank,/media}` with `canmount=noauto` (sidesteps the Linux kernel mount-permission gate on `zfs recv`).
- `tnreplicate` system user (uid 997) on kodiak. Sudoers entry granting NOPASSWD on `/usr/sbin/zfs` and `/usr/sbin/zpool`.
- TrueNAS-side: SSH keypair `kodiak-tnreplicate`, SSH connection `kodiak`, replication tasks `tank → backups-00/saratoga/tank` and `media → backups-00/saratoga/media`.
- **First seed completed:** tank 1.99 TiB + media 425 GiB.
- `PLAYBOOK.md` — operational record + four dead-ends from the failed pull-via-syncoid attempt.
- `SARATOGA_RESTORE.md` — restore scenarios from single-file to full DR.
- `bin/apply-media-tasks.sh` — API-driven template-based task creation.
- `bin/dump-saratoga-config.sh` — refreshes `configs/` from the TrueNAS REST API.
- `bin/check-saratoga-replication.sh` — kodiak-side stale-snapshot monitor; wired as `ldavis` crontab daily 08:00.
- `configs/` — live JSON dumps + JSON templates for new tasks.

### Removed
- `src/backup_server/`, `tests/`, `servers/`, `pyproject.toml`, `Taskfile.yml`, `backup-use-cases.txt`, `.pytest_cache/`, `.ruff_cache/` — the NFS-era Python tool (obsolete since the migration; framework design out of scope for targeted personal infra).
- `scripts/backup-saratoga.sh`, `scripts/backup-photography-parallel.sh`, `scripts/collect-saratoga-state.sh` — pre-migration NFS rsync scripts (one-shot, mission accomplished).
- `scripts/replicate-saratoga.sh` — abandoned pull-via-syncoid attempt.
- `USE_CASES.md`, `TODO.md`, prior `CLAUDE.md`, `POST-MIGRATION-PROMPT.md` — obsolete docs (superseded by `PLAYBOOK.md`).
- `.gitignore` trimmed of Python-specific entries.
