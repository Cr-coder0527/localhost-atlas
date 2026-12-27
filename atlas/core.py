"""Localhost Atlas core: discover what is running on your machine."""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import asdict, dataclass

KNOWN_PORTS = {
    3000: "web dev server", 3001: "web dev server", 4200: "Angular",
    5173: "Vite", 8000: "web server", 8080: "web server", 8888: "Jupyter",
    5432: "PostgreSQL", 3306: "MySQL", 27017: "MongoDB", 6379: "Redis",
    9200: "Elasticsearch", 5601: "Kibana", 9090: "Prometheus",
    3002: "Grafana?", 11434: "Ollama", 22: "SSH", 2375: "Docker API",
    6443: "Kubernetes API", 10250: "kubelet",
}


@dataclass
class Service:
    port: int
    process: str = "unknown"
    pid: int | None = None
    guess: str = ""
    source: str = "port"

    def to_dict(self):
        return asdict(self)


def guess_service(port: int, process: str) -> str:
    p = process.lower()
    for name in ("postgres", "mysql", "mongod", "redis", "elasticsearch",
                 "kibana", "grafana", "prometheus", "ollama", "nginx",
                 "docker", "kube", "node", "python", "java", "go"):
        if name in p:
            return name
    return KNOWN_PORTS.get(port, "")


def parse_ss(output: str) -> list[Service]:
    """Parse `ss -tlnp` output."""
    services = []
    for line in output.splitlines():
        m = re.search(r":(\d+)\s", line)
        if not m or "LISTEN" not in line:
            continue
        port = int(m.group(1))
        u = re.search(r'users:\(\("([^"]+)",pid=(\d+)', line)
        proc = u.group(1) if u else "unknown"
        pid = int(u.group(2)) if u else None
        services.append(Service(port, proc, pid, guess_service(port, proc)))
    return services


def parse_lsof(output: str) -> list[Service]:
    """Parse `lsof -iTCP -sTCP:LISTEN -P -n` output."""
    services = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 9:
            continue
        m = re.search(r":(\d+)$", parts[8])
        if not m:
            continue
        port = int(m.group(1))
        services.append(Service(port, parts[0], int(parts[1]),
                                guess_service(port, parts[0])))
    return services


def parse_netstat(output: str) -> list[Service]:
    """Parse Windows `netstat -ano` output."""
    services = []
    for line in output.splitlines():
        m = re.search(r"TCP\s+\S+:(\d+)\s+\S+\s+LISTENING\s+(\d+)", line)
        if m:
            port, pid = int(m.group(1)), int(m.group(2))
            services.append(Service(port, "unknown", pid,
                                    guess_service(port, "")))
    return services


def _run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=10).stdout
    except Exception:
        return ""


def discover_ports() -> list[Service]:
    if os.name == "nt":
        return parse_netstat(_run(["netstat", "-ano"]))
    out = _run(["ss", "-tlnp"])
    if out:
        return parse_ss(out)
    return parse_lsof(_run(["lsof", "-iTCP", "-sTCP:LISTEN", "-P", "-n"]))


def discover_docker() -> list[Service]:
    out = _run(["docker", "ps", "--format", "{{.Names}}\t{{.Ports}}"])
    services = []
    for line in out.splitlines():
        if "\t" not in line:
            continue
        name, ports = line.split("\t", 1)
        for m in re.finditer(r":(\d+)->", ports):
            port = int(m.group(1))
            services.append(Service(port, name, None,
                                    guess_service(port, name), "docker"))
    return services


def discover() -> list[Service]:
    by_port: dict[int, Service] = {}
    for svc in discover_ports() + discover_docker():
        existing = by_port.get(svc.port)
        if existing is None or (existing.process == "unknown"
                                and svc.process != "unknown"):
            by_port[svc.port] = svc
    return [by_port[p] for p in sorted(by_port)]


def render_table(services: list[Service]) -> str:
    if not services:
        return "Nothing listening. Your localhost is quiet. 🌙"
    rows = [("PORT", "PROCESS", "PID", "LIKELY", "SOURCE")]
    for s in services:
        rows.append((str(s.port), s.process, str(s.pid or "-"),
                     s.guess or "-", s.source))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    lines = []
    for i, row in enumerate(rows):
        lines.append("  ".join(c.ljust(widths[j]) for j, c in enumerate(row)))
        if i == 0:
            lines.append("  ".join("-" * w for w in widths))
    lines.append(f"\n{len(services)} service(s) listening on localhost.")
    return "\n".join(lines)
