# Show HN launch draft — Localhost Atlas

Draft only. Hacker News rewards honesty and technical detail; post
when you can stay around for a few hours to answer comments.

## Title (80 chars max)
Show HN: Localhost Atlas – see everything running on your localhost

## URL
https://github.com/Jani-shiv/localhost-atlas

## Post text
Hi HN — I kept hitting `EADDRINUSE: port 3000 is already in use` and
then spelunking through `ss`, `lsof` and `docker ps` to figure out
what "it" was. So I built Localhost Atlas: one command that maps
everything listening on your machine.

```
$ atlas

PORT   PROCESS    PID    PROJECT         UPTIME  MEM     LIKELY
3000   node       5678   shop-frontend   2h 14m  184 MB  web dev server
5432   postgres   1234   -               3d 4h ⚠ 96 MB   postgres
6379   redis      9999   -               -       -       redis (docker)
8080   kubectl    7777   -               45m     38 MB   k8s svc/api (ns: prod)
```

What it does:
- Merges listening ports (ss/lsof/netstat), Docker containers and
  Kubernetes port-forwards into one table, with uptime, memory, the
  project each process belongs to (found by walking up from its cwd),
  and a zombie flag on anything running 24h+.
- `atlas kill/restart <port>` with confirmation and a
  protected-process guard; `atlas watch` live terminal; `atlas
  doctor` health report with fix suggestions; `atlas history` and
  `atlas alert` for what came/went and new listeners; `atlas export`
  standalone HTML report; `atlas serve` localhost-only dashboard;
  `atlas --ssh user@host` maps a remote box read-only.
- Zero dependencies: Python 3.10+ standard library only, including
  the dashboard. Linux, macOS and Windows (PowerShell CIM for process
  details there).

`pip install localhost-atlas` — MIT licensed, built in public.

Honest limitations: Windows project detection is still unknown (CIM
has no cwd), remote SSH mode has no uptime/memory yet, and history is
only as good as how often you run it. I'd genuinely like to know what
you'd want on the map next — and what's the oldest zombie you've
found on your machine?

## Posting notes
- [ ] Post weekday morning US time; be present for comments
- [ ] No vote solicitation anywhere (HN bans it) — just share the link
      after it is live, without asking for upvotes
- [ ] Answer technical questions with specifics (parsers, /proc,
      CIM); concede limitations plainly
- [ ] If it gains traction, pin a comment with the roadmap
