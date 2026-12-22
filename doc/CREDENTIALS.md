# Credentials inventory

Reference for every secret tourbillon and its companions rely on. Use this when:

- A token starts failing (find the rotation path quickly)
- An expiration is approaching (sorted by expiry below)
- An ex-employee leaves (just kidding, there's only one of us — but if a kodiak gets stolen, this is the panic-revoke list)

None of these tokens or keys are stored in git. The repo only references their **names** and **file locations**.

---

## Soonest expiration first

| Credential | Where | Created | Expires | Last rotated |
|---|---|---|---|---|
| Bitbucket / Atlassian API token (`kodiak-tourbillon-mirror-v2`) | `~tourbillon/.config/tourbillon/env` → `BITBUCKET_TOKEN` | 2026-09-30 | check id.atlassian.com token list | 2026-09-30 |
| GitHub PAT (`kodiak-tourbillon-mirror-v2`) | `~tourbillon/.config/tourbillon/env` → `GITHUB_TOKEN` | 2026-09-30 | none (until revoked) | 2026-09-30 |
| TrueNAS API token (`kodiak-dump`) | `~/.config/saratoga/env` → `TRUENAS_API_TOKEN` | 2026-05-24 | none (until revoked) | — |
| SSH keypair `kodiak-tnreplicate` | TrueNAS Credentials → SSH Keypairs (id=1); receiving side on kodiak at `/var/lib/tnreplicate/.ssh/authorized_keys` | 2026-05-24 | none | — |
| SSH keypair `kodiak → tourbillon@<host>` (per-host, outbound) | kodiak: `~tourbillon/.ssh/id_ed25519_tourbillon_<hostname>` (one per host, mode 600); target side at `~tourbillon/.ssh/authorized_keys` | 2026-05-26+ | none | — |
| Gmail app password (`kodiak msmtp`) | `~ldavis/.msmtprc` AND `~tourbillon/.msmtprc` → `password` line. Two copies; both mode 600. | 2026-05-27 | none (until revoked, or gmail account password changes) | — |
| Dashboard shared password | `~tourbillon/.config/dashboard/env` → `DASHBOARD_PASSWORD_HASH` (bcrypt, never plaintext) | 2026-09-30 | none (until rotated) | — |

---

## Detail per credential

### Bitbucket / Atlassian API token

Used for: tourbillon's repo-mirror discovery + clone against Bitbucket Cloud.
Type: Atlassian Cloud API token (ATAT-prefixed, 192 chars, scoped).
Scopes: `read:project:bitbucket`, `read:snippet:bitbucket`, `read:pullrequest:bitbucket`, `read:pipeline:bitbucket`, `read:permission:bitbucket`, `read:workspace:bitbucket`, `read:repository:bitbucket`, `read:package:bitbucket`, `read:wiki:bitbucket`. Notably **missing** `account` — `/2.0/user` endpoint returns 403, but we don't need that endpoint for mirroring.
Auth shape: BASIC `${ATLASSIAN_EMAIL}:${BITBUCKET_TOKEN}` against `api.bitbucket.org`. Same shape for `git clone` over HTTPS.

**Regenerate** at `id.atlassian.com` → click your **avatar** (top right) → **Manage account** → **Security** tab → **API tokens**.
- **Do not** go looking under a Bitbucket workspace's own "Access Tokens" settings — that's a different, workspace-level feature gated behind a paid plan. This is your *personal* Atlassian account token, a separate (normally free) feature. The settings-gear icon in the top nav also leads to a different personal-settings page that doesn't have this either — it has to be the avatar menu.
- Use **"Create API token with scopes"** specifically (not the plain "Create API token" button — that makes an old-style unscoped token that won't authorize anything here). Pick **Bitbucket** as the app.
- **Check the *Read* checkboxes, not Admin.** These are two separate, non-hierarchical grants in Atlassian's scope picker — checking Admin does NOT include Read. Check exactly: `read:project:bitbucket`, `read:snippet:bitbucket`, `read:pullrequest:bitbucket`, `read:pipeline:bitbucket`, `read:permission:bitbucket`, `read:workspace:bitbucket`, `read:repository:bitbucket`, `read:package:bitbucket`, `read:wiki:bitbucket`. Leave every Admin/Write box unchecked.
- Paste the new value into `~tourbillon/.config/tourbillon/env` (e.g. `sudo -u tourbillon vim ~tourbillon/.config/tourbillon/env`) replacing the existing `BITBUCKET_TOKEN`.
- Verify before revoking the old one: `sudo -u tourbillon bash -c 'source ~tourbillon/.config/tourbillon/env && /opt/server-backups/bin/tourbillon repos discover --no-commit --json'` should report the full repo count with no error and no false orphans.
- **Don't forget the rotation reminder** in CHANGELOG.md.

**Rotation history**: 2026-09-30 (see CHANGELOG.md same date) — took three attempts to get the scope picker right: first token had no scopes selected at all (`401: no Bitbucket scopes`), second had Admin-tier scopes instead of Read (`403: credentials lack required privilege scopes`, `granted: admin:*`, `required: read:*`), third attempt with the Read checkboxes worked. Triggered by a credential exposure (GAPS.md §4.6), not routine rotation.

Atlassian app passwords are deprecated (full removal 2026-07-28). Don't go back to those.

### GitHub PAT

Used for: tourbillon's repo-mirror discovery + clone against GitHub.
Type: Classic Personal Access Token (`ghp_`-prefixed, 40 chars).
Scope: `repo` (full — required to see private repos; classic PATs don't split read/write).
Auth shape: `Authorization: Bearer ${GITHUB_TOKEN}` for the API; `https://x-access-token:${GITHUB_TOKEN}@github.com/owner/repo.git` for `git clone`.

**No expiration set** — the token lives forever until revoked. The tradeoff was acceptable given: mode-600 file, not committed, single-host storage. Revisit if any of those assumptions changes.

**Regenerate** at GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic):
- Generate new (classic), name `kodiak-tourbillon-mirror-vN` (so we can tell old vs new during rotation).
- **The top-level `repo` checkbox** is the one that matters. Don't pick sub-scopes individually — you'll lose private-repo access.
- Replace the value in `~tourbillon/.config/tourbillon/env` (via `sudo -u tourbillon vim …`). Revoke the old one once new is verified.

**Rotation history**: 2026-09-30 (see CHANGELOG.md same date) — went smoothly, no gotchas (unlike Bitbucket's same-day rotation). Triggered by a credential exposure (GAPS.md §4.6), not routine rotation.

### TrueNAS API token

Used for: tourbillon's status/dashboard and the `bin/` saratoga scripts (`dump-saratoga-config.py`, `apply-media-tasks.py`, `restructure-snapshot-naming.py`, `saratoga-api`), reading and writing replication/snapshot/SSH config on saratoga.
Type: TrueNAS API key (`1-`-prefixed, 64 chars).
Auth shape: JSON-RPC 2.0 over WebSocket at `wss://192.168.0.60/api/current`, `auth.login_with_api_key(<token>)`, all through `bin/saratoga_api.py` (GAPS.md §4.4). Not REST: `/api/v2.0` goes away in TrueNAS 26.04. Quick test: `set -a; . ~/.config/saratoga/env; set +a; bin/saratoga-api system.info`.

**No expiration** — TrueNAS API keys don't expire by default.

**Regenerate** in TrueNAS UI → Credentials → Local Users → root → API Keys → Add. Same one-time-only display behavior as everything else.

### SSH keypair `kodiak-tnreplicate`

Used for: TrueNAS replication-task push from saratoga to `tnreplicate@kodiak`.
Type: RSA 3072-bit, generated by TrueNAS UI.
Private key: in TrueNAS DB, never on kodiak. TrueNAS embeds it in the SSH Connection object (`kodiak`).
Public key: `/var/lib/tnreplicate/.ssh/authorized_keys` on kodiak (the only place that side of the key needs to exist).

**No expiration.** Replace when:
- The TrueNAS-side credential leaks (e.g., a config dump escapes the repo with the SSH keypair private key un-redacted — `dump-saratoga-config.py` strips this, so the path of harm is unlikely)
- A new host receives backups (generate a separate keypair per receiving host, don't share one across multiple targets)

**Regenerate** flow:
1. TrueNAS UI → Credentials → SSH Keypairs → Add → generate a new one.
2. Update the SSH Connection (`kodiak`) to use the new keypair.
3. Replace the public key in `/var/lib/tnreplicate/.ssh/authorized_keys` on kodiak.
4. Test replication once (Run Now on either task) to confirm new key works.
5. Delete the old SSH Keypair from TrueNAS.

### SSH keypair `kodiak → tourbillon@<host>` (per-host)

Used for: kodiak's pull-side rsync from each backed-up host.
Type: ed25519, no passphrase.
**One keypair per target host.** Compromise of one host's key opens only that one host's backup pathway.

- Private keys: `~tourbillon/.ssh/id_ed25519_tourbillon_<hostname>` on kodiak, mode 600, owned by the kodiak `tourbillon` service user (see ADR-004).
- Public keys: in `authorized_keys` on the target — location depends on the host's mode (see below).

There are **two bootstrap flows** depending on whether the target is a multi-user host or a single-user host (Mac, Windows, single-user linux). See `doc/ADR-003-host-backups-single-user-mode.md` for the architectural fork.

#### Multi-user hosts (e.g. linux servers)

Public key lives in `~tourbillon/.ssh/authorized_keys` on the target (a dedicated `tourbillon` service account). Two-script bootstrap:

1. **On the target host**, run `bin/bootstrap-tourbillon-user.sh` as root.
   It creates the `tourbillon` user, generates a fresh random password,
   and drops the sudoers entry (`NOPASSWD: /usr/bin/rsync --server *`).
   The password is printed at the end.

2. **On kodiak**, run `bin/bootstrap-from-kodiak.sh <hostname> [<ip>]`. It:
   - Auto-adds `<ip> <hostname>` to `/etc/hosts` if hostname doesn't resolve yet (only when `<ip>` arg given)
   - Generates `~tourbillon/.ssh/id_ed25519_tourbillon_<hostname>` (owned by the kodiak `tourbillon` user)
   - Runs `ssh-copy-id` with `StrictHostKeyChecking=accept-new` (auto-trusts target host key on first sight; no manual `ssh-keyscan` needed). Interactive — paste the password from step 1 once.
   - Verifies key-based auth works
   - Locks the target's tourbillon password (key-only thereafter)

After both: the target's tourbillon user has no usable password; ongoing operation is key-based only.

**Rotation** (per host): re-run `bin/bootstrap-tourbillon-user.sh` on the target to unlock + reset password, delete the old key on kodiak (`sudo rm ~tourbillon/.ssh/id_ed25519_tourbillon_<hostname>{,.pub}`), re-run `bin/bootstrap-from-kodiak.sh`. The bootstrap path is idempotent.

#### Single-user hosts (Mac, Windows, single-user linux)

Public key lives in the operator's EXISTING user's `~/.ssh/authorized_keys` — no service account is created. One-script bootstrap on kodiak:

```bash
bin/bootstrap-from-kodiak-single-user.sh <hostname> <existing-user> [<ip>]
```

It generates the per-host keypair, runs `ssh-copy-id` (interactive: prompts for the user's existing password once), verifies key-auth, and prints the template for the per-host config. The user's password is NOT locked — it's the operator's own to keep using interactively.

Per-host config on kodiak (key fields):
```toml
ssh_user = "lynch"               # operator's existing user
sudo_required = false            # rsync runs as the user; no sudo wrapper
paths = ["/Users/lynch"]         # mac; "/cygdrive/c/Users/lynch" for Windows
excludes_file = "configs/hosts/excludes/mac-user.txt"
```

**Rotation**: re-run `bin/bootstrap-from-kodiak-single-user.sh`. ssh-copy-id dedupes; old key on the target can be hand-removed later if you care.

#### Common to both flows

**No expiration.** Replace when the kodiak-side private key leaks or when you're rotating routinely.

Per-host keys are deliberate (vs a single-key approach briefly held during slice 1's design phase): if any one host's key leaks, only that one host's backup pathway is exposed; other hosts are unaffected. Each key's blast radius is itself.

---

### Gmail app password (`kodiak msmtp`)

Used for: forwarding kodiak's cron mail (sync failures, restore-drill failures, saratoga monitoring alerts) to the operator's external gmail inbox via `msmtp`. Without this, cron mail piles up at `/var/mail/ldavis` and nobody reads it.
Type: 16-char Google App Password (alphanumeric, no spaces). Bound to `lynchdavis0@gmail.com`. 2FA-protected; app passwords require 2-Step Verification to be enabled on the Google account.

**Two copies** — one in each user's home, both mode 600:
- `~ldavis/.msmtprc` — ldavis's crontab uses this (saratoga monitor + monthly restore drills)
- `~tourbillon/.msmtprc` — tourbillon's crontab uses this (repos sync + hosts sync)

Same credential in both files. Per-user files keep the password to mode 600 in each home, which is tighter than a system-wide `/etc/msmtprc` would have to be.

**Regenerate** at https://myaccount.google.com/apppasswords:
1. Revoke the old `kodiak msmtp` entry (Sign In → Security → 2-Step Verification → App passwords → trash icon next to the entry).
2. Create a fresh one, label it `kodiak msmtp`.
3. Copy the 16-character output ONCE (Google doesn't show it again).
4. Update both `.msmtprc` files:
   - `vim ~/.msmtprc` (the `password` line)
   - `sudo -u tourbillon -H vim ~tourbillon/.msmtprc` (same line, same value)
5. Test from both users: `echo "Subject: test" | msmtp lynchdavis0@gmail.com` (exit 0 = accepted by gmail).

If you change the gmail account password, all app passwords are auto-revoked — you'll need to regenerate.

**Failure mode**: if the app password becomes invalid, cron mail fails to send (visible in `~/.msmtp.log` as a `535-5.7.8` auth error). The cron mail is then **lost** — msmtp doesn't queue or retry. So a stale app password = silent monitoring outage. Watching `~/.msmtp.log` (or wiring a check) is the only signal until something forces it.

### Dashboard shared password

Used for: gating the dashboard's Phase 2 write routes (`/config`, per-host
mail toggle — see `doc/ADR-008-dashboard-config-write-phase2.md`). Phase
1's read-only routes (`/`, `/api/*`, `/partials/status|hosts|repos`) need
no auth and are unaffected by this credential existing or not.
Type: a single shared password (not per-user accounts — this is a
one-operator LAN tool). Stored as a bcrypt hash, never plaintext, alongside
a random session-signing key (`DASHBOARD_SECRET_KEY`) used to sign the
login session cookie (12h expiry).

**No expiration** — rotate whenever you want, no external system involved.

**Set (first time) or rotate**: `sudo /opt/server-backups/bin/dashboard-set-password.sh`
— prompts for a new password (hidden input, confirmed twice), writes the
hash to `~tourbillon/.config/dashboard/env`, restarts
`tourbillon-dashboard.service`. Rotating keeps the existing signing key
(no need to invalidate sessions on every password change).

**Failure mode if never run**: `/config` shows "no password has been set
up yet" instead of a login form — not a startup failure, not a security
hole (write routes stay 401'd either way, `auth.configured()` gates them
too), just an unset feature.

### SMTP relay choice (`smtp.gmail.com`)

Not a credential per se, but worth noting: we chose Gmail's SMTP because the operator already has a Gmail account. Alternatives if Gmail becomes untenable: SendGrid (free tier, deliverability-focused), Mailgun (similar), or self-host with a relay. The `.msmtprc` shape stays the same — just `host`, `port`, `user`, `password` fields change.

---

## Things that explicitly are NOT credentials in this system

- The `ldavis` ssh key on kodiak (`~/.ssh/id_ed25519` etc.) — a personal-use key, predates this project, used for the operator's interactive sessions only. Not consumed by any tourbillon code.
- `~/.config/saratoga/env` (operator-owned) and `~tourbillon/.config/tourbillon/env` (kodiak service-user-owned, per ADR-004) themselves — those *contain* credentials, but the files are not credentials. Mode 600, not in git.
- The `tnreplicate` user account on kodiak — a system user with no password and a single use case. Compromised only if root on kodiak is compromised, at which point the credential model is the least of our problems.

---

## Notes for future you

- Rotation is cheap; do it casually when an expiration approaches, not in a panic.
- Always paste the new token into the env file **before** revoking the old one. Cron jobs that run the moment a token dies are annoying to debug.
- When you do rotate: update the **Created** and **Expires** dates in this file in the same commit that changes the env file. The point of this doc is that future-you-in-a-panic can find the rotation date in seconds, not minutes.
