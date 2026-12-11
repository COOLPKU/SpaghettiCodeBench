#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 30."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print \"abcdef\".slice(1,4); print \"abc\".slice(2,1); print \"abcdef\".slice(0,99);", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "bcd\n\nabcdef\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
