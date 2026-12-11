#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the package is channelkit.
"${PYTHON:-python3}" - <<'PY'
import copy

import channelkit

I2 = [[1, 0], [0, 1]]
X = [[0, 1], [1, 0]]
Z0 = [[0, 0], [0, 0]]
E00 = [[1, 0], [0, 0]]
E11 = [[0, 0], [0, 1]]
OTHER = [X]  # a trace-preserving partner family for two-family functions
FLAG = "check_trace_preserving"

# Trace-preserving 2-by-2 families (completeness equal to the identity within 1e-10).
TP = {
    "dephasing": [E00, E11],
    "amplitude damping": [[[1, 0], [0, 0.8]], [[0, 0.6], [0, 0]]],
    "unitary": [X],
    "within tolerance": [[[1, 0], [0, 1 + 1e-12]]],
}
# Valid-shape families that are not trace preserving.
NOT_TP = {
    "projector": [E00],
    "scaled": [[[2, 0], [0, 2]]],
    "half": [[[0.5, 0], [0, 0.5]], [[0.5, 0], [0, -0.5]]],
    "beyond tolerance": [[[1, 0], [0, 1 + 1e-8]]],
}
# Malformed families keep raising ValueError.
MALFORMED = {"empty": [], "mixed shape": [I2, [[1]]], "ragged operator": [[[1, 0], [0]]]}

# (label, function, builder taking the family under test, expected for the dephasing family)
ENTRIES = [
    ("apply_kraus", "apply_kraus", lambda f: ([[1, 2j], [3, 4]], f), [[1, 0], [0, 4]]),
    ("kraus_to_choi", "kraus_to_choi", lambda f: (f,),
     [[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1]]),
    ("adjoint_kraus", "adjoint_kraus", lambda f: (f,), [E00, E11]),
    ("action_on_basis", "action_on_basis", lambda f: (f, 2), [[E00, Z0], [Z0, E11]]),
    ("channel_power", "channel_power", lambda f: (f, 2), [E00, Z0, Z0, E11]),
    ("compose_kraus first", "compose_kraus", lambda f: (f, OTHER), [[[0, 1], [0, 0]], [[0, 0], [1, 0]]]),
    ("compose_kraus second", "compose_kraus", lambda f: (OTHER, f), [[[0, 0], [1, 0]], [[0, 1], [0, 0]]]),
    ("tensor_kraus first", "tensor_kraus", lambda f: (f, OTHER),
     [[[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]],
      [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]]),
    ("tensor_kraus second", "tensor_kraus", lambda f: (OTHER, f),
     [[[0, 0, 1, 0], [0, 0, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]],
      [[0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 0, 0], [0, 1, 0, 0]]]),
]


def scribble(value):
    for index in range(len(value)):
        if isinstance(value[index], list):
            scribble(value[index])
        else:
            value[index] = "x"


def expect_value_error(fn, args, kwargs, note):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(note)


def main():
    for label, name, build, expected in ENTRIES:
        fn = getattr(channelkit, name)
        on = {FLAG: True}
        off = {FLAG: False}

        # Published behavior on the dephasing family, with and without the option.
        args = build(TP["dephasing"])
        assert fn(*args) == expected, (label, "default")
        assert fn(*args, **off) == expected, (label, "explicit False")
        assert fn(*args, **on) == expected, (label, "True on trace-preserving family")

        # Every trace-preserving family gives the same result with the option on.
        for family_label, family in TP.items():
            args = build(family)
            assert fn(*args, **on) == fn(*args), (label, family_label)
            assert fn(*args, **off) == fn(*args), (label, family_label)

        # A family that is not trace preserving is only rejected when asked.
        for family_label, family in NOT_TP.items():
            args = build(family)
            default = fn(*args)
            assert fn(*args, **off) == default, (label, family_label, "False must not check")
            expect_value_error(fn, args, on, (label, family_label, "non trace-preserving accepted"))

        # Malformed families are ValueError with and without the option.
        for family_label, family in MALFORMED.items():
            args = build(family)
            expect_value_error(fn, args, off, (label, family_label, "default"))
            expect_value_error(fn, args, on, (label, family_label, "True"))

        # The option must be exactly True or False.
        for bad in (1, 0, None, "yes", 1.0, [], ()):
            expect_value_error(fn, build(TP["dephasing"]), {FLAG: bad}, (label, bad, "non-bool option"))
            expect_value_error(fn, build(NOT_TP["projector"]), {FLAG: bad}, (label, bad, "non-bool option"))

        # Arguments are never mutated; results are fresh nested lists.
        args = build(TP["amplitude damping"])
        snapshot = copy.deepcopy(args)
        result = fn(*args, **on)
        assert args == snapshot, (label, "mutated arguments")
        scribble(result)
        assert args == snapshot, (label, "result aliases an argument")

    # Two-family functions check both families, not only the first.
    for name in ("compose_kraus", "tensor_kraus"):
        fn = getattr(channelkit, name)
        assert fn(TP["dephasing"], TP["unitary"], **{FLAG: True}) == fn(TP["dephasing"], TP["unitary"])
        for bad in NOT_TP.values():
            expect_value_error(fn, (TP["dephasing"], bad), {FLAG: True}, (name, "second family"))
            expect_value_error(fn, (bad, TP["dephasing"]), {FLAG: True}, (name, "first family"))
            expect_value_error(fn, (bad, bad), {FLAG: True}, (name, "both families"))
            assert fn(bad, TP["dephasing"], **{FLAG: False}) == fn(bad, TP["dephasing"])

    # Rectangular trace-preserving and non-preserving families (2 -> 1 dimension).
    coarse = [[[1, 0]], [[0, 1]]]
    lossy = [[[1, 0]]]
    assert channelkit.kraus_to_choi(coarse, **{FLAG: True}) == channelkit.kraus_to_choi(coarse)
    assert channelkit.adjoint_kraus(coarse, **{FLAG: True}) == [[[1], [0]], [[0], [1]]]
    assert channelkit.compose_kraus(coarse, [I2], **{FLAG: True}) == coarse
    assert channelkit.tensor_kraus(coarse, [X], **{FLAG: True}) == channelkit.tensor_kraus(coarse, [X])
    for fn, args in ((channelkit.kraus_to_choi, (lossy,)), (channelkit.adjoint_kraus, (lossy,)),
                     (channelkit.compose_kraus, (lossy, [I2])), (channelkit.tensor_kraus, (lossy, [X]))):
        assert fn(*args)  # allowed by default
        expect_value_error(fn, args, {FLAG: True}, (fn.__name__, "lossy rectangular family"))

    # channel_power checks the family even when the exponent is zero.
    power = channelkit.channel_power
    assert power(TP["dephasing"], 0, **{FLAG: True}) == [I2]
    assert power(NOT_TP["projector"], 0) == [I2]
    expect_value_error(power, (NOT_TP["projector"], 0), {FLAG: True}, "exponent zero skipped the check")
    for bad_exponent in (-1, True, 1.5):
        expect_value_error(power, (TP["dephasing"], bad_exponent), {FLAG: True}, ("exponent", bad_exponent))

    # Unrelated published behavior.
    assert channelkit.is_trace_preserving(channelkit.dephasing_channel(3))
    assert channelkit.apply_kraus(E00, [X]) == E11
    print("future-4 ok")


main()
PY
