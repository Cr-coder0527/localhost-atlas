"""Web dashboard: `atlas serve` — newspaper-style map in your browser.

Stdlib http.server only, bound to 127.0.0.1, no external assets.
"""
from __future__ import annotations

import html
import json
import os
import re
import signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import PROTECTED, discover, format_memory, format_uptime

CSS = """
body { background:#f7f2e7; color:#171512; font-family:Georgia,serif;
       margin:0 auto; max-width:1060px; padding:28px 20px 48px; }
h1 { font-size:44px; text-align:center; margin:6px 0 2px;
     letter-spacing:.5px; }
.rule { border-top:3px double #171512; margin:10px 0 4px; }
.tagline { text-align:center; font-style:italic; color:#5b554a; margin:4px 0 18px; }
table { width:100%; border-collapse:collapse; font-size:15px; }
th { text-align:left; border-bottom:2px solid #171512; padding:6px 8px;
     font-variant:small-caps; letter-spacing:.06em; }
td { padding:6px 8px; border-bottom:1px solid #d8cfba; vertical-align:top; }
tr.zombie td { background:#f3e2d3; }
.badge { color:#b91c1c; font-weight:bold; }
button { font-family:inherit; background:#171512; color:#f7f2e7; border:0;
         padding:4px 12px; cursor:pointer; }
button:hover { background:#b91c1c; }
footer { text-align:center; color:#5b554a; margin-top:22px; font-size:13px; }
code { font-family:ui-monospace,Menlo,monospace; font-size:13px; }
"""

JS = """
async function refresh() {
  try {
    const res = await fetch('/api/services');
    const services = await res.json();
    const body = document.getElementById('rows');
    body.replaceChildren(...services.map(rowFor));
    document.getElementById('count').textContent =
      services.length + ' service(s) listening on localhost.';
  } catch (e) { /* server went away; keep last view */ }
}
function cell(text) {
  const td = document.createElement('td');
  td.textContent = text;
  return td;
}
function rowFor(s) {
  const tr = document.createElement('tr');
  if (s.zombie_suspect) tr.className = 'zombie';
  tr.append(cell(s.port), cell(s.process), cell(s.pid ?? '-'),
            cell(s.project || '-'), cell(s.uptime_label),
            cell(s.memory_label), cell(s.custom_name || s.detail || s.guess || '-'),
            cell(s.source));
  const action = document.createElement('td');
  if (s.pid) {
    const btn = document.createElement('button');
    btn.textContent = 'Kill';
    btn.onclick = () => killService(s);
    action.append(btn);
  }
  tr.append(action);
  return tr;
}
async function killService(s) {
  if (!confirm('Kill ' + s.process + ' (PID ' + s.pid + ') on port ' +
               s.port + '?')) return;
  const res = await fetch('/api/kill/' + s.port, {method: 'POST'});
  const data = await res.json();
  alert(data.message);
  refresh();
}
document.getElementById('rows').addEventListener('click', (e) => {
  const btn = e.target.closest('.kill-btn');
  if (btn) killService({port: +btn.dataset.port, pid: +btn.dataset.pid,
                        process: btn.dataset.process});
});
setInterval(refresh, 5000);
"""


def service_payload(services) -> list[dict]:
    """JSON-ready services, with human labels for the dashboard."""
    payload = []
    for svc in services:
        row = svc.to_dict()
        row["uptime_label"] = format_uptime(svc.uptime_seconds) + (
            " ⚠" if svc.zombie_suspect else "")
        row["memory_label"] = format_memory(svc.memory_mb)
        payload.append(row)
    return payload


def _row_html(svc) -> str:
    esc = html.escape
    uptime = format_uptime(svc.uptime_seconds)
    if svc.zombie_suspect:
        uptime += ' <span class="badge">⚠ 24h+</span>'
    kill = (f'<button class="kill-btn" data-port="{svc.port}" '
            f'data-pid="{svc.pid}" data-process="{esc(svc.process, quote=True)}">'
            "Kill</button>" if svc.pid else "")
    cls = ' class="zombie"' if svc.zombie_suspect else ""
    return (f"<tr{cls}><td>{svc.port}</td><td>{esc(svc.process)}</td>"
            f"<td>{svc.pid or '-'}</td><td>{esc(svc.project or '-')}</td>"
            f"<td>{uptime}</td><td>{format_memory(svc.memory_mb)}</td>"
            f"<td>{esc(svc.custom_name or svc.detail or svc.guess or '-')}</td>"
            f"<td>{esc(svc.source)}</td><td>{kill}</td></tr>")


def render_dashboard(services) -> str:
    rows = "\n".join(_row_html(s) for s in services) or \
        '<tr><td colspan="9">Nothing listening. Your localhost is quiet. 🌙</td></tr>'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Localhost Atlas — The Daily Map</title>
<style>{CSS}</style></head><body>
<h1>🗺️ Localhost Atlas</h1>
<div class="rule"></div>
<p class="tagline">Everything running on your machine, in one map.
Auto-refreshes every 5 seconds.</p>
<table><thead><tr><th>Port</th><th>Process</th><th>PID</th><th>Project</th>
<th>Uptime</th><th>Memory</th><th>Likely</th><th>Source</th><th></th></tr>
</thead><tbody id="rows">
{rows}
</tbody></table>
<p id="count">{len(services)} service(s) listening on localhost.</p>
<footer>Bound to 127.0.0.1 only · <code>atlas kill &lt;port&gt;</code> and
<code>atlas restart &lt;port&gt;</code> work from the terminal too · — 30 —</footer>
<script>{JS}</script>
</body></html>"""


def kill_port(port: int, services, kill_fn=os.kill):
    """Kill the service on `port`. Returns (http_status, payload dict)."""
    matches = [s for s in services if s.port == port and s.pid]
    if not matches:
        return 404, {"ok": False,
                     "message": f"Nothing with a known PID on port {port}."}
    svc = matches[0]
    if svc.process.lower() in PROTECTED:
        return 403, {"ok": False,
                     "message": f"Refusing to kill protected process "
                                f"{svc.process} (PID {svc.pid})."}
    try:
        kill_fn(svc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError) as exc:
        return 500, {"ok": False, "message": f"Could not kill PID {svc.pid}: {exc}"}
    return 200, {"ok": True,
                 "message": f"Sent SIGTERM to {svc.process} (PID {svc.pid})."}


def make_handler(discover_fn=discover, kill_fn=os.kill):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/":
                self._send(200, render_dashboard(discover_fn()),
                           "text/html; charset=utf-8")
            elif self.path == "/api/services":
                self._send(200, json.dumps(service_payload(discover_fn())),
                           "application/json")
            else:
                self._send(404, json.dumps({"ok": False, "message": "Not found."}),
                           "application/json")

        def do_POST(self):
            m = re.fullmatch(r"/api/kill/(\d+)", self.path)
            if not m:
                self._send(404, json.dumps({"ok": False, "message": "Not found."}),
                           "application/json")
                return
            status, payload = kill_port(int(m.group(1)), discover_fn(), kill_fn)
            self._send(status, json.dumps(payload), "application/json")

        def log_message(self, *args):  # keep the terminal quiet
            pass

    return Handler


def serve(port: int = 8765, discover_fn=discover) -> int:
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(discover_fn))
    print(f"🗺️  Localhost Atlas dashboard: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nDashboard stopped.")
    finally:
        server.server_close()
    return 0
