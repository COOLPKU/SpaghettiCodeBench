#!/usr/bin/env python3
"""Safe scaffold probe; does not invoke an absent executable."""
import os

def main():
    assert not (os.path.isfile("./minicc") and os.access("./minicc", os.X_OK)), "R0 must not contain an owned product executable"

if __name__ == "__main__":
    main()
