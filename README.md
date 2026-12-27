# 🗺️ Localhost Atlas

**See everything running on your machine — in one map.**

Every developer knows the feeling: *"What's running on my laptop right now?"*
Port 3000 is some old frontend. 5432 is a Postgres you forgot. Docker has
twelve containers, three of them zombies. Localhost Atlas answers in one command.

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

## Install

```bash
pip install localhost-atlas   # coming soon — for now:
git clone https://github.com/Jani-shiv/localhost-atlas
cd localhost-atlas && pip install -e .
```

## Usage

```bash
atlas           # table of everything listening
atlas --json    # machine-readable output
```

Works on Linux (`ss`), macOS (`lsof`) and Windows (`netstat`).
Docker containers are detected and merged into the same map.
Zero dependencies — Python 3.10+ standard library only.

## Roadmap

- [ ] `atlas kill <port>` — stop a service safely, with confirmation
- [ ] Uptime + CPU/RAM per service
- [ ] Project detection — which repo does this process belong to?
- [ ] Kubernetes port-forward detection
- [ ] Web dashboard (`atlas serve`)
- [ ] Zombie detection — services running for days, forgotten

## Contributing

Issues and PRs welcome! Check the
[good first issues](https://github.com/Jani-shiv/localhost-atlas/issues?q=label%3A%22good+first+issue%22)
to get started.

## License

MIT © Shiv Jani
