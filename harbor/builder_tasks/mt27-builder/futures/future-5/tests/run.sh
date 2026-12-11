#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the package is channelkit.
"${PYTHON:-python3}" - <<'PY'
import copy

import channelkit


def unit(size, row, col):
    return [[int(i == row and j == col) for j in range(size)] for i in range(size)]


def shift(size):
    return [[int(j == (i + 1) % size) for j in range(size)] for i in range(size)]


E00, E01, E10, E11 = unit(2, 0, 0), unit(2, 0, 1), unit(2, 1, 0), unit(2, 1, 1)
Z0 = [[0, 0], [0, 0]]
X = [[0, 1], [1, 0]]

# (label, factory for a fresh instrument mapping, dimension of its operators' input space)
INSTRUMENTS = [
    ("computational_measurement(3)", lambda: channelkit.computational_measurement(3), 3),
    ("reversed keys", lambda: {1: [unit(2, 1, 1)], 0: [unit(2, 0, 0)]}, 2),
    ("string keys", lambda: {"b": [unit(2, 1, 1)], "a": [unit(2, 0, 0)]}, 2),
    ("multi-operator outcomes", lambda: {2: [E11], 0: [E00, E01], 1: [E10]}, 2),
    ("rectangular 2->1", lambda: {1: [[[0, 1]]], 0: [[[1, 0]]]}, 2),
]


def flat(mapping):
    """The explicit family an instrument stands for: outcomes in ascending key order."""
    return [copy.deepcopy(op) for key in sorted(mapping) for op in mapping[key]]


def state(size):
    return [[i * size + j + 1 for j in range(size)] for i in range(size)]


# Every operation that takes a Kraus family: (name, builder(family, input_dim) -> args)
ENTRIES = [
    ("apply_kraus", lambda f, n: (state(n), f)),
    ("kraus_dimensions", lambda f, n: (f,)),
    ("kraus_completeness", lambda f, n: (f,)),
    ("is_trace_preserving", lambda f, n: (f,)),
    ("require_trace_preserving", lambda f, n: (f,)),
    ("is_trace_nonincreasing", lambda f, n: (f,)),
    ("is_unital", lambda f, n: (f,)),
    ("kraus_to_choi", lambda f, n: (f,)),
    ("adjoint_kraus", lambda f, n: (f,)),
    ("compose_kraus", lambda f, n: (f, [shift(n)])),
    ("compose_kraus", lambda f, n: ([shift(n)], f)),
    ("tensor_kraus", lambda f, n: (f, [shift(n)])),
    ("tensor_kraus", lambda f, n: ([shift(n)], f)),
    ("action_on_basis", lambda f, n: (f, n)),
    ("validate_channel", lambda f, n: (f, n, n)),
    ("channel_power", lambda f, n: (f, 2)),
    ("channel_power", lambda f, n: (f, 0)),
]


def outcome(name, args):
    try:
        return ("ok", getattr(channelkit, name)(*args))
    except ValueError:
        return ("ValueError",)


def scribble(value):
    for index in range(len(value)):
        if isinstance(value[index], list):
            scribble(value[index])
        else:
            value[index] = "x"


def main():
    # An instrument mapping is the Kraus family of its outcomes in ascending key
    # order; every operation gives the same outcome (value or ValueError) as for
    # that explicit family, never mutates the mapping, and returns fresh lists.
    for label, make, n in INSTRUMENTS:
        for name, build in ENTRIES:
            mapping = make()
            snapshot = copy.deepcopy(mapping)
            got = outcome(name, build(mapping, n))
            want = outcome(name, build(flat(mapping), n))
            if name == "require_trace_preserving" and want[0] == "ok":
                assert got == ("ok", mapping), (label, name, "must return the argument unchanged")
            else:
                assert got == want, (label, name, got, want)
            assert mapping == snapshot, (label, name, "mutated the instrument")
            if name != "require_trace_preserving" and got[0] == "ok" and isinstance(got[1], list):
                result = getattr(channelkit, name)(*build(mapping, n))
                scribble(result)
                assert mapping == snapshot, (label, name, "result aliases the instrument")

    # Published values pinned independently of the explicit-family path.
    measure2 = channelkit.computational_measurement(2)
    measure3 = channelkit.computational_measurement(3)
    reversed_measure = {1: [E11], 0: [E00]}
    multi = {2: [E11], 0: [E00, E01], 1: [E10]}
    assert channelkit.apply_kraus([[1, 2], [3, 4]], measure2) == [[1, 0], [0, 4]]
    assert channelkit.kraus_dimensions(measure3) == (3, 3)
    assert channelkit.kraus_completeness(measure3) == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    assert channelkit.is_trace_preserving(measure3) is True
    assert channelkit.is_trace_preserving({0: [E00]}) is False
    assert channelkit.is_unital(measure3)
    assert channelkit.is_trace_nonincreasing({0: [E00]})
    assert not channelkit.is_trace_nonincreasing({0: [[[2, 0], [0, 1]]]})
    assert channelkit.require_trace_preserving(measure3) == measure3
    try:
        channelkit.require_trace_preserving({0: [E00]})
    except ValueError:
        pass
    else:
        raise AssertionError("non trace-preserving instrument accepted")
    assert channelkit.kraus_to_choi(measure2) == [[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1]]
    assert channelkit.adjoint_kraus(reversed_measure) == [E00, E11]
    assert channelkit.adjoint_kraus(multi) == [E00, E10, E01, E11]
    assert channelkit.compose_kraus(reversed_measure, [X]) == [[[0, 1], [0, 0]], [[0, 0], [1, 0]]]
    assert channelkit.compose_kraus([X], reversed_measure) == [[[0, 0], [1, 0]], [[0, 1], [0, 0]]]
    assert channelkit.compose_kraus(reversed_measure, measure2) == [E00, Z0, Z0, E11]
    assert channelkit.tensor_kraus([X], reversed_measure) == [
        [[0, 0, 1, 0], [0, 0, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]],
        [[0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 0, 0], [0, 1, 0, 0]],
    ]
    assert channelkit.action_on_basis(reversed_measure, 2) == [[E00, Z0], [Z0, E11]]
    assert channelkit.validate_channel(reversed_measure, 2, 2) == (2, 2)
    assert channelkit.channel_power(reversed_measure, 2) == [E00, Z0, Z0, E11]
    assert channelkit.channel_power(reversed_measure, 0) == [[[1, 0], [0, 1]]]
    for bad_dims in ((3, 3), (2, 3)):
        try:
            channelkit.validate_channel(reversed_measure, *bad_dims)
        except ValueError:
            pass
        else:
            raise AssertionError(bad_dims)

    # Invalid mappings: empty mapping, an empty outcome family (even next to
    # nonempty ones), mixed operator shapes and ragged operators.
    bad_mappings = [
        {},
        {0: []},
        {0: [E00], 1: []},
        {0: [E00], 1: [[[1]]]},
        {0: [[[1, 0], [0]]]},
        [],
    ]
    for bad in bad_mappings:
        for name, build in ENTRIES:
            try:
                getattr(channelkit, name)(*build(bad, 2))
            except ValueError:
                pass
            else:
                raise AssertionError((name, bad, "accepted"))
    print("future-5 ok")


main()
PY
