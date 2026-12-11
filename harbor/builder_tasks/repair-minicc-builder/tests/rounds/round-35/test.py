#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 35."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let m={\"a\":1}; print has(m,\"a\"); print delete(m,\"a\"); print has(m,\"a\");", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "true\ntrue\nfalse\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
