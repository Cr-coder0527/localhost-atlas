"""Localhost Atlas core: discover what is running on your machine."""
from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

KNOWN_PORTS = {
    3000: "web dev server", 3001: "web dev server", 4200: "Angular",
    5173: "Vite", 8000: "web server", 8080: "web server", 8888: "Jupyter",
    5432: "PostgreSQL", 3306: "MySQL", 27017: "MongoDB", 6379: "Redis",
    9200: "Elasticsearch", 5601: "Kibana", 9090: "Prometheus",
    3002: "Grafana?", 11434: "Ollama", 22: "SSH", 2375: "Docker API",
    6443: "Kubernetes API", 10250: "kubelet",
}


PROTECTED = {"systemd", "init", "sshd", "dockerd", "containerd", "kubelet"}
ZOMBIE_UPTIME_SECONDS = 24 * 60 * 60
PROJECT_MARKERS = (".git", "package.json", "pyproject.toml", "go.mod",
                   "Cargo.toml", "docker-compose.yml", "docker-compose.yaml")


@dataclass
class Service:
    port: int
    process: str = "unknown"
    pid: int | None = None
    guess: str = ""
    source: str = "port"
    uptime_seconds: float | None = None
    memory_mb: float | None = None
    zombie_suspect: bool = False
    project: str = ""
    detail: str = ""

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
    return enrich([by_port[p] for p in sorted(by_port)])


# ---------------------------------------------------------------- enrichment

def format_uptime(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h {(seconds % 3600) // 60}m"
    return f"{seconds // 86400}d {(seconds % 86400) // 3600}h"


def format_memory(memory_mb: float | None) -> str:
    if memory_mb is None:
        return "-"
    if memory_mb < 1:
        return f"{memory_mb * 1024:.0f} KB"
    if memory_mb < 1024:
        return f"{memory_mb:.0f} MB"
    return f"{memory_mb / 1024:.1f} GB"


def parse_etime(etime: str) -> float | None:
    """Parse `ps` etime format [[dd-]hh:]mm:ss into seconds."""
    m = re.fullmatch(r"(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)", etime.strip())
    if not m:
        return None
    days, hours, minutes, secs = (int(g or 0) for g in m.groups())
    return float(days * 86400 + hours * 3600 + minutes * 60 + secs)


def parse_ps_stats(output: str) -> tuple[float | None, float | None]:
    """Parse `ps -o etime=,rss=` output -> (uptime_seconds, memory_mb)."""
    parts = output.split()
    if len(parts) < 2:
        return None, None
    uptime = parse_etime(parts[0])
    try:
        memory_mb = int(parts[1]) / 1024
    except ValueError:
        memory_mb = None
    return uptime, memory_mb


def _linux_stats(pid: int, proc_root: str = "/proc"):
    """(uptime_seconds, memory_mb) from /proc, or (None, None)."""
    uptime = memory_mb = None
    try:
        stat = Path(proc_root, str(pid), "stat").read_text()
        # comm may contain spaces/parens; fields after the last ')' start at field 3
        fields = stat[stat.rindex(")") + 2:].split()
        start_ticks = int(fields[19])  # field 22 overall
        boot_uptime = float(Path(proc_root, "uptime").read_text().split()[0])
        clk_tck = os.sysconf("SC_CLK_TCK")
        uptime = max(0.0, boot_uptime - start_ticks / clk_tck)
    except Exception:
        pass
    try:
        for line in Path(proc_root, str(pid), "status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                memory_mb = int(line.split()[1]) / 1024
                break
    except Exception:
        pass
    return uptime, memory_mb


def process_stats(pid: int) -> tuple[float | None, float | None]:
    if sys.platform.startswith("linux"):
        uptime, memory_mb = _linux_stats(pid)
        if uptime is not None or memory_mb is not None:
            return uptime, memory_mb
    if os.name == "nt":
        return None, None
    return parse_ps_stats(_run(["ps", "-o", "etime=,rss=", "-p", str(pid)]))


def parse_lsof_cwd(output: str) -> str | None:
    """Parse `lsof -a -p <pid> -d cwd -Fn` output (name lines start with 'n')."""
    for line in output.splitlines():
        if line.startswith("n/"):
            return line[1:]
    return None


def process_cwd(pid: int) -> str | None:
    if sys.platform.startswith("linux"):
        try:
            return os.readlink(f"/proc/{pid}/cwd")
        except OSError:
            return None
    if sys.platform == "darwin":
        return parse_lsof_cwd(_run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"]))
    return None  # Windows: no cheap stdlib route; project stays unknown


def find_project_root(cwd: str | None) -> Path | None:
    if not cwd:
        return None
    current = Path(cwd)
    for directory in (current, *current.parents):
        if any((directory / marker).exists() for marker in PROJECT_MARKERS):
            return directory
    return None


def project_for_cwd(cwd: str | None) -> str:
    root = find_project_root(cwd)
    return root.name if root else ""


def process_cmdline(pid: int) -> list[str]:
    """Full command line of a process as argv list ([] if unknown)."""
    if sys.platform.startswith("linux"):
        try:
            raw = Path(f"/proc/{pid}/cmdline").read_bytes()
            parts = [p.decode(errors="replace") for p in raw.split(b"\0") if p]
            if parts:
                return parts
        except OSError:
            pass
    if os.name == "nt":
        return []
    out = _run(["ps", "-o", "args=", "-p", str(pid)]).strip()
    try:
        return shlex.split(out) if out else []
    except ValueError:
        return out.split()


_K8S_KINDS = {"svc": "svc", "service": "svc", "services": "svc",
              "deploy": "deploy", "deployment": "deploy", "deployments": "deploy",
              "pod": "pod", "pods": "pod", "po": "pod"}


def parse_kubectl_port_forward(cmdline) -> dict | None:
    """Detect kubectl/kubefwd port-forward; return target/namespace/ports."""
    if isinstance(cmdline, str):
        try:
            argv = shlex.split(cmdline)
        except ValueError:
            argv = cmdline.split()
    else:
        argv = list(cmdline or [])
    if not argv:
        return None
    tool = Path(argv[0]).name.lower()
    if tool not in ("kubectl", "kubefwd"):
        return None
    args = argv[1:]
    if tool == "kubectl" and "port-forward" not in args:
        return None

    namespace = ""
    target = ""
    local_port = remote_port = None
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("-n", "--namespace") and i + 1 < len(args):
            namespace = args[i + 1]
            i += 2
            continue
        if arg.startswith("--namespace="):
            namespace = arg.split("=", 1)[1]
        elif "/" in arg and not target:
            kind, _, name = arg.partition("/")
            if kind.lower() in _K8S_KINDS and name:
                target = f"{_K8S_KINDS[kind.lower()]}/{name}"
        elif re.fullmatch(r"\d+(:\d+)?", arg) and local_port is None:
            local, _, remote = arg.partition(":")
            local_port = int(local)
            remote_port = int(remote) if remote else local_port
        i += 1
    if tool == "kubefwd" and not target:
        target = "services"
    if not target and local_port is None:
        return None
    return {"tool": tool, "target": target, "namespace": namespace,
            "local_port": local_port, "remote_port": remote_port}


def k8s_detail(info: dict) -> str:
    text = f"k8s {info['target']}" if info["target"] else "k8s port-forward"
    if info["namespace"]:
        text += f" (ns: {info['namespace']})"
    if info["remote_port"] is not None:
        text += f" → {info['remote_port']}"
    return text


def enrich(services: list[Service], stats_fn=process_stats,
           cwd_fn=process_cwd, cmdline_fn=process_cmdline) -> list[Service]:
    """Fill uptime/memory/project/k8s fields for services with a PID."""
    cache: dict[int, tuple] = {}
    for svc in services:
        if not svc.pid:
            continue
        if svc.pid not in cache:
            cache[svc.pid] = (stats_fn(svc.pid), cwd_fn(svc.pid),
                              cmdline_fn(svc.pid))
        (uptime, memory_mb), cwd, cmdline = cache[svc.pid]
        svc.uptime_seconds = uptime
        svc.memory_mb = memory_mb
        svc.zombie_suspect = bool(uptime is not None
                                  and uptime >= ZOMBIE_UPTIME_SECONDS)
        svc.project = project_for_cwd(cwd)
        info = parse_kubectl_port_forward(cmdline)
        if info:
            svc.source = "k8s"
            svc.detail = k8s_detail(info)
            svc.guess = svc.detail
    return services


def _truncate(text: str, width: int) -> str:
    return text if len(text) <= width else text[:width - 1] + "…"


def render_table(services: list[Service]) -> str:
    if not services:
        return "Nothing listening. Your localhost is quiet. 🌙"
    rows = [("PORT", "PROCESS", "PID", "PROJECT", "UPTIME", "MEM",
             "LIKELY", "SOURCE")]
    for s in services:
        uptime = format_uptime(s.uptime_seconds)
        if s.zombie_suspect:
            uptime += " ⚠"
        rows.append((str(s.port), _truncate(s.process, 20),
                     str(s.pid or "-"), _truncate(s.project or "-", 20),
                     uptime, format_memory(s.memory_mb),
                     _truncate(s.detail or s.guess or "-", 38), s.source))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    lines = []
    for i, row in enumerate(rows):
        lines.append("  ".join(c.ljust(widths[j]) for j, c in enumerate(row)))
        if i == 0:
            lines.append("  ".join("-" * w for w in widths))
    zombies = sum(1 for s in services if s.zombie_suspect)
    lines.append(f"\n{len(services)} service(s) listening on localhost.")
    if zombies:
        lines.append(f"⚠ {zombies} running 24h+ — possible zombie(s), "
                     "check before they surprise you.")
    return "\n".join(lines)
