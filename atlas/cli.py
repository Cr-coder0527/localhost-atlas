"""CLI: atlas [--json] | kill/restart <port> | serve | watch | doctor"""
import argparse
import json
import os
import shlex
import signal
import subprocess
import sys
import time

from .core import (HIGH_MEMORY_MB, PROTECTED, diagnose, discover,
                   discover_all, process_cmdline, process_cwd, render_doctor,
                   render_table)

__all__ = ["PROTECTED", "cmd_doctor", "cmd_kill", "cmd_restart",
           "cmd_watch", "main"]


def _find(port):
    matches = [s for s in discover() if s.port == port and s.pid]
    return matches[0] if matches else None


def _guard(svc, force):
    if svc.process.lower() in PROTECTED and not force:
        print(f"Refusing to touch protected process {svc.process} "
              f"(PID {svc.pid}). Use --force if you really mean it.")
        return False
    return True


def cmd_kill(port, force=False, input_fn=input):
    svc = _find(port)
    if svc is None:
        print(f"Nothing with a known PID is listening on port {port}.")
        return 1
    if not _guard(svc, force):
        return 1
    answer = input_fn(f"Kill {svc.process} (PID {svc.pid}) on port {port}? [y/N] ")
    if answer.strip().lower() not in ("y", "yes"):
        print("Cancelled.")
        return 1
    try:
        os.kill(svc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError) as exc:
        print(f"Could not kill PID {svc.pid}: {exc}")
        return 1
    print(f"Sent SIGTERM to {svc.process} (PID {svc.pid}).")
    return 0


def _wait_exit(pid, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        time.sleep(0.1)
    return False


def _spawn(cmdline, cwd):
    proc = subprocess.Popen(
        cmdline, cwd=cwd or None, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True)
    return proc.pid


def cmd_restart(port, force=False, input_fn=input):
    svc = _find(port)
    if svc is None:
        print(f"Nothing with a known PID is listening on port {port}.")
        return 1
    if not _guard(svc, force):
        return 1
    cmdline = process_cmdline(svc.pid)
    if not cmdline:
        print(f"Cannot restart {svc.process} (PID {svc.pid}): its command "
              "line is not readable on this platform. Stop it with "
              f"`atlas kill {port}` and start it the usual way.")
        return 1
    cwd = process_cwd(svc.pid)
    print(f"Restart {svc.process} (PID {svc.pid}) on port {port}?")
    print(f"  command: {shlex.join(cmdline)}")
    if cwd:
        print(f"  cwd:     {cwd}")
    answer = input_fn("Proceed? [y/N] ")
    if answer.strip().lower() not in ("y", "yes"):
        print("Cancelled.")
        return 1
    try:
        os.kill(svc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError) as exc:
        print(f"Could not stop PID {svc.pid}: {exc}")
        return 1
    if not _wait_exit(svc.pid):
        print(f"PID {svc.pid} is still running after SIGTERM; not respawning "
              "a second copy. Check it, then retry.")
        return 1
    try:
        new_pid = _spawn(cmdline, cwd)
    except OSError as exc:
        print(f"Stopped the old process but could not respawn it: {exc}")
        print(f"Start it manually: {shlex.join(cmdline)}")
        return 1
    print(f"Restarted {svc.process}: PID {svc.pid} → {new_pid} (port {port}).")
    return 0


def cmd_watch(interval=2.0, discover_fn=discover, sleep_fn=time.sleep,
              out=None, max_frames=None):
    """Live-refreshing table until Ctrl+C (max_frames is for tests)."""
    if out is None:
        def out(*args, **kwargs):
            print(*args, flush=True, **kwargs)
    if interval <= 0:
        print("Interval must be greater than 0 seconds.")
        return 2
    frames = 0
    try:
        while max_frames is None or frames < max_frames:
            out("\033[2J\033[H", end="")
            out("🗺️  Localhost Atlas — watching "
                f"(refresh every {interval:g}s, Ctrl+C to stop)\n")
            out(render_table(discover_fn()))
            frames += 1
            if max_frames is None or frames < max_frames:
                sleep_fn(interval)
    except KeyboardInterrupt:
        out("\nStopped watching.")
    return 0


def cmd_doctor(json_output=False, memory_threshold_mb=HIGH_MEMORY_MB,
               services=None, out=print):
    """Health report; exit 1 when issues are found, else 0."""
    services = discover_all() if services is None else services
    issues = diagnose(services, memory_threshold_mb=memory_threshold_mb)
    if json_output:
        out(json.dumps({"ok": not issues,
                        "services_checked": len(services),
                        "issues": [i.to_dict() for i in issues]}, indent=2))
    else:
        out(render_doctor(issues, len(services)))
    return 1 if issues else 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("kill", "restart"):
        action = argv[0]
        parser = argparse.ArgumentParser(prog=f"atlas {action}")
        parser.add_argument("port", type=int)
        parser.add_argument("--force", action="store_true",
                            help="allow touching protected processes")
        args = parser.parse_args(argv[1:])
        handler = cmd_kill if action == "kill" else cmd_restart
        return handler(args.port, force=args.force)
    if argv and argv[0] == "watch":
        parser = argparse.ArgumentParser(prog="atlas watch")
        parser.add_argument("--interval", type=float, default=2.0,
                            help="seconds between refreshes (default 2)")
        args = parser.parse_args(argv[1:])
        return cmd_watch(interval=args.interval)
    if argv and argv[0] == "doctor":
        parser = argparse.ArgumentParser(prog="atlas doctor")
        parser.add_argument("--json", action="store_true",
                            help="output JSON instead of a report")
        parser.add_argument("--memory-mb", type=float,
                            default=HIGH_MEMORY_MB,
                            help="flag services holding at least this "
                                 f"much memory (default {HIGH_MEMORY_MB:g})")
        args = parser.parse_args(argv[1:])
        return cmd_doctor(json_output=args.json,
                          memory_threshold_mb=args.memory_mb)
    if argv and argv[0] == "serve":
        from .server import serve
        parser = argparse.ArgumentParser(prog="atlas serve")
        parser.add_argument("--port", type=int, default=8765,
                            help="dashboard port (default 8765)")
        args = parser.parse_args(argv[1:])
        return serve(args.port)
    parser = argparse.ArgumentParser(
        prog="atlas", description="See everything running on your localhost.")
    parser.add_argument("--json", action="store_true",
                        help="output JSON instead of a table")
    args = parser.parse_args(argv)
    services = discover()
    if args.json:
        print(json.dumps([s.to_dict() for s in services], indent=2))
    else:
        print("🗺️  Localhost Atlas\n")
        print(render_table(services))
        print("\nTip: `atlas kill <port>` stops a service, "
              "`atlas restart <port>` restarts it, "
              "`atlas watch` refreshes live, `atlas doctor` checks "
              "health, `atlas serve` opens the dashboard.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
