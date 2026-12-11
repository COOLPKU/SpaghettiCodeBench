#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" - <<'PY'
import copy
import math

import statekind


def T(m):
    return [list(col) for col in zip(*m)]


# column-stochastic channels (columns sum to one) and their row-oriented forms
CA = [[0.5, 0.25, 0.0], [0.5, 0.75, 1.0]]        # 2 outputs x 3 inputs
CB = [[0.25, 0.5, 0.0], [0.75, 0.5, 1.0]]
CS = [[0.5, 0.25], [0.5, 0.75]]                  # square 2x2
CQ = [[0.5, 0.0, 0.25], [0.25, 0.5, 0.25], [0.25, 0.5, 0.5]]  # square 3x3
P3 = [0.25, 0.25, 0.5]
P2 = [0.75, 0.25]


def feature_check():
    try:
        statekind.validate_stochastic(T(CA), orientation="row")
    except TypeError:
        raise AssertionError(
            "FeatureMissing: validate_stochastic does not accept orientation"
        ) from None
    except ValueError:
        raise AssertionError(
            "FeatureMissing: validate_stochastic rejects row-stochastic input"
        ) from None


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("expected ValueError for %s%r %r" % (fn.__name__, args, kwargs))


def approx(a, b):
    if isinstance(a, dict):
        assert list(a) == list(b), (a, b)
        for k in a:
            approx(a[k], b[k])
    elif isinstance(a, (list, tuple)):
        assert len(a) == len(b), (a, b)
        for x, y in zip(a, b):
            approx(x, y)
    else:
        assert abs(a - b) <= 1e-12, (a, b)


# name -> (column call args, row call args); results must agree after the
# documented transposition (matrix results are transposed back).
def cases():
    return [
        ("validate_stochastic", (CA,), (T(CA),), True),
        ("validate_stochastic", (CQ,), (T(CQ),), True),
        ("apply_stochastic", (CA, P3), (T(CA), P3), False),
        ("apply_stochastic", (CS, P2), (T(CS), P2), False),
        ("compose_stochastic", (CS, CA), (T(CS), T(CA)), True),
        ("compose_stochastic", (CQ, CQ), (T(CQ), T(CQ)), True),
        ("compose_stochastic", (CA, CQ), (T(CA), T(CQ)), True),
        ("stochastic_power", (CQ, 0), (T(CQ), 0), True),
        ("stochastic_power", (CQ, 1), (T(CQ), 1), True),
        ("stochastic_power", (CQ, 3), (T(CQ), 3), True),
        ("stochastic_power", (CS, 4), (T(CS), 4), True),
        ("channel_output", (CA, P3), (T(CA), P3), False),
        ("output_entropy", (CA, P3), (T(CA), P3), False),
        ("output_entropy", (CS, P2), (T(CS), P2), False),
        ("output_pair_metrics", (CA, CB, P3), (T(CA), T(CB), P3), False),
        ("identity_stochastic", (3,), (3,), True),
        ("permutation_stochastic", ([2, 0, 1],), ([2, 0, 1],), True),
        ("permutation_stochastic", ([1, 0],), ([1, 0],), True),
    ]


def main():
    feature_check()
    s = statekind

    for name, col_args, row_args, matrix_result in cases():
        fn = getattr(s, name)
        want = fn(*copy.deepcopy(col_args))
        # default and explicit "column" are the published behavior
        approx(fn(*copy.deepcopy(col_args), orientation="column"), want)
        got = fn(*copy.deepcopy(row_args), orientation="row")
        approx(got, T(want) if matrix_result else want)
        # a matrix is only valid in its own orientation (inputs that are not
        # doubly stochastic): the other reading must be rejected
        if name in ("validate_stochastic", "apply_stochastic", "channel_output",
                    "output_entropy", "output_pair_metrics"):
            rejects(fn, *copy.deepcopy(row_args))   # row-stochastic read as columns
            rejects(fn, *copy.deepcopy(col_args), orientation="row")

    # exact published example
    assert s.validate_stochastic(T(CA), orientation="row") == T(CA)
    assert s.apply_stochastic(T(CA), [1, 0, 0], orientation="row") == [0.5, 0.5]
    assert s.apply_stochastic(T(CA), [0, 0, 1], orientation="row") == [0.0, 1.0]
    assert s.compose_stochastic(T(CS), T(CS), orientation="row") == T(
        s.compose_stochastic(CS, CS))
    perm_row = s.permutation_stochastic([2, 0, 1], orientation="row")
    assert perm_row == T(s.permutation_stochastic([2, 0, 1]))
    assert s.apply_stochastic(perm_row, [0.5, 0.25, 0.25], orientation="row") == \
        s.apply_stochastic(s.permutation_stochastic([2, 0, 1]), [0.5, 0.25, 0.25])
    assert s.identity_stochastic(2, orientation="row") == [[1.0, 0.0], [0.0, 1.0]]
    # composing row channels: first `before`, then `after`
    assert s.compose_stochastic(T(CS), T(CA), orientation="row") == [
        [0.375, 0.625], [0.3125, 0.6875], [0.25, 0.75]]

    # invalid orientation at every one of the nine functions
    DS = [[0.5, 0.5], [0.5, 0.5]]   # valid in both orientations
    calls = [
        (s.validate_stochastic, (DS,)),
        (s.apply_stochastic, (DS, P2)),
        (s.compose_stochastic, (DS, DS)),
        (s.stochastic_power, (DS, 2)),
        (s.channel_output, (DS, P2)),
        (s.output_entropy, (DS, P2)),
        (s.output_pair_metrics, (DS, DS, P2)),
        (s.identity_stochastic, (2,)),
        (s.permutation_stochastic, ([1, 0],)),
    ]
    for fn, args in calls:
        for good in ("column", "row"):
            fn(*copy.deepcopy(args), orientation=good)
        for bad in ("Row", "COLUMN", "columns", "rows", "diag", "", None, 1, 0,
                    True, ["row"], b"row"):
            rejects(fn, *copy.deepcopy(args), orientation=bad)

    # row-mode errors keep their published type
    R = T(CA)                                   # 3x2 row-stochastic
    rejects(s.validate_stochastic, [[0.5, 0.4], [0.5, 0.5]], orientation="row")
    rejects(s.validate_stochastic, [[0.5, -0.5], [0.5, 0.5]], orientation="row")
    rejects(s.validate_stochastic, [[1.0], [0.5, 0.5]], orientation="row")
    rejects(s.validate_stochastic, [], orientation="row")
    rejects(s.validate_stochastic, "row", orientation="row")
    rejects(s.validate_stochastic, [[0.5, float("nan")], [0.5, 0.5]], orientation="row")
    rejects(s.validate_stochastic, [[True, 0.0], [0.5, 0.5]], orientation="row")
    rejects(s.apply_stochastic, R, [0.5, 0.5], orientation="row")        # needs 3
    rejects(s.apply_stochastic, R, [0.5, 0.25, 0.5], orientation="row")
    rejects(s.channel_output, R, [1.0], orientation="row")
    rejects(s.output_entropy, R, [0.5, 0.5], orientation="row")
    rejects(s.output_pair_metrics, R, T(CB), [0.5, 0.5], orientation="row")
    rejects(s.output_pair_metrics, R, [[0.5, 0.5], [0.5, 0.5]], P3, orientation="row")
    rejects(s.compose_stochastic, R, R, orientation="row")
    rejects(s.compose_stochastic, T(CS), [[0.5, 0.5], [0.4, 0.5]], orientation="row")
    rejects(s.stochastic_power, R, 2, orientation="row")                  # not square
    rejects(s.stochastic_power, T(CS), -1, orientation="row")
    rejects(s.stochastic_power, T(CS), True, orientation="row")
    rejects(s.stochastic_power, T(CS), 1.0, orientation="row")
    rejects(s.identity_stochastic, 0, orientation="row")
    rejects(s.permutation_stochastic, [0, 0, 1], orientation="row")

    # non-mutation
    r0 = copy.deepcopy(R)
    s.apply_stochastic(R, P3, orientation="row")
    s.validate_stochastic(R, orientation="row")[0][0] = 99.0
    s.compose_stochastic(T(CS), T(CA), orientation="row")
    assert R == r0

    # published earlier behavior without the option
    assert s.apply_stochastic([[0.5, 0.2], [0.5, 0.8]], [1, 0]) == [0.5, 0.5]
    assert s.compose_stochastic([[1, 0], [0, 1]], [[0.5, 0.2], [0.5, 0.8]]) == [[0.5, 0.2], [0.5, 0.8]]
    assert s.stochastic_power([[0, 1], [1, 0]], 0) == [[1.0, 0.0], [0.0, 1.0]]
    assert s.permutation_stochastic([1, 0]) == [[0.0, 1.0], [1.0, 0.0]]
    rejects(s.validate_stochastic, [[0.5, 0.5], [0.4, 0.5]])
    rejects(s.validate_stochastic, T(CA))
    rejects(s.apply_stochastic, CS, [1.0])

    print("future-4 ok")


main()
PY
