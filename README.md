<p align="center">
  <img src="./assets/cover.png" width="100%" alt="Localhost Atlas — everything running on your machine, in one map"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-111111?style=flat-square&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/license-MIT-b91c1c?style=flat-square"/>
  <img src="https://img.shields.io/badge/dependencies-zero-111111?style=flat-square"/>
  <img src="https://img.shields.io/badge/platform-Linux%20%C2%B7%20macOS%20%C2%B7%20Windows-111111?style=flat-square"/>
</p>

---

## 🗞️ Front Page

> **"What's running on my laptop right now?"** — Port 3000 is some old
> frontend. 5432 is a Postgres you forgot. Docker has twelve containers,
> three of them zombies. Localhost Atlas answers in one command.

<p align="center">
  <img src="./assets/demo.gif" width="90%" alt="Localhost Atlas demo"/>
</p>

```bash
atlas
```

```
🗺️  Localhost Atlas

PORT   PROCESS    PID    PROJECT         UPTIME  MEM     LIKELY                    SOURCE
-----  ---------  -----  --------------  ------  ------  ------------------------  ------
3000   node       5678   shop-frontend   2h 14m  184 MB  web dev server            port
5432   postgres   1234   -               3d 4h ⚠ 96 MB   postgres                  port
6379   redis      9999   -               -       -       redis                     docker
8080   kubectl    7777   -               45m     38 MB   k8s svc/api (ns: prod) → 80  k8s
9200   java       2222   search-lab      6h 2m   1.2 GB  Elasticsearch             port

5 service(s) listening on localhost.
⚠ 1 running 24h+ — possible zombie(s), check before they surprise you.
```

<p align="center">
  <img src="./assets/terminal-map.png" width="100%" alt="Localhost Atlas terminal map — ports, projects, uptime, memory and sources in bold colour"/>
</p>

Every row also tells you **how long** it has been running, **how much
memory** it holds, **which project** it belongs to, and whether it is a
**Kubernetes port-forward** — so the three-day-old Postgres you forgot
about cannot hide.

---

## ⚙️ The Toolbox

| Command | What it does |
|---|---|
| `atlas` | Map of every listening port, process and Docker container — with uptime, memory and project per service |
| `atlas --json` | Machine-readable output for scripts (raw uptime/memory values included) |
| `atlas kill <port>` | Stop a service safely — shows what it is, asks first, refuses protected processes |
| `atlas restart <port>` | Restart a service in place — captures its command + working directory, stops it, respawns it detached |
| `atlas serve [--port 8765]` | Newspaper-style web dashboard on `127.0.0.1` — live table, auto-refresh, kill buttons with confirmation |

<p align="center">
  <img src="./assets/commands.gif" width="90%" alt="atlas kill, atlas restart and atlas serve in action"/>
</p>

<p align="center">
  <img src="./assets/features.png" width="100%" alt="Kill safely, restart in place, JSON for scripts, zombie alerts"/>
</p>

**How it works:** Linux reads `ss`, macOS reads `lsof`, Windows reads
`netstat`; Docker containers are merged into the same map. Uptime and
memory come from `/proc` on Linux and `ps` elsewhere; the project is
found by walking up from the process working directory to the nearest
`.git` / `package.json` / `pyproject.toml` / `go.mod` / `Cargo.toml`;
`kubectl port-forward` and `kubefwd` processes are recognised and
labelled with their target and namespace. Services running 24h+ are
flagged ⚠ as possible zombies. Zero dependencies — Python 3.10+
standard library only, dashboard included.

---

## 📦 Install

```bash
pip install localhost-atlas
atlas
```

Or from source:

```bash
git clone https://github.com/Jani-shiv/localhost-atlas
cd localhost-atlas
pip install -e .
atlas
```

The package is PyPI-ready — once published, installation becomes simply
`pip install localhost-atlas`. Until then, install from source as above.

---

## 🛣️ Roadmap

- [x] Port + process + Docker map
- [x] `atlas kill <port>` with confirmation
- [x] Uptime + memory per service (zombie detection)
- [x] Project detection — which repo does this process belong to?
- [x] Kubernetes port-forward detection
- [x] Web dashboard (`atlas serve`)
- [x] `atlas restart <port>`

---

## 🤝 Contributing

Issues and PRs welcome — start with a
[good first issue](https://github.com/Jani-shiv/localhost-atlas/issues?q=label%3A%22good+first+issue%22).
See [CONTRIBUTING.md](./CONTRIBUTING.md).

If Localhost Atlas saves you a few terminal round-trips, consider
[sponsoring the project](https://github.com/sponsors/Jani-shiv) — it keeps
the map updated. ⭐

---

## ⭐ Star History

<p align="center">
  <a href="https://star-history.com/#Jani-shiv/localhost-atlas&Date">
    <img src="https://api.star-history.com/svg?repos=Jani-shiv/localhost-atlas&type=Date" alt="Star History Chart" width="80%"/>
  </a>
</p>

---

<p align="center">
  <i>— 30 —</i><br/>
  Built in public by <a href="https://github.com/Jani-shiv">Shiv Jani</a> · MIT License
</p>
