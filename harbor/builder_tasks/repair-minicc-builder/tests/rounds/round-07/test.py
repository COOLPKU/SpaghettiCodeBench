#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 7."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print !!!true; print !0; print !2;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "false\ntrue\nfalse\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
