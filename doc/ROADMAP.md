# Roadmap

Open work only, in rough priority order. Finished items are removed; see
`CHANGELOG.md` for what shipped and `GAPS.md` for the detail behind each item.

**Last reviewed:** 2026-12-22.

## Next

- [ ] **Add `hosts/kodiak` and `hosts/meridian` to the iDrive backup set**
      (`GAPS.md` §2.6).
- [ ] **Alert when a host hasn't backed up for a long time** (`GAPS.md` §2.7).
      Per-host `stale_after` (e.g. `"21d"`), defaulted in `defaults.toml`. Stay
      silent while a host is unreachable until `now - last_success_at` passes it,
      then mail. Key off the age of the last success, not a count of skips.
- [ ] **Record the iDrive credentials in `CREDENTIALS.md`** (`GAPS.md` §2.8).

## Later

- [ ] **Stamp promoted photos as off-site automatically.** `promote` on saratoga
      logs each batch in `/mnt/tank/system/scripts/promote-log.tsv` with
      `offsite` = `pending`, and only `promote --confirm-replicated` changes it.
      Every row is still `pending`. Open question: kodiak knows what replicated,
      but the log lives on saratoga. Decide where the job runs, what the stamp
      promises, and how to avoid racing `promote` on the file.
- [ ] **Triage pass for `ldavis-dev-01`** (`data-organizer/HOST-HYGIENE.md`).
- [ ] **Windows host** (`GAPS.md` §2.2). Waits for an actual machine.
- [ ] **`tourbillon repos audit`**: flag mirrors whose source repo is gone
      (`GAPS.md` §3.2).
- [ ] **Token expiry reminder** (`GAPS.md` §3.3).
- [ ] **Host-retirement procedure** (`GAPS.md` §4.1).
- [ ] **TrueNAS 26.04 upgrade**: re-pin `bin/requirements.txt` and update
      `saratoga_api.login()` (`GAPS.md` §4.4).

## Dashboard (ADR-008)

- [ ] Edit `schedule_when_up`, retry counts, excludes and cron timing
- [ ] Reinstall the crontab when an edit changes cron timing
- [ ] Test a muted host against a real failing sync (`mail_enabled = false`)
- [ ] Maybe: read-only credential-age indicator

## Decided against or deferred

- TrueNAS API token rotation: deferred by the operator (`GAPS.md` §4.5).
- Encryption at rest on `backups-00`: needs a pool rebuild (`GAPS.md` §4.2).
- Off-site copies of the two old LynchMBP snapshots in `data-00` (~1 TB).
