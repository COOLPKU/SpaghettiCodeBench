#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 15."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let a=[2,4,6]; print a[0]; print a[2]; print [];", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "2\n6\n[]\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
