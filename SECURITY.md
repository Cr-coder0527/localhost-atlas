# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 0.4.x | ✅ |
| 0.3.x | ✅ |
| < 0.3 | ❌ |

## Reporting a vulnerability

Please report security issues privately through GitHub:
**Security → Report a vulnerability** on
https://github.com/Jani-shiv/localhost-atlas

Please do not open a public issue for a vulnerability. You can expect
an acknowledgement within a few days, and a fix or mitigation plan
before any public disclosure.

## Security notes by design

- **Zero dependencies.** Python 3.10+ standard library only — nothing
  third-party to audit or compromise.
- **`atlas serve` binds to `127.0.0.1` only.** Your localhost map is
  never exposed to the network. Kill actions from the dashboard still
  require confirmation and respect the protected-process guard.
- **`atlas kill` / `atlas restart` ask first** and refuse protected
  system processes (`systemd`, `sshd`, `dockerd`, …) unless `--force`
  is given explicitly.
- **`atlas --ssh` is read-only.** It runs socket-listing commands
  (`ss`, `netstat`, `lsof`, `docker ps`) with `BatchMode=yes`; it
  never writes to or kills anything on the remote host. Targets are
  validated so they cannot smuggle extra `ssh` options.
- **History stays local.** Snapshots live in
  `~/.local/share/localhost-atlas/history.json` on your machine and
  are never sent anywhere. Disable recording with
  `ATLAS_NO_HISTORY=1`.
- **No telemetry.** Localhost Atlas makes no network requests of its
  own.
