#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 5."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print 2+3*4; print (2+3)*4; print -7%3;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "14\n20\n-1\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
