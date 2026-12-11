#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the package is channelkit.
"${PYTHON:-python3}" - <<'PY'
import channelkit
from channelkit import (apply_kraus, computational_measurement, dephasing_channel,
                        diagonal_matrix, identity_matrix, is_trace_preserving,
                        kraus_dimensions, partial_trace_second)


def feature(name):
    try:
        return getattr(channelkit, name)
    except AttributeError:
        raise AssertionError(
            "FeatureMissing: channelkit.%s is not implemented" % name
        ) from None


def main():
    replacement_channel = feature("replacement_channel")

    def close(actual, expected, tol=1e-12):
        assert len(actual) == len(expected), (actual, expected)
        for a_row, e_row in zip(actual, expected):
            assert len(a_row) == len(e_row), (actual, expected)
            for a, e in zip(a_row, e_row):
                assert abs(complex(a) - complex(e)) <= tol, (actual, expected)


    state = diagonal_matrix([0.5, 0.3, 0.2])
    kraus = replacement_channel(state, 2)
    assert isinstance(kraus, list) and len(kraus) == 6
    assert all(len(op) == 3 and all(len(row) == 2 for row in op) for op in kraus)
    assert kraus_dimensions(kraus) == (2, 3)
    assert is_trace_preserving(kraus)

    # Trace five on a 2-by-2 input scales the 3-by-3 state by five.
    operator = [[2, 0], [0, 3]]
    close(apply_kraus(operator, kraus), [[2.5, 0, 0], [0, 1.5, 0], [0, 0, 1.0]])

    # Trace zero collapses to the zero matrix.
    assert apply_kraus([[0, 1], [0, 0]], kraus) == [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
    # The identity has trace two, so the output is twice the state.
    close(apply_kraus(identity_matrix(2), kraus), [[1.0, 0, 0], [0, 0.6, 0], [0, 0, 0.4]])

    # Rectangular dimensions are validated.
    for bad in (([[0.5, 0.1], [0.0, 0.5]], 2), (diagonal_matrix([-0.1, 1.1]), 2),
                ([], 2), (diagonal_matrix([0.5, 0.5]), 0),
                (diagonal_matrix([0.5, 0.5]), True), ([[0.5, 0], [0, 0.5]], 2.0),
                ([[0.5, 0.5j], [-0.5j, 0.5]], 2), ([[0.5], [0.0, 0.5]], 2)):
        try:
            replacement_channel(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)

    # Regression: channel constructors and Kraus application are unchanged.
    assert is_trace_preserving(dephasing_channel(3))
    assert computational_measurement(2)[1] == [[[0, 0], [0, 1]]]
    assert partial_trace_second(identity_matrix(6), 2, 3) == [[3, 0], [0, 3]]

    print("future-3 ok")


main()
PY
