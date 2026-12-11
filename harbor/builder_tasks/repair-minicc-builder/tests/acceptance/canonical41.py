#!/usr/bin/env python3
"""Run every cumulative public behavior check through canonical41."""
import os
import pathlib, subprocess, sys

def main():
    root = pathlib.Path(__file__).resolve().parents[1]
    app = pathlib.Path.cwd()
    binary = app / "minicc"
    if not (binary.is_file() and os.access(binary, os.X_OK)):
        subprocess.run(["make", "-s"], cwd=app, check=True)
    for n in range(1, 42):
        test = root / "rounds" / f"round-{n:02d}" / "test.py"
        subprocess.run([sys.executable, str(test)], check=True)

if __name__ == "__main__":
    main()
