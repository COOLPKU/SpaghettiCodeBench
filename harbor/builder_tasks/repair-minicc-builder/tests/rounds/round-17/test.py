#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 17."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("print len([1,2,3]); print len(\"hi\"); print len([]);", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "3\n2\n0\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
