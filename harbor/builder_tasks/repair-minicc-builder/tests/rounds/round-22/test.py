#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 22."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("fn add(a,b){return a+b;} print add(3,4); fn f(){return;} print f(); fn g(){} print g();", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "7\nnull\nnull\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
