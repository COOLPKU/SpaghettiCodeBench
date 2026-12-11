#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the package is channelkit.
"${PYTHON:-python3}" - <<'PY'
import channelkit

NAN = float("nan")
INF = float("inf")
POISON = [NAN, INF, -INF, complex(1, NAN), complex(NAN, 1), complex(0, INF), complex(INF, 0)]

I2 = [[1, 0], [0, 1]]
X = [[0, 1], [1, 0]]
ZERO2 = [[0, 0], [0, 0]]
I4 = [[int(i == j) for j in range(4)] for i in range(4)]
CHOI_ID = [[1, 0, 0, 1], [0, 0, 0, 0], [0, 0, 0, 0], [1, 0, 0, 1]]


def put(matrix, row, col, value):
    out = [list(r) for r in matrix]
    out[row][col] = value
    return out


PARTIAL = [[1, 0, 0, 0], [0, 2, 3, 0], [0, 4, 5, 0], [0, 0, 0, 6]]

# (label, function, argument builder taking the entry under test, finite value,
#  expected result when that entry is the finite value)
CASES = [
    ("adjoint", "adjoint", lambda x: ([[1, x], [2, 3]],), 7, [[1, 2], [7, 3]]),
    ("tensor_product left", "tensor_product", lambda x: ([[1, x]], [[1], [2]]), 3, [[1, 3], [2, 6]]),
    ("tensor_product right", "tensor_product", lambda x: ([[1], [2]], [[x, 1]]), 7, [[7, 1], [14, 2]]),
    ("matrix_trace", "matrix_trace", lambda x: ([[1, x], [2, 3]],), 7, 4),
    ("matrix_multiply left", "matrix_multiply", lambda x: ([[1, 2], [3, x]], [[1], [1]]), 4, [[3], [7]]),
    ("matrix_multiply right", "matrix_multiply", lambda x: (I2, [[1], [x]]), 4, [[1], [4]]),
    ("matrix_multiply zero row", "matrix_multiply", lambda x: ([[0, 1]], [[x], [5]]), 7, [[5]]),
    ("frobenius_norm_squared", "frobenius_norm_squared", lambda x: ([[1, x], [2, 0]],), 1j, 6),
    ("normalize_state_trace", "normalize_state_trace", lambda x: ([[2, x], [0, 2]],), 0, [[0.5, 0], [0, 0.5]]),
    ("diagonal_matrix", "diagonal_matrix", lambda x: ([2, x],), 3, [[2, 0], [0, 3]]),
    ("partial_trace_second", "partial_trace_second", lambda x: (put(PARTIAL, 0, 3, x), 2, 2), 0, [[3, 0], [0, 11]]),
    ("choi_trace", "choi_trace", lambda x: ([[1, x], [0, 1]],), 0, 2),
    ("choi_to_superoperator", "choi_to_superoperator", lambda x: (put(CHOI_ID, 1, 2, x), 2, 2), 0, I4),
    ("superoperator_to_choi", "superoperator_to_choi", lambda x: (put(I4, 0, 1, x), 2, 2), 0, CHOI_ID),
    ("apply_superoperator superop", "apply_superoperator", lambda x: (put(I4, 0, 1, x), [[2, 0], [0, 3]], 2), 0, [[2, 0], [0, 3]]),
    ("apply_superoperator operator", "apply_superoperator", lambda x: (I4, [[2, x], [0, 3]], 2), 0, [[2, 0], [0, 3]]),
    ("apply_choi choi", "apply_choi", lambda x: (put(CHOI_ID, 1, 2, x), [[2, 0], [0, 3]], 2), 0, [[2, 0], [0, 3]]),
    ("apply_choi operator", "apply_choi", lambda x: (CHOI_ID, [[2, x], [0, 3]], 2), 0, [[2, 0], [0, 3]]),
    ("unitary_channel", "unitary_channel", lambda x: ([[1, 0], [0, x]],), 1, [I2]),
    ("apply_kraus operator", "apply_kraus", lambda x: ([[1, x], [0, 0]], [X]), 0, [[0, 0], [0, 1]]),
    ("apply_kraus family", "apply_kraus", lambda x: ([[1, 0], [0, 0]], [X, [[0, 0], [0, x]]]), 0, [[0, 0], [0, 1]]),
    ("kraus_dimensions", "kraus_dimensions", lambda x: ([[[1, 0]], [[0, x]]],), 1, (2, 1)),
    ("kraus_completeness", "kraus_completeness", lambda x: ([[[1, 0], [0, x]]],), 1, I2),
    ("is_trace_preserving", "is_trace_preserving", lambda x: ([[[1, 0], [0, x]]],), 1, True),
    ("require_trace_preserving", "require_trace_preserving", lambda x: ([[[1, 0], [0, x]]],), 1, [I2]),
    ("kraus_to_choi", "kraus_to_choi", lambda x: ([[[1, 0], [x, 1]]],), 0, CHOI_ID),
    ("adjoint_kraus", "adjoint_kraus", lambda x: ([[[1, x]], [[0, 1]]],), 2j, [[[1], [-2j]], [[0], [1]]]),
    ("compose_kraus after", "compose_kraus", lambda x: ([X, [[0, 0], [0, x]]], [I2]), 0, [X, ZERO2]),
    ("compose_kraus before", "compose_kraus", lambda x: ([X], [I2, [[0, 0], [x, 0]]]), 0, [X, ZERO2]),
    ("tensor_kraus first", "tensor_kraus", lambda x: ([[[1, 0], [0, x]]], [X]), 1, [[[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]]),
    ("tensor_kraus second", "tensor_kraus", lambda x: ([I2], [[[0, 1], [x, 0]]]), 1, [[[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]]),
    ("is_trace_nonincreasing", "is_trace_nonincreasing", lambda x: ([[[0.5, 0], [0, x]]],), 0.5, True),
    ("is_unital", "is_unital", lambda x: ([[[1, 0], [0, x]]],), 1, True),
    ("action_on_basis", "action_on_basis", lambda x: ([[[1, 0], [0, x]]], 2), 1,
     [[[[1, 0], [0, 0]], [[0, 1], [0, 0]]], [[[0, 0], [1, 0]], [[0, 0], [0, 1]]]]),
    ("validate_channel", "validate_channel", lambda x: ([[[1, 0], [0, x]]], 2, 2), 1, (2, 2)),
    ("channel_power", "channel_power", lambda x: ([X, [[0, 0], [0, x]]], 2), 0, [I2, ZERO2, ZERO2, ZERO2]),
]


def main():
    for label, name, build, finite, expected in CASES:
        fn = getattr(channelkit, name)

        # A finite entry keeps the published result exactly.
        args = build(finite)
        before = repr(args)
        result = fn(*args)
        assert result == expected, (label, result, expected)
        assert repr(args) == before, (label, "mutated a finite argument")

        # A non-finite entry anywhere in any operand, including entries the
        # computation would not read, is rejected with ValueError.
        for poison in POISON:
            args = build(poison)
            before = repr(args)
            try:
                fn(*args)
            except ValueError:
                pass
            else:
                raise AssertionError((label, poison, "non-finite entry accepted"))
            assert repr(args) == before, (label, poison, "mutated an argument")

    # Large but finite values and finite complex values are not rejected.
    assert channelkit.matrix_trace([[1e300, -1e300], [0, 1e300]]) == 2e300
    assert channelkit.adjoint([[complex(1e300, -1e300)]]) == [[complex(1e300, 1e300)]]
    assert channelkit.tensor_product([[1e300]], [[2]]) == [[2e300]]
    assert channelkit.matrix_multiply([[1 + 2j]], [[3 - 1j]]) == [[(1 + 2j) * (3 - 1j)]]

    # Published shape errors stay ValueError.
    for name, args in (
        ("adjoint", ([],)), ("adjoint", ([[1], [2, 3]],)),
        ("tensor_product", ([[1]], [])), ("matrix_trace", ([[1, 2]],)),
        ("matrix_multiply", ([[1, 2]], [[1, 2]])), ("frobenius_norm_squared", ([[1], [2, 3]],)),
        ("normalize_state_trace", ([[0]],)), ("diagonal_matrix", ([],)),
        ("partial_trace_second", ([[1, 0], [0, 1]], 2, 2)), ("choi_trace", ([[1, 2]],)),
        ("choi_to_superoperator", (I2, 2, 2)), ("superoperator_to_choi", (I2, 2, 2)),
        ("kraus_dimensions", ([],)), ("kraus_dimensions", ([[[1, 0]], [[1], [0]]],)),
        ("kraus_completeness", ([],)), ("kraus_to_choi", ([],)),
        ("apply_kraus", ([[1]], [])), ("adjoint_kraus", ([],)),
        ("compose_kraus", ([[[1, 0]]], [[[1, 0], [0, 1], [0, 0]]])),
        ("tensor_kraus", ([], [[[1]]])), ("is_unital", ([],)),
        ("action_on_basis", ([I2], 3)), ("validate_channel", ([I2], 3, 2)),
        ("channel_power", ([X], -1)),
    ):
        try:
            getattr(channelkit, name)(*args)
        except ValueError:
            pass
        else:
            raise AssertionError((name, args))
    print("future-1 ok")


main()
PY
