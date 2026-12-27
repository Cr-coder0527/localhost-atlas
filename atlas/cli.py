"""CLI: atlas [--json] | atlas kill <port> [--force]"""
import argparse
import json
import os
import signal
import sys

from .core import discover, render_table

PROTECTED = {"systemd", "init", "sshd", "dockerd", "containerd", "kubelet"}


def cmd_kill(port, force=False, input_fn=input):
    matches = [s for s in discover() if s.port == port and s.pid]
    if not matches:
        print(f"Nothing with a known PID is listening on port {port}.")
        return 1
    svc = matches[0]
    if svc.process.lower() in PROTECTED and not force:
        print(f"Refusing to kill protected process {svc.process} "
              f"(PID {svc.pid}). Use --force if you really mean it.")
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


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "kill":
        parser = argparse.ArgumentParser(prog="atlas kill")
        parser.add_argument("port", type=int)
        parser.add_argument("--force", action="store_true",
                            help="allow killing protected processes")
        args = parser.parse_args(argv[1:])
        return cmd_kill(args.port, force=args.force)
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
        print("\nTip: `atlas kill <port>` stops a service (asks first).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
