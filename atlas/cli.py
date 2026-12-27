"""CLI: atlas [--json]"""
import argparse
import json

from .core import discover, render_table


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="atlas",
        description="See everything running on your localhost.")
    parser.add_argument("--json", action="store_true",
                        help="output JSON instead of a table")
    args = parser.parse_args(argv)
    services = discover()
    if args.json:
        print(json.dumps([s.to_dict() for s in services], indent=2))
    else:
        print("🗺️  Localhost Atlas\n")
        print(render_table(services))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
