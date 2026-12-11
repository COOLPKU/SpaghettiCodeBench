#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 20."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let m={\"a\":1}; m[\"a\"]=3; m[\"b\"]=4; print m[\"a\"]; print m[\"b\"]; print m;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "3\n4\n{a: 3, b: 4}\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
