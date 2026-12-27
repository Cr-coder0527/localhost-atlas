<p align="center">
  <img src="./assets/header.svg" width="100%" alt="Localhost Atlas — everything running on your machine, in one map"/>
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

PORT   PROCESS    PID    LIKELY          SOURCE
-----  ---------  -----  --------------  ------
3000   node       5678   web dev server  port
5432   postgres   1234   postgres        port
6379   redis      9999   redis           docker
9200   java       2222   Elasticsearch   port
11434  ollama     3333   ollama          port

5 service(s) listening on localhost.
```

---

## ⚙️ The Toolbox

| Command | What it does |
|---|---|
| `atlas` | Map of every listening port, process and Docker container |
| `atlas --json` | Machine-readable output for scripts |
| `atlas kill <port>` | Stop a service safely — shows what it is, asks first, refuses protected processes |

**How it works:** Linux reads `ss`, macOS reads `lsof`, Windows reads
`netstat`; Docker containers are merged into the same map. Zero
dependencies — Python 3.10+ standard library only.

---

## 📦 Install

```bash
git clone https://github.com/Jani-shiv/localhost-atlas
cd localhost-atlas
pip install -e .
atlas
```

---

## 🛣️ Roadmap

- [x] Port + process + Docker map
- [x] `atlas kill <port>` with confirmation
- [ ] Uptime + memory per service (zombie detection)
- [ ] Project detection — which repo does this process belong to?
- [ ] Kubernetes port-forward detection
- [ ] Web dashboard (`atlas serve`)

---

## 🤝 Contributing

Issues and PRs welcome — start with a
[good first issue](https://github.com/Jani-shiv/localhost-atlas/issues?q=label%3A%22good+first+issue%22).
See [CONTRIBUTING.md](./CONTRIBUTING.md).

---

<p align="center">
  <i>— 30 —</i><br/>
  Built in public by <a href="https://github.com/Jani-shiv">Shiv Jani</a> · MIT License
</p>
