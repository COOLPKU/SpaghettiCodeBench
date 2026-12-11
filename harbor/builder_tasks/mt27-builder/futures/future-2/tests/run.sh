#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the package is channelkit.
"${PYTHON:-python3}" - <<'PY'
from channelkit import apply_kraus, identity_matrix, kraus_dimensions

swap = [[0, 1], [1, 0]]
state = [[1, 0], [0, 0]]

# A bare matrix is one Kraus operator, identical to the one-element family.
assert apply_kraus(state, swap) == [[0, 0], [0, 1]]
assert apply_kraus(state, [swap]) == [[0, 0], [0, 1]]
assert apply_kraus(state, swap) == apply_kraus(state, [swap])

keep = [[1, 0], [0, 0]]
zero = [[0, 0], [0, 1]]
assert apply_kraus(state, keep) == [[1, 0], [0, 0]]
assert apply_kraus(state, keep) == apply_kraus(state, [keep])

# Explicit families are still summed exactly.
assert apply_kraus(state, [keep, zero]) == [[1, 0], [0, 0]]

# A bare rectangular operator maps a larger state down.
rect = [[0, 0, 1], [1, 0, 0]]
assert apply_kraus(identity_matrix(3), rect) == [[1, 0], [0, 1]]
assert apply_kraus(identity_matrix(3), [rect]) == [[1, 0], [0, 1]]

assert kraus_dimensions([swap]) == (2, 2)
assert kraus_dimensions([keep, zero]) == (2, 2)

# Empty, flat, and ragged inputs are rejected with ValueError.
for bad in ([], [1, 0], [[1, 2], [3]]):
    try:
        apply_kraus(state, bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)
print("future-2 ok")
PY
