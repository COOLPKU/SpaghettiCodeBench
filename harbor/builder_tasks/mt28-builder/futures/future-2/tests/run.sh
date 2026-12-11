#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" - <<'PY'
import copy
import math

import statekind

VOCAB = ["overlap", "fidelity", "total_variation", "euclidean", "purity_a",
         "purity_b", "entropy_a", "entropy_b", "relative_entropy_ab",
         "relative_entropy_ba"]
DEFAULT_REPORT = VOCAB[:8]
DEFAULT_PAIR = VOCAB[:4]

X = [[1, 0], [0.5, 0.5], [0.25, 0.75]]
W = [0.5, 0.25, 0.25]
C = [[0.5, 0.2, 0.0], [0.5, 0.8, 1.0]]
D = [[0.1, 0.4, 0.25], [0.9, 0.6, 0.75]]
PIN = [0.2, 0.3, 0.5]


def feature_check():
    try:
        statekind.distribution_report([1, 0], [0.5, 0.5], metrics=["overlap"])
    except TypeError:
        raise AssertionError(
            "FeatureMissing: distribution_report does not accept metrics"
        ) from None


def oracle(name, a, b):
    s = statekind
    return {
        "overlap": lambda: s.distribution_overlap(a, b),
        "fidelity": lambda: s.classical_fidelity(a, b),
        "total_variation": lambda: s.total_variation(a, b),
        "euclidean": lambda: s.euclidean_distance(a, b),
        "purity_a": lambda: s.purity(a),
        "purity_b": lambda: s.purity(b),
        "entropy_a": lambda: s.shannon_entropy(a),
        "entropy_b": lambda: s.shannon_entropy(b),
        "relative_entropy_ab": lambda: s.relative_entropy(a, b),
        "relative_entropy_ba": lambda: s.relative_entropy(b, a),
    }[name]()


def same_value(got, want):
    if math.isinf(want):
        assert got == want, (got, want)
    else:
        assert abs(got - want) <= 1e-12, (got, want)


# Each entry point: name, default key list, call(metrics) -> list of
# (a, b, report) triples, where a, b are the compared distributions.
def distribution_entry(metrics):
    out = []
    for p, q in [([1, 0], [0.5, 0.5]), ([0.2, 0.8], [0.2, 0.8]),
                 ([0.25, 0.75], [1, 0])]:
        kw = {} if metrics is Ellipsis else {"metrics": metrics}
        out.append((p, q, statekind.distribution_report(p, q, **kw)))
    return out


def pairwise_entry(metrics):
    kw = {} if metrics is Ellipsis else {"metrics": metrics}
    rows = statekind.pairwise_report(copy.deepcopy(X), **kw)
    assert [r[:2] for r in rows] == [(0, 1), (0, 2), (1, 2)]
    assert all(len(r) == 3 for r in rows)
    return [(X[i], X[j], rep) for i, j, rep in rows]


def weighted_entry(metrics):
    kw = {} if metrics is Ellipsis else {"metrics": metrics}
    rows = statekind.weighted_pairwise_report(copy.deepcopy(X), list(W), **kw)
    assert [r[:2] for r in rows] == [(0, 1), (0, 2), (1, 2)]
    assert all(len(r) == 4 for r in rows)
    for i, j, weight, _ in rows:
        assert weight == W[i] * W[j], (i, j, weight)
    return [(X[i], X[j], rep) for i, j, _, rep in rows]


def output_entry(metrics):
    kw = {} if metrics is Ellipsis else {"metrics": metrics}
    rep = statekind.output_pair_metrics(copy.deepcopy(C), copy.deepcopy(D),
                                        list(PIN), **kw)
    a = statekind.apply_stochastic(C, PIN)
    b = statekind.apply_stochastic(D, PIN)
    return [(a, b, rep)]


ENTRIES = [
    ("distribution_report", DEFAULT_REPORT, distribution_entry),
    ("pairwise_report", DEFAULT_REPORT, pairwise_entry),
    ("weighted_pairwise_report", DEFAULT_REPORT, weighted_entry),
    ("output_pair_metrics", DEFAULT_PAIR, output_entry),
]


def check(entry, keys, metrics):
    for a, b, report in entry(metrics):
        assert isinstance(report, dict), report
        assert list(report) == list(keys), (list(report), list(keys))
        for k in keys:
            same_value(report[k], oracle(k, a, b))


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("expected ValueError for %s%r %r"
                         % (getattr(fn, "__name__", fn), args, kwargs))


def main():
    feature_check()

    for name, default, entry in ENTRIES:
        # published default behavior, with and without an explicit None
        check(entry, default, Ellipsis)
        check(entry, default, None)

        # every vocabulary name on its own
        for key in VOCAB:
            check(entry, [key], [key])
            check(entry, [key], (key,))

        # full vocabulary, forward and reverse, list and tuple
        check(entry, VOCAB, list(VOCAB))
        check(entry, VOCAB[::-1], tuple(VOCAB[::-1]))
        # subsets and permutations
        check(entry, ["entropy_b", "overlap"], ["entropy_b", "overlap"])
        check(entry, ["relative_entropy_ba", "purity_a", "fidelity"],
              ["relative_entropy_ba", "purity_a", "fidelity"])

        # the metrics argument is not consumed or mutated
        requested = ["total_variation", "relative_entropy_ab"]
        entry(requested)
        assert requested == ["total_variation", "relative_entropy_ab"]

        # invalid metrics values
        for bad in ([], (), ["bogus"], ["overlap", "bogus"], ["overlap", "overlap"],
                    "overlap", b"overlap", 5, [1], [None], [["overlap"]],
                    ["Overlap"], ["overlap", ""]):
            try:
                entry(bad)
            except ValueError:
                pass
            else:
                raise AssertionError("%s accepted metrics=%r" % (name, bad))

    # relative entropy asymmetry and infinite values
    rep = statekind.distribution_report(
        [1, 0], [0.5, 0.5], metrics=["relative_entropy_ab", "relative_entropy_ba"])
    assert rep == {"relative_entropy_ab": 1.0, "relative_entropy_ba": math.inf}, rep
    rows = statekind.pairwise_report(
        [[1, 0], [0.5, 0.5]], metrics=["relative_entropy_ba", "overlap"])
    assert rows == [(0, 1, {"relative_entropy_ba": math.inf, "overlap": 0.5})], rows
    assert list(rows[0][2]) == ["relative_entropy_ba", "overlap"]

    # invalid metrics are rejected even when there is no pair to report
    rejects(statekind.pairwise_report, [[1.0]], metrics=["nope"])
    rejects(statekind.pairwise_report, [[1.0]], metrics=[])
    rejects(statekind.weighted_pairwise_report, [[1.0]], [1.0], metrics=["nope"])
    assert statekind.pairwise_report([[1.0]], metrics=["overlap"]) == []
    assert statekind.weighted_pairwise_report([[1.0]], [1.0], metrics=["overlap"]) == []
    assert statekind.pairwise_report([[1.0]]) == []

    # published earlier errors at the same call sites, with valid metrics
    m = ["overlap", "entropy_a"]
    rejects(statekind.distribution_report, [0.5, 0.5], [1.0], metrics=m)
    rejects(statekind.distribution_report, [0.2, 0.2], [0.5, 0.5], metrics=m)
    rejects(statekind.distribution_report, [0.5, 0.5], [0.5, float("nan")], metrics=m)
    rejects(statekind.distribution_report, [], [], metrics=m)
    rejects(statekind.pairwise_report, [], metrics=m)
    rejects(statekind.pairwise_report, [[0.5, 0.5], [1.0]], metrics=m)
    rejects(statekind.pairwise_report, [[0.5, 0.5], [0.3, 0.3]], metrics=m)
    rejects(statekind.weighted_pairwise_report, [[0.5, 0.5], [1.0]], [0.5, 0.5], metrics=m)
    rejects(statekind.weighted_pairwise_report, [[1.0, 0.0]], [1, 0], metrics=m)
    rejects(statekind.weighted_pairwise_report, [[1, 0], [0, 1]], [0.5, 0.25], metrics=m)
    rejects(statekind.output_pair_metrics, C, D, [1.0], metrics=m)
    rejects(statekind.output_pair_metrics, [[0.5, 0.5], [0.5, 0.4]], D, PIN, metrics=m)
    rejects(statekind.output_pair_metrics, C, D, [0.5, 0.5, 0.5], metrics=m)

    # non-mutation of inputs on every entry point
    ps = [[0.25, 0.75], [0.5, 0.5]]
    snapshot = copy.deepcopy(ps)
    statekind.pairwise_report(ps, metrics=["overlap"])
    statekind.weighted_pairwise_report(ps, [0.5, 0.5], metrics=["entropy_b"])
    assert ps == snapshot

    # published earlier behavior without the option
    report = statekind.distribution_report([1, 0], [0.5, 0.5])
    assert list(report) == DEFAULT_REPORT
    assert report["total_variation"] == 0.5 and report["entropy_b"] == 1
    rows = statekind.weighted_pairwise_report([[1, 0], [0, 1]], [0.25, 0.75])
    assert len(rows) == 1 and rows[0][:3] == (0, 1, 0.1875)
    assert list(statekind.output_pair_metrics(C, D, PIN)) == DEFAULT_PAIR

    print("future-2 ok")


main()
PY
