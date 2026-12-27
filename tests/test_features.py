"""Tests for v0.2.0: uptime/memory, project, k8s, dashboard, restart."""
import json
import os
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import atlas.cli as cli
from atlas.core import (Service, enrich, find_project_root, format_memory,
                        format_uptime, parse_etime, parse_kubectl_port_forward,
                        parse_lsof_cwd, parse_ps_stats, project_for_cwd,
                        render_table)
from atlas.server import kill_port, make_handler, render_dashboard, service_payload


# --- uptime / memory formatting & parsing ---------------------------------

def test_format_uptime():
    assert format_uptime(None) == "-"
    assert format_uptime(45) == "45s"
    assert format_uptime(12 * 60) == "12m"
    assert format_uptime(3 * 3600 + 12 * 60) == "3h 12m"
    assert format_uptime(3 * 86400 + 4 * 3600) == "3d 4h"


def test_format_memory():
    assert format_memory(None) == "-"
    assert format_memory(0.5) == "512 KB"
    assert format_memory(128.4) == "128 MB"
    assert format_memory(1536) == "1.5 GB"


def test_parse_etime_and_ps_stats():
    assert parse_etime("03:12") == 192
    assert parse_etime("02:03:12") == 2 * 3600 + 192
    assert parse_etime("3-04:00:00") == 3 * 86400 + 4 * 3600
    assert parse_etime("nonsense") is None
    uptime, mem = parse_ps_stats("1-02:00:00 131072")
    assert uptime == 86400 + 7200
    assert mem == 128.0
    assert parse_ps_stats("") == (None, None)


def test_enrich_zombie_and_fields():
    svc = Service(3000, "node", 42, "web dev server")
    enrich([svc],
           stats_fn=lambda pid: (90000.0, 256.0),
           cwd_fn=lambda pid: None,
           cmdline_fn=lambda pid: ["node", "server.js"])
    assert svc.uptime_seconds == 90000.0
    assert svc.memory_mb == 256.0
    assert svc.zombie_suspect is True
    table = render_table([svc])
    assert "UPTIME" in table and "MEM" in table and "PROJECT" in table
    assert "⚠" in table and "possible zombie" in table
    assert "256 MB" in table


def test_enrich_fresh_process_not_zombie():
    svc = Service(3000, "node", 42)
    enrich([svc], stats_fn=lambda pid: (600.0, 64.0),
           cwd_fn=lambda pid: None, cmdline_fn=lambda pid: [])
    assert svc.zombie_suspect is False
    assert svc.to_dict()["uptime_seconds"] == 600.0


# --- project detection ------------------------------------------------------

def test_project_detection(tmp_path):
    root = tmp_path / "my-api"
    nested = root / "src" / "handlers"
    nested.mkdir(parents=True)
    (root / "package.json").write_text("{}")
    assert find_project_root(str(nested)) == root
    assert project_for_cwd(str(nested)) == "my-api"
    (root / "package.json").unlink()
    (root / ".git").mkdir()
    assert project_for_cwd(str(nested)) == "my-api"
    assert project_for_cwd(None) == ""
    assert find_project_root(None) is None


def test_parse_lsof_cwd():
    out = "p1234\nfcwd\nn/Users/shiv/projects/api\n"
    assert parse_lsof_cwd(out) == "/Users/shiv/projects/api"
    assert parse_lsof_cwd("p1234\n") is None


def test_enrich_sets_project(tmp_path):
    root = tmp_path / "shop-frontend"
    (root / "src").mkdir(parents=True)
    (root / "pyproject.toml").write_text("")
    svc = Service(5173, "node", 7)
    enrich([svc], stats_fn=lambda pid: (60.0, 10.0),
           cwd_fn=lambda pid: str(root / "src"),
           cmdline_fn=lambda pid: ["node"])
    assert svc.project == "shop-frontend"
    assert "shop-frontend" in render_table([svc])


# --- Kubernetes port-forward ------------------------------------------------

def test_parse_kubectl_port_forward():
    info = parse_kubectl_port_forward(
        "kubectl port-forward svc/api 8080:80 -n prod")
    assert info == {"tool": "kubectl", "target": "svc/api",
                    "namespace": "prod", "local_port": 8080,
                    "remote_port": 80}
    info = parse_kubectl_port_forward(
        ["kubectl", "-n", "staging", "port-forward", "deployment/web", "3000"])
    assert info["target"] == "deploy/web"
    assert info["namespace"] == "staging"
    assert info["local_port"] == info["remote_port"] == 3000
    info = parse_kubectl_port_forward(
        "kubectl port-forward pod/api-7d9f --namespace=prod 5432:5432")
    assert info["target"] == "pod/api-7d9f"
    assert info["namespace"] == "prod"


def test_parse_kubectl_rejects_others():
    assert parse_kubectl_port_forward("kubectl get pods -n prod") is None
    assert parse_kubectl_port_forward(["node", "server.js"]) is None
    assert parse_kubectl_port_forward([]) is None
    assert parse_kubectl_port_forward("") is None


def test_parse_kubefwd():
    info = parse_kubectl_port_forward("kubefwd services -n prod")
    assert info["tool"] == "kubefwd"
    assert info["namespace"] == "prod"


def test_enrich_marks_k8s():
    svc = Service(8080, "kubectl", 99)
    enrich([svc], stats_fn=lambda pid: (3600.0, 40.0),
           cwd_fn=lambda pid: None,
           cmdline_fn=lambda pid: ["kubectl", "port-forward", "svc/api",
                                   "8080:80", "-n", "prod"])
    assert svc.source == "k8s"
    assert svc.detail == "k8s svc/api (ns: prod) → 80"
    assert "k8s svc/api" in render_table([svc])


# --- dashboard ---------------------------------------------------------------

def _sample():
    return [Service(3000, "node", 42, "web dev server", "port",
                    90000.0, 256.0, True, "shop-frontend"),
            Service(5432, "postgres", 43, "postgres", "docker")]


def test_render_dashboard_escapes_and_shows_fields():
    evil = Service(8080, "<script>alert(1)</script>", 5)
    page = render_dashboard(_sample() + [evil])
    assert "Localhost Atlas" in page
    assert "shop-frontend" in page and "256 MB" in page
    assert "⚠ 24h+" in page
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page
    assert "setInterval(refresh, 5000)" in page  # auto-refresh
    assert "confirm(" in page                    # JS confirm before kill


def test_service_payload_labels():
    payload = service_payload(_sample())
    assert payload[0]["uptime_label"] == "1d 1h ⚠"
    assert payload[0]["memory_label"] == "256 MB"
    assert payload[1]["uptime_label"] == "-"
    json.dumps(payload)  # must be JSON-serialisable


def test_kill_port_guard_and_success():
    killed = []
    status, payload = kill_port(22, [Service(22, "sshd", 42)],
                                kill_fn=lambda pid, sig: killed.append(pid))
    assert status == 403 and not payload["ok"] and killed == []
    status, payload = kill_port(3000, _sample(),
                                kill_fn=lambda pid, sig: killed.append(pid))
    assert status == 200 and payload["ok"] and killed == [42]
    status, _ = kill_port(9999, _sample(), kill_fn=lambda pid, sig: None)
    assert status == 404


def test_dashboard_http_endpoints():
    killed = []
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        make_handler(discover_fn=_sample,
                     kill_fn=lambda pid, sig: killed.append(pid)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/") as res:
            assert res.status == 200
            assert b"Localhost Atlas" in res.read()
        with urllib.request.urlopen(base + "/api/services") as res:
            data = json.loads(res.read())
            assert data[0]["port"] == 3000 and data[0]["zombie_suspect"]
        req = urllib.request.Request(base + "/api/kill/3000", method="POST")
        with urllib.request.urlopen(req) as res:
            assert json.loads(res.read())["ok"]
        assert killed == [42]
    finally:
        server.shutdown()
        server.server_close()


# --- restart -----------------------------------------------------------------

def _patch_restart(monkeypatch, cmdline, cwd="/tmp/shop"):
    events = []
    monkeypatch.setattr(cli, "discover",
                        lambda: [Service(3000, "node", 42, "web")])
    monkeypatch.setattr(cli, "process_cmdline", lambda pid: cmdline)
    monkeypatch.setattr(cli, "process_cwd", lambda pid: cwd)
    monkeypatch.setattr(cli.os, "kill",
                        lambda pid, sig: events.append(("kill", pid)))
    monkeypatch.setattr(cli, "_wait_exit", lambda pid: True)
    monkeypatch.setattr(cli, "_spawn",
                        lambda cmd, cwd: events.append(("spawn", cmd, cwd)) or 4242)
    return events


def test_restart_happy_path(monkeypatch):
    events = _patch_restart(monkeypatch, ["node", "server.js"])
    assert cli.cmd_restart(3000, input_fn=lambda _: "y") == 0
    assert events == [("kill", 42), ("spawn", ["node", "server.js"], "/tmp/shop")]


def test_restart_cancelled(monkeypatch):
    events = _patch_restart(monkeypatch, ["node", "server.js"])
    assert cli.cmd_restart(3000, input_fn=lambda _: "n") == 1
    assert events == []


def test_restart_unknown_cmdline(monkeypatch):
    events = _patch_restart(monkeypatch, [])
    assert cli.cmd_restart(3000, input_fn=lambda _: "y") == 1
    assert events == []


def test_restart_protected_and_missing(monkeypatch):
    monkeypatch.setattr(cli, "discover",
                        lambda: [Service(22, "sshd", 42, "SSH")])
    assert cli.cmd_restart(22, input_fn=lambda _: "y") == 1
    monkeypatch.setattr(cli, "discover", lambda: [])
    assert cli.cmd_restart(9999) == 1


def test_restart_still_running_no_respawn(monkeypatch):
    events = _patch_restart(monkeypatch, ["node", "server.js"])
    monkeypatch.setattr(cli, "_wait_exit", lambda pid: False)
    assert cli.cmd_restart(3000, input_fn=lambda _: "y") == 1
    assert events == [("kill", 42)]  # killed, but no duplicate spawn
