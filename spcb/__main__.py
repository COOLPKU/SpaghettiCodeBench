"""Command line entry point for the SpaghettiCodeBench helper CLIs.

Usage: python3 -m spcb <command> [options]

Commands: qualify, audit, analyze, report, repair, zero, pack, bind.
Builder and maintainer runs use run_builders.py / run_futures.py directly.
"""
from __future__ import annotations

import sys

from . import analyze, audit, bind, pack, qualify, repair, report, zero

COMMANDS = {
    "qualify": qualify,
    "audit": audit,
    "analyze": analyze,
    "report": report,
    "repair": repair,
    "zero": zero,
    "pack": pack,
    "bind": bind,
}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("usage: python3 -m spcb {" + ",".join(sorted(COMMANDS)) + "} ...",
              file=sys.stderr)
        return 2
    name = sys.argv.pop(1)
    return COMMANDS[name].main() or 0


if __name__ == "__main__":
    raise SystemExit(main())
