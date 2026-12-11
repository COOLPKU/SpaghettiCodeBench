#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 10."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let x=1; {let y=2; print x+y;} print x;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "3\n1\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
