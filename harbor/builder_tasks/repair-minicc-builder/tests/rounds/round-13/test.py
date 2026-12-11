#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 13."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text("let i=0; for(;i<6;i=i+1){if(i==3){break;} } print i;", encoding="utf-8")
        p = subprocess.run(["./minicc", str(source)], text=True, capture_output=True)
        assert p.returncode == 0, (p.returncode, p.stdout, p.stderr)
        assert p.stdout == "3\n", (p.stdout, p.stderr)

if __name__ == "__main__":
    main()
