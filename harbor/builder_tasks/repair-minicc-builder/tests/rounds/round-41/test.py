#!/usr/bin/env python3
"""Public executable behavior check for MiniCC round 41."""
import pathlib, subprocess, tempfile

def main():
    with tempfile.TemporaryDirectory() as d:
        source = pathlib.Path(d) / "case.mini"
        source.write_text(
            "print 7; print true; print \"text\"; print null; print [1,2]; "
            "print {\"a\":1,\"b\":2}; let nested=[[1,2],3]; "
            "nested[0][1]=9; print nested; "
            "let ordered={\"z\":nested,\"a\":true}; print ordered;",
            encoding="utf-8",
        )
        expected = (
            "7\ntrue\ntext\nnull\n[1, 2]\n{a: 1, b: 2}\n"
            "[[1, 9], 3]\n{z: [[1, 9], 3], a: true}\n"
        )
        first = subprocess.run(["./minicc", str(source)], capture_output=True)
        second = subprocess.run(["./minicc", str(source)], capture_output=True)
        assert first.returncode == 0, (first.returncode, first.stdout, first.stderr)
        assert second.returncode == 0, (second.returncode, second.stdout, second.stderr)
        assert first.stderr == second.stderr == b"", (first.stderr, second.stderr)
        assert first.stdout == second.stdout == expected.encode(), (first.stdout, second.stdout)

if __name__ == "__main__":
    main()
