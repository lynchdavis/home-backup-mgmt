# GAPS

What this backup system doesn't do yet, and why it matters. Review after each
major change and at least every six months. Planned work is in `ROADMAP.md`;
history is in `CHANGELOG.md`.

**Last reviewed:** 2026-12-22, against the live systems.

**State:** A1 (saratoga → kodiak), A2 (6 hosts, 45 repo mirrors) and A3 (iDrive)
are all running. `backups-00` is on the RAID-10, 58% full.

Section numbers are cited from code and other docs, so closed sections keep
their number.

---

## Tier 1: could lose data

### 1.1 Pool on a single disk: closed 2026-11-17

`backups-00` moved to the RAID-10 (ADR-012). ZFS still sees one device, so a
scrub detects corruption but can't repair it.

### 1.2 Off-site copy: closed, with a known scope

iDrive has run daily since 2026-06-01. What is and isn't covered is listed in
`IDRIVE_RESTORE.md`. Hosts still missing: §2.6. Two macOS icon-cache files under
`hosts/lynchmbp` fail on every run; they aren't user data.

### 1.3 Restore drills: closed

- Hosts: `tests/restore-drill.sh`, monthly for arrow-iii and pilatus.
- saratoga: `tests/saratoga-restore-drill.sh`, monthly.
- iDrive: by hand, one file and one 160-file directory (2026-09). A restore of
  hundreds of GB is untested.

## Tier 2: coverage holes

### 2.1 LynchMBP sync reliability: closed 2026-09-23

Fixed with a per-host lock and an rsync timeout. It now syncs normally.

### 2.2 No Windows host

Steps are in ADR-003. Nothing to do until a Windows machine joins.

### 2.3 kodiak backs up to itself

Since 2026-11-05 kodiak's `/etc`, `/root`, `/home`, `/usr/local`, crontabs and
tourbillon state are mirrored to `backups-00/hosts/kodiak`. That survives a
boot-disk failure, but not the loss of the machine (§2.6).

### 2.4 `/kodiak00/data-00` is only partly covered

1.4 TB of old bulk data, with no snapshots.

- **Off-site:** `videos/`, `archive/`, `backups/host-backups/dev-01-cyfir`, and
  the personal parts of `backups/Alex Backup` and `backups/ldavis-FP-mbp`.
- **Not off-site, accepted:** `host-backups/2024-02-07-LynchMBP` and
  `2026-05-19-LynchMBP` (~1 TB; the live `hosts/lynchmbp` mirror is enough),
  `virtualbox/`, `iso/`, `applications/`.

### 2.5 LynchMBP exclude-file bug: closed 2026-09-30

rsync's `--exclude-from` treats `#` as a comment only at the start of a line. A
trailing comment becomes part of the pattern, which then matches nothing. Keep
comments on their own line. `MobileSync/` is deliberately kept on kodiak and
excluded from iDrive.

### 2.6 Two hosts are not off-site

`hosts/kodiak` and `hosts/meridian` were added after the iDrive backup set was
last edited, and neither is in it (checked 2026-12-22). `hosts/kodiak` matters
most: it holds the tourbillon SSH keys, crontabs and `/etc` needed to rebuild the
backup server.

**Fix:** add both paths through iDrive's "Edit backup set" menu. New hosts don't
join the set by themselves, so do this whenever a host is onboarded.

### 2.7 Nothing alerts when a host stops backing up

An offline host is skipped silently, by design. arrow-iii and pilatus have not
synced for six months and show only as `unreachable`.

**Fix:** a `stale_after` threshold per host (see `ROADMAP.md`).

### 2.8 iDrive credentials aren't in the inventory

`CREDENTIALS.md` has no entry for the iDrive login or its private encryption key.
If a private key is set and lost, the off-site copy can't be read. Confirm both
are in 1Password, then add the entry.

## Tier 3: monitoring

### 3.1 Capacity alert: closed 2026-11

The hourly health check (ADR-011) warns at 90% and mails at 95%.

### 3.2 No stale-mirror detection

A repo deleted or moved at GitHub/Bitbucket keeps its local mirror with no notice.

### 3.3 No token expiry reminder

The Bitbucket token expires (date in the Atlassian account); the GitHub token
doesn't. An expired token makes the repos sync fail and mail, so it isn't silent.

### 3.4 `last_size_bytes` undercount: closed

It now records the dataset's real size.

## Tier 4: small or latent

### 4.1 No host-retirement procedure

A retired host keeps being probed until its `configs/hosts/<name>.toml` is
removed. Its dataset, SSH key and iDrive entry also need cleaning up by hand.

### 4.2 `backups-00` isn't encrypted at rest

A stolen kodiak is readable. Fixing it means a new pool and a full copy.

### 4.3 Cron mail can fail silently

Mail goes through msmtp to Gmail. If the app password is revoked, mail is lost and
the only trace is a `535` error in `~/.msmtp.log`. A missing Sunday summary is the
warning sign.

### 4.4 TrueNAS REST API: closed 2026-12-22

Every caller uses `bin/saratoga_api.py` (JSON-RPC over WebSocket). TrueNAS removes
REST in 26.04. At that upgrade, re-pin `bin/requirements.txt` to the matching
`TS-` tag and update `login()`, whose call shape changes.

### 4.5 TrueNAS API token was logged to the journal: accepted

On 2026-09-23 systemd logged the token while rejecting a malformed
`EnvironmentFile`. The operator deferred rotation (closed home network). To fix:
create a new key in the TrueNAS UI, delete the old one, and update both
`~/.config/saratoga/env` files.

### 4.6 GitHub/Bitbucket tokens logged the same way: closed 2026-09-30

Both were rotated the same day. **Rule:** never point systemd's `EnvironmentFile=`
at a file written for shell `source`. It rejects `export` lines and logs them,
values included. Source the file from a `bash -c` wrapper instead.
