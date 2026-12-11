#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" - <<'PY'
import copy
import math

import statekind

NAN, INF = float("nan"), float("inf")
CODES = {"sequence", "entries", "normalization", "dimension", "parameter"}

P = [0.25, 0.75]
Q = [0.5, 0.5]
A = [0.6, 0.8]
B = [0.8, 0.6]
S = [[0.5, 0.25], [0.5, 0.75]]                 # 2x2 column-stochastic
CA = [[0.5, 0.25, 0.0], [0.5, 0.75, 1.0]]      # 2x3 column-stochastic
P3 = [0.25, 0.25, 0.5]

# single-fault bad vectors by expected code
BAD_VECTORS = {
    "sequence": ["0.5", b"ab", 5],
    "entries": [[], [True, 0.0], [NAN, 1.0], [INF, 0.0], [-0.5, 1.5],
                [0.5, "a"], [0.5, 0.5j], [None, 1.0]],
    "normalization": [[0.2, 0.2], [0.5, 0.6]],
}
BAD_AMPLITUDES = {
    "sequence": ["ab", b"ab", 5],
    "entries": [[], ["a"], [NAN], [complex(INF, 0)], [None]],
    "normalization": [[0.5, 0.5], [1, 1]],
}
BAD_MATRICES = {
    "sequence": ["ab", b"ab", 7, ["ab"], [5]],
    "entries": [[], [[]], [[-0.5, 0.5], [1.5, 0.5]], [[True, 0.0], [0.0, 1.0]],
                [[0.5, "a"], [0.5, 0.5]], [[NAN, 1.0], [1.0, 0.0]],
                [[0.5, 0.5j], [0.5, 0.5]]],
    "dimension": [[[1.0], [0.5, 0.5]], [[1.0, 0.0], [1.0]]],
    "normalization": [[[0.5, 0.5], [0.4, 0.5]], [[0.5, 0.5], [0.5, 0.6]]],
}
BAD_SCALARS = [0, -1, NAN, INF, True, "2"]

CASES = []   # (label, callable, args, expected code)


def case(fn, args, code):
    CASES.append((fn, tuple(args), code))


def vector_cases(name, make):
    """make(bad_vector) -> args; bad vector in the position it builds."""
    fn = getattr(statekind, name)
    for code, bads in BAD_VECTORS.items():
        for bad in bads:
            case(fn, make(bad), code)


def amplitude_cases(name, make):
    fn = getattr(statekind, name)
    for code, bads in BAD_AMPLITUDES.items():
        for bad in bads:
            case(fn, make(bad), code)


def matrix_cases(name, make):
    fn = getattr(statekind, name)
    for code, bads in BAD_MATRICES.items():
        for bad in bads:
            case(fn, make(bad), code)


# ---- single-vector functions ----
for name in ("validate_distribution", "purity", "shannon_entropy",
             "maximum_probability", "min_entropy", "validate_diagonal_state",
             "diagonal_purity", "diagonal_entropy"):
    vector_cases(name, lambda v: (v,))
vector_cases("renyi_entropy", lambda v: (v, 2))
vector_cases("diagonal_renyi_entropy", lambda v: (v, 2))
vector_cases("support_size", lambda v: (v,))
for alpha in BAD_SCALARS:
    case(statekind.renyi_entropy, (P, alpha), "parameter")
    case(statekind.diagonal_renyi_entropy, (P, alpha), "parameter")
for tol in (-1, NAN, INF, True, "0"):
    case(statekind.support_size, (P, tol), "parameter")

# ---- weights ----
# normalize_weights (zero total is a normalization failure)
for code, bads in {"sequence": ["ab", 5], "entries": [[], [-1, 2], [True, 1], [NAN, 1]]}.items():
    for bad in bads:
        case(statekind.normalize_weights, (bad,), code)
case(statekind.normalize_weights, ([0, 0],), "normalization")
case(statekind.normalize_weights, ([0.0],), "normalization")

# ---- two-vector functions: bad first, bad second, dimension ----
for name in ("distribution_overlap", "classical_fidelity", "total_variation",
             "euclidean_distance", "relative_entropy", "diagonal_overlap",
             "diagonal_fidelity", "diagonal_trace_distance",
             "diagonal_euclidean_distance", "distribution_report"):
    vector_cases(name, lambda v: (v, Q))
    vector_cases(name, lambda v: (P, v))
    case(getattr(statekind, name), ([1.0], Q), "dimension")
    case(getattr(statekind, name), (P, [0.2, 0.3, 0.5]), "dimension")

# ---- amplitudes ----
for name in ("validate_amplitudes", "dephase_amplitudes", "measurement_probabilities"):
    amplitude_cases(name, lambda v: (v,))
for name in ("pure_overlap", "pure_fidelity", "pure_trace_distance", "phase_equivalent"):
    amplitude_cases(name, lambda v: (v, B))
    amplitude_cases(name, lambda v: (A, v))
    case(getattr(statekind, name), ([1], A), "dimension")
    case(getattr(statekind, name), (A, [1]), "dimension")
for tol in (-1, NAN, INF, True, "0"):
    case(statekind.phase_equivalent, (A, B, tol), "parameter")

# ---- stochastic matrices and channels ----
matrix_cases("validate_stochastic", lambda m: (m,))
matrix_cases("apply_stochastic", lambda m: (m, P))
matrix_cases("channel_output", lambda m: (m, P))
matrix_cases("output_entropy", lambda m: (m, P))
matrix_cases("compose_stochastic", lambda m: (m, S))
matrix_cases("compose_stochastic", lambda m: (S, m))
matrix_cases("stochastic_power", lambda m: (m, 2))
matrix_cases("output_pair_metrics", lambda m: (m, S, P))
matrix_cases("output_pair_metrics", lambda m: (S, m, P))
for name in ("apply_stochastic", "channel_output", "output_entropy"):
    vector_cases(name, lambda v, n=name: (S, v))
    case(getattr(statekind, name), (S, [1.0]), "dimension")
    case(getattr(statekind, name), (CA, Q), "dimension")
    case(getattr(statekind, name), (S, P3), "dimension")
vector_cases("output_pair_metrics", lambda v: (S, S, v))
case(statekind.output_pair_metrics, (S, S, [1.0]), "dimension")
case(statekind.output_pair_metrics, (CA, S, P), "dimension")
case(statekind.output_pair_metrics, (S, CA, P), "dimension")
case(statekind.compose_stochastic, (CA, CA), "dimension")
case(statekind.stochastic_power, (CA, 2), "dimension")
for exp in (-1, 1.5, True, "2", None):
    case(statekind.stochastic_power, (S, exp), "parameter")
for size in (0, -1, True, 2.0, "2", None):
    case(statekind.identity_stochastic, (size,), "parameter")
for code, bads in {"sequence": ["ab", b"ab", 5],
                   "parameter": [[], [0, 0, 1], [1, 2], [True, 0], [0.0, 1.0], [-1, 0], [0, "1"]]}.items():
    for bad in bads:
        case(statekind.permutation_stochastic, (bad,), code)

# ---- ensembles ----
for name in ("mix_distributions", "weighted_pairwise_report"):
    fn = getattr(statekind, name)
    for code, bads in BAD_VECTORS.items():
        for bad in bads:
            case(fn, ([P, bad], Q), code)       # bad ensemble member
            case(fn, ([P, Q], bad), code)       # bad weights vector
    case(fn, ([P, [1.0]], Q), "dimension")      # members of unequal length
    case(fn, ([P, Q], [1.0]), "dimension")      # too few weights
    case(fn, ([P, Q], [0.5, 0.25, 0.25]), "dimension")   # too many weights
for code, bads in BAD_VECTORS.items():
    for bad in bads:
        case(statekind.pairwise_report, ([P, bad],), code)
case(statekind.pairwise_report, ([],), "entries")
case(statekind.pairwise_report, ([P, [1.0]],), "dimension")
case(statekind.pairwise_report, ([P, Q, [1.0, 0.0, 0.0]],), "dimension")


def main():
    # feature check: the class exists and is a ValueError
    cls = getattr(statekind, "StateKindError", None)
    if cls is None:
        raise AssertionError("FeatureMissing: statekind.StateKindError is not implemented")
    assert isinstance(cls, type) and issubclass(cls, ValueError)

    failures = []
    seen = set()
    for fn, args, expected in CASES:
        assert expected in CODES
        seen.add(fn.__name__)
        snapshot = copy.deepcopy(args)
        try:
            fn(*args)
        except cls as error:
            assert isinstance(error, ValueError)
            code = getattr(error, "code", None)
            if code != expected:
                failures.append("%s%r: code %r, expected %r" % (fn.__name__, snapshot, code, expected))
        except ValueError as error:
            failures.append("%s%r: plain %s, expected StateKindError(%r)"
                            % (fn.__name__, snapshot, type(error).__name__, expected))
        else:
            failures.append("%s%r: no error raised" % (fn.__name__, snapshot))
        assert repr(snapshot) == repr(args), "%s mutated its arguments" % fn.__name__
    assert not failures, "\n".join(failures[:25])

    # every public function that validates arguments is exercised
    public = {
        "validate_distribution", "normalize_weights", "distribution_overlap",
        "classical_fidelity", "total_variation", "euclidean_distance", "purity",
        "shannon_entropy", "renyi_entropy", "support_size", "maximum_probability",
        "min_entropy", "validate_amplitudes", "pure_overlap", "pure_fidelity",
        "pure_trace_distance", "phase_equivalent", "validate_diagonal_state",
        "diagonal_overlap", "diagonal_fidelity", "diagonal_trace_distance",
        "diagonal_euclidean_distance", "diagonal_purity", "diagonal_entropy",
        "diagonal_renyi_entropy", "dephase_amplitudes", "measurement_probabilities",
        "relative_entropy", "validate_stochastic", "apply_stochastic",
        "compose_stochastic", "identity_stochastic", "permutation_stochastic",
        "mix_distributions", "stochastic_power", "channel_output",
        "output_entropy", "output_pair_metrics", "distribution_report",
        "pairwise_report", "weighted_pairwise_report",
    }
    assert public <= seen, sorted(public - seen)

    # valid calls and published results unchanged
    s = statekind
    assert s.validate_distribution([0.25, 0.75]) == [0.25, 0.75]
    assert s.normalize_weights([2, 6]) == [0.25, 0.75]
    assert s.distribution_overlap([1, 0], [0.25, 0.75]) == 0.25
    assert s.total_variation([1, 0], [0.25, 0.75]) == 0.75
    assert s.support_size([0.01, 0.99], tol=0.01) == 1
    assert s.validate_stochastic(S) == S
    assert s.apply_stochastic(S, [1, 0]) == [0.5, 0.5]
    assert s.compose_stochastic([[1, 0], [0, 1]], S) == S
    assert s.stochastic_power([[0, 1], [1, 0]], 0) == [[1.0, 0.0], [0.0, 1.0]]
    assert s.identity_stochastic(2) == [[1.0, 0.0], [0.0, 1.0]]
    assert s.permutation_stochastic([1, 0]) == [[0.0, 1.0], [1.0, 0.0]]
    assert s.mix_distributions([[1, 0], [0, 1]], [0.25, 0.75]) == [0.25, 0.75]
    assert abs(s.pure_overlap(A, B) - 0.96) < 1e-12
    assert s.phase_equivalent([1, 0], [1j, 0]) is True
    report = s.distribution_report([1, 0], [0.5, 0.5])
    assert list(report) == ["overlap", "fidelity", "total_variation", "euclidean",
                            "purity_a", "purity_b", "entropy_a", "entropy_b"]
    rows = s.weighted_pairwise_report([[1, 0], [0, 1]], [0.25, 0.75])
    assert len(rows) == 1 and rows[0][:3] == (0, 1, 0.1875)
    assert s.relative_entropy([1, 0], [0.5, 0.5]) == 1.0
    assert s.relative_entropy([0.5, 0.5], [1, 0]) == math.inf

    print("future-5 ok (%d single-fault cases)" % len(CASES))


main()
PY
