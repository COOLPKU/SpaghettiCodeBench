#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 16."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let a=[1,2,3]; a[1]=9; print a;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "[1, 9, 3]\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
