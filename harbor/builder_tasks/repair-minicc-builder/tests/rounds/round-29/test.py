#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 29."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("fn fact(n){if(n<=1){return 1;} return n*fact(n-1);} print fact(5);", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "120\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
