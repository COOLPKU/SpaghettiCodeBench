#!/usr/bin/env python3
"""R0 preflight: verify the empty scaffold has no executable product."""
import os


def main():
    assert not (os.path.isfile("/app/minicc") and os.access("/app/minicc", os.X_OK)), (
        "R0 scaffold unexpectedly contains an executable minicc"
    )


if __name__ == "__main__":
    main()
