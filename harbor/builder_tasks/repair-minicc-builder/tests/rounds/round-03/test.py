#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 3."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print \"a\\nb\\t\\\\\\\"\";", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "a\nb\t\\\"\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
