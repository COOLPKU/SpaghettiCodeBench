#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" - <<'PY'
import copy
import math

import statekind


def feature_check():
    try:
        statekind.validate_distribution([1.0], sum_tol=1e-6)
    except TypeError:
        raise AssertionError(
            "FeatureMissing: statekind functions do not accept sum_tol"
        ) from None


def approx(a, b, tol=1e-6):
    if isinstance(a, dict) or isinstance(b, dict):
        assert isinstance(a, dict) and isinstance(b, dict), (a, b)
        assert list(a) == list(b), (list(a), list(b))
        for k in a:
            approx(a[k], b[k], tol)
    elif isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        assert len(a) == len(b), (a, b)
        for x, y in zip(a, b):
            approx(x, y, tol)
    elif isinstance(a, bool) or isinstance(b, bool):
        assert a is b, (a, b)
    elif isinstance(a, int) and isinstance(b, int):
        assert a == b, (a, b)
    else:
        assert abs(a - b) <= tol, (a, b)


def exact(a, b):
    assert a == b, (a, b)


P = [0.1, 0.2, 0.7]
Q = [0.3, 0.3, 0.4]
P2 = [0.4, 0.6]
A = [0.6, 0.8j, 0.0]
B = [0.0, 0.6, 0.8j]
C = [[0.5, 0.2, 0.0], [0.5, 0.8, 1.0]]      # 2x3 column-stochastic
D3 = [[0.1, 0.4, 0.25], [0.9, 0.6, 0.75]]   # 2x3 column-stochastic
S = [[0.9, 0.2], [0.1, 0.8]]                # 2x2 column-stochastic


def make(eps):
    """Argument factory; eps pushes every normalization sum above one."""
    def d(v):
        return [x * (1 + eps) for x in v]

    def z(v):
        return [x * (1 + eps / 2) for x in v]

    def m(v):
        return [[x * (1 + eps) for x in row] for row in v]

    # name -> (args, kwargs); every existing function that validates a
    # probability vector, an amplitude vector or a stochastic matrix.
    return {
        "validate_distribution": ((d(P),), {}),
        "distribution_overlap": ((d(P), d(Q)), {}),
        "classical_fidelity": ((d(P), d(Q)), {}),
        "total_variation": ((d(P), d(Q)), {}),
        "euclidean_distance": ((d(P), d(Q)), {}),
        "purity": ((d(P),), {}),
        "shannon_entropy": ((d(P),), {}),
        "renyi_entropy": ((d(P), 2), {}),
        "support_size": ((d(P), 0.15), {}),
        "maximum_probability": ((d(P),), {}),
        "min_entropy": ((d(P),), {}),
        "validate_amplitudes": ((z(A),), {}),
        "pure_overlap": ((z(A), z(B)), {}),
        "pure_fidelity": ((z(A), z(B)), {}),
        "pure_trace_distance": ((z(A), z(B)), {}),
        "phase_equivalent": ((z(A), z([1j * x for x in A]), 1e-6), {}),
        "validate_diagonal_state": ((d(P),), {}),
        "diagonal_overlap": ((d(P), d(Q)), {}),
        "diagonal_fidelity": ((d(P), d(Q)), {}),
        "diagonal_trace_distance": ((d(P), d(Q)), {}),
        "diagonal_euclidean_distance": ((d(P), d(Q)), {}),
        "diagonal_purity": ((d(P),), {}),
        "diagonal_entropy": ((d(P),), {}),
        "diagonal_renyi_entropy": ((d(P), 0.5), {}),
        "dephase_amplitudes": ((z(A),), {}),
        "measurement_probabilities": ((z(B),), {}),
        "relative_entropy": ((d(P), d(Q)), {}),
        "validate_stochastic": ((m(C),), {}),
        "apply_stochastic": ((m(C), d(P)), {}),
        "compose_stochastic": ((m(S), m(C)), {}),
        "mix_distributions": (([d(P), d(Q)], d([0.25, 0.75])), {}),
        "stochastic_power": ((m(S), 3), {}),
        "channel_output": ((m(D3), d(Q)), {}),
        "output_entropy": ((m(C), d(P)), {}),
        "output_pair_metrics": ((m(C), m(D3), d(P)), {}),
        "distribution_report": ((d(P), d(Q)), {}),
        "pairwise_report": (([d(P), d(Q), d([0.5, 0.25, 0.25])],), {}),
        "weighted_pairwise_report": (([d(P), d(Q), d([0.5, 0.25, 0.25])],
                                      d([0.5, 0.25, 0.25])), {}),
    }


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(
        "expected ValueError for %s%r %r" % (fn.__name__, args, kwargs))


def main():
    feature_check()
    strict, loose, gross = make(0.0), make(3e-9), make(1e-3)
    assert list(strict) == list(loose) == list(gross)

    for name in strict:
        fn = getattr(statekind, name)
        s_args, s_kw = strict[name]
        l_args, l_kw = loose[name]
        g_args, g_kw = gross[name]

        # strict inputs: an explicit tolerance does not change any result
        base = fn(*copy.deepcopy(s_args), **s_kw)
        exact(fn(*copy.deepcopy(s_args), sum_tol=1e-12, **s_kw), base)
        exact(fn(*copy.deepcopy(s_args), sum_tol=1e-6, **s_kw), base)

        # published default: sums off by 3e-9 are still rejected
        rejects(fn, *copy.deepcopy(l_args), **l_kw)
        rejects(fn, *copy.deepcopy(l_args), sum_tol=1e-12, **l_kw)

        # relaxed tolerance accepts them, on every call site and for every
        # intermediate normalization check made while computing the result
        before = copy.deepcopy(l_args)
        got = fn(*l_args, sum_tol=1e-6, **l_kw)
        assert l_args == before, "%s mutated its arguments" % name
        approx(got, base)

        # ... but not arbitrarily far from one
        rejects(fn, *copy.deepcopy(g_args), sum_tol=1e-6, **g_kw)

        # sum_tol must be a finite nonnegative real number
        for bad in (-1e-9, float("nan"), float("inf"), True, "1e-6", None):
            rejects(fn, *copy.deepcopy(s_args), sum_tol=bad, **s_kw)

    # values are validated, not renormalized
    lp = [x * (1 + 3e-9) for x in P]
    assert statekind.validate_distribution(lp, sum_tol=1e-6) == lp
    assert statekind.validate_diagonal_state(lp, sum_tol=1e-6) == lp
    lm = [[x * (1 + 3e-9) for x in row] for row in C]
    assert statekind.validate_stochastic(lm, sum_tol=1e-6) == lm
    assert statekind.validate_distribution([0.5, 0.5], sum_tol=0) == [0.5, 0.5]
    la = [x * (1 + 1.5e-9) for x in A]
    assert statekind.validate_amplitudes(la, sum_tol=1e-6) == [complex(x) for x in la]

    # the tolerance is per call: nothing leaks into later default calls
    statekind.distribution_overlap(lp, lp, sum_tol=1e-6)
    rejects(statekind.distribution_overlap, lp, lp)
    rejects(statekind.validate_stochastic, lm)

    # published earlier errors are unchanged when sum_tol is supplied
    t = 1e-6
    rejects(statekind.distribution_overlap, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.classical_fidelity, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.total_variation, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.euclidean_distance, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.relative_entropy, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.diagonal_overlap, [1.0], [0.5, 0.5], sum_tol=t)
    rejects(statekind.pure_overlap, [1], [0.6, 0.8], sum_tol=t)
    rejects(statekind.apply_stochastic, S, [1.0], sum_tol=t)
    rejects(statekind.compose_stochastic, C, C, sum_tol=t)
    rejects(statekind.stochastic_power, C, 2, sum_tol=t)
    rejects(statekind.stochastic_power, S, -1, sum_tol=t)
    rejects(statekind.mix_distributions, [P2, P2], [1.0], sum_tol=t)
    rejects(statekind.weighted_pairwise_report, [P2, P2], [1.0], sum_tol=t)
    rejects(statekind.pairwise_report, [P2, [1.0]], sum_tol=t)
    rejects(statekind.pairwise_report, [], sum_tol=t)
    rejects(statekind.validate_distribution, [], sum_tol=t)
    rejects(statekind.validate_distribution, [0.5, float("nan")], sum_tol=t)
    rejects(statekind.validate_distribution, [True, 0.0], sum_tol=t)
    rejects(statekind.validate_distribution, "0.5", sum_tol=t)
    rejects(statekind.validate_stochastic, [[0.5, 0.5], [0.5]], sum_tol=t)
    rejects(statekind.renyi_entropy, P, 0, sum_tol=t)
    rejects(statekind.support_size, P, -1, sum_tol=t)
    rejects(statekind.phase_equivalent, A, B, -1, sum_tol=t)

    # published earlier behavior at default tolerance
    assert statekind.distribution_overlap([1, 0], [0.25, 0.75]) == 0.25
    assert statekind.total_variation([1, 0], [0.25, 0.75]) == 0.75
    assert statekind.normalize_weights([2, 6]) == [0.25, 0.75]
    assert statekind.identity_stochastic(2) == [[1.0, 0.0], [0.0, 1.0]]
    assert statekind.permutation_stochastic([1, 0]) == [[0.0, 1.0], [1.0, 0.0]]
    report = statekind.distribution_report([1, 0], [0.5, 0.5])
    assert list(report) == ["overlap", "fidelity", "total_variation", "euclidean",
                            "purity_a", "purity_b", "entropy_a", "entropy_b"]
    rows = statekind.weighted_pairwise_report([[1, 0], [0, 1]], [0.25, 0.75])
    assert len(rows) == 1 and rows[0][:3] == (0, 1, 0.1875)

    print("future-1 ok")


main()
PY
