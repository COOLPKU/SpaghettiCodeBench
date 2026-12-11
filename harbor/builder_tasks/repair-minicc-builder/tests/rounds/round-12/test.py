#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 12."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let s=0; for(let i=1;i<=3;i=i+1){s=s+i;} print s;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "6\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
