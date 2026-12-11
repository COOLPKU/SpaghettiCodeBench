#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 31."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print \"banana\".indexOf(\"na\"); print \"x\".indexOf(\"z\"); print \"abc\".indexOf(\"\");", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "2\n-1\n0\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
