#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" - <<'PY'
import collections
import collections.abc
import copy
import types

import statekind

DIST = [[1, 0], [0.5, 0.5], [0.25, 0.75], [0.0, 1.0]]
WTS = [0.5, 0.25, 0.125, 0.125]


class Custom(collections.abc.Mapping):
    def __init__(self, data):
        self._d = dict(data)

    def __getitem__(self, key):
        return self._d[key]

    def __iter__(self):
        return iter(self._d)

    def __len__(self):
        return len(self._d)


LABEL_SETS = [
    ["b", "a", "d", "c"],          # unsorted strings
    [7, 3, 0, 5],                  # integers that are not positions
    [(1, 2), None, "x", 2.5],      # mixed hashables
    [3, 2, 1, 0],                  # reversed index-like labels
]
WRAPPERS = [
    ("dict", dict),
    ("ordered", collections.OrderedDict),
    ("proxy", lambda d: types.MappingProxyType(dict(d))),
    ("custom", Custom),
]


def feature_check():
    try:
        statekind.pairwise_report({"a": [1, 0], "b": [0, 1]})
    except (TypeError, AttributeError):
        raise AssertionError(
            "FeatureMissing: pairwise_report does not accept a mapping"
        ) from None
    except ValueError:
        raise AssertionError(
            "FeatureMissing: pairwise_report rejects a mapping ensemble"
        ) from None


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("expected ValueError for %s%r" % (fn.__name__, args))


def close(a, b):
    assert abs(a - b) <= 1e-12, (a, b)


def same_report(got, want):
    assert list(got) == list(want), (list(got), list(want))
    for k in want:
        close(got[k], want[k])


def labeled(labels, wrap, members, weights=None):
    dist = wrap({k: copy.deepcopy(v) for k, v in zip(labels, members)})
    if weights is None:
        return dist
    # weights deliberately keyed in reverse order
    w = wrap({k: v for k, v in reversed(list(zip(labels, weights)))})
    return dist, w


def main():
    feature_check()

    for labels in LABEL_SETS:
        for wname, wrap in WRAPPERS:
            ctx = (labels, wname)

            # ---- pairwise_report ----
            ensemble = labeled(labels, wrap, DIST)
            rows = statekind.pairwise_report(ensemble)
            ref = statekind.pairwise_report(copy.deepcopy(DIST))
            assert len(rows) == len(ref) == 6, ctx
            for row, (i, j, rep) in zip(rows, ref):
                assert len(row) == 3, row
                assert type(row[0]) is type(labels[i]) and row[0] == labels[i], (ctx, row)
                assert type(row[1]) is type(labels[j]) and row[1] == labels[j], (ctx, row)
                same_report(row[2], rep)

            # ---- weighted_pairwise_report ----
            ensemble, weights = labeled(labels, wrap, DIST, WTS)
            rows = statekind.weighted_pairwise_report(ensemble, weights)
            ref = statekind.weighted_pairwise_report(copy.deepcopy(DIST), list(WTS))
            assert len(rows) == len(ref) == 6, ctx
            for row, (i, j, wt, rep) in zip(rows, ref):
                assert len(row) == 4, row
                assert row[0] == labels[i] and row[1] == labels[j], (ctx, row)
                assert row[2] == wt == WTS[i] * WTS[j], (ctx, row, wt)
                same_report(row[3], rep)

            # ---- mix_distributions ----
            ensemble, weights = labeled(labels, wrap, DIST, WTS)
            mixed = statekind.mix_distributions(ensemble, weights)
            want = statekind.mix_distributions(copy.deepcopy(DIST), list(WTS))
            assert isinstance(mixed, list) and len(mixed) == len(want) == 2, ctx
            for x, y in zip(mixed, want):
                close(x, y)
            close(mixed[0], 0.65625)
            close(mixed[1], 0.34375)

    # ---- one-member ensembles ----
    assert statekind.pairwise_report({"only": [1, 0]}) == []
    assert statekind.weighted_pairwise_report({"only": [1, 0]}, {"only": 1.0}) == []
    assert statekind.mix_distributions({"only": [0.25, 0.75]}, {"only": 1}) == [0.25, 0.75]

    # ---- label/weight matching is by key, not position ----
    rows = statekind.weighted_pairwise_report(
        {"a": [1, 0], "b": [0, 1], "c": [0.5, 0.5]},
        {"c": 0.5, "b": 0.25, "a": 0.25})
    assert [r[:3] for r in rows] == [("a", "b", 0.0625), ("a", "c", 0.125), ("b", "c", 0.125)], rows
    mixed = statekind.mix_distributions(
        {"a": [1, 0], "b": [0, 1]}, {"b": 0.75, "a": 0.25})
    assert mixed == [0.25, 0.75], mixed

    # ---- errors at every entry point ----
    ok = {"a": [1, 0], "b": [0, 1]}
    okw = {"a": 0.5, "b": 0.5}
    rejects(statekind.pairwise_report, {})
    rejects(statekind.weighted_pairwise_report, {}, {})
    rejects(statekind.mix_distributions, {}, {})
    # weights not a mapping / mapping for sequence ensembles
    rejects(statekind.weighted_pairwise_report, ok, [0.5, 0.5])
    rejects(statekind.mix_distributions, ok, [0.5, 0.5])
    rejects(statekind.weighted_pairwise_report, [[1, 0], [0, 1]], okw)
    rejects(statekind.mix_distributions, [[1, 0], [0, 1]], okw)
    # label mismatches
    for bad in ({"a": 1.0}, {"a": 0.5, "z": 0.5}, {"a": 0.25, "b": 0.25, "c": 0.5},
                {0: 0.5, 1: 0.5}, {}):
        rejects(statekind.weighted_pairwise_report, ok, bad)
        rejects(statekind.mix_distributions, ok, bad)
    # invalid weights
    for bad in ({"a": 0.5, "b": 0.4}, {"a": True, "b": 0.0}, {"a": -0.5, "b": 1.5},
                {"a": float("nan"), "b": 0.5}):
        rejects(statekind.weighted_pairwise_report, ok, bad)
        rejects(statekind.mix_distributions, ok, bad)
    # invalid members and dimension mismatch
    for bad in ({"a": [0.5, 0.4], "b": [0, 1]}, {"a": [1, 0], "b": [1]},
                {"a": [1, 0], "b": "01"}, {"a": [], "b": []},
                {"a": [1, 0], "b": [True, 0]}):
        rejects(statekind.pairwise_report, bad)
        rejects(statekind.weighted_pairwise_report, bad, okw)
        rejects(statekind.mix_distributions, bad, okw)

    # ---- non-mutation of mappings and their members ----
    ensemble = {"q": [0.25, 0.75], "p": [0.5, 0.5], "r": [1, 0]}
    weights = {"r": 0.5, "q": 0.25, "p": 0.25}
    e0, w0 = copy.deepcopy(ensemble), copy.deepcopy(weights)
    statekind.pairwise_report(ensemble)
    statekind.weighted_pairwise_report(ensemble, weights)
    statekind.mix_distributions(ensemble, weights)
    assert ensemble == e0 and list(ensemble) == list(e0)
    assert weights == w0 and list(weights) == list(w0)

    # ---- published sequence behavior unchanged ----
    rows = statekind.pairwise_report([[1, 0], [0, 1], [0.5, 0.5]])
    assert [r[:2] for r in rows] == [(0, 1), (0, 2), (1, 2)]
    assert all(type(r[0]) is int and type(r[1]) is int and len(r) == 3 for r in rows)
    rows = statekind.weighted_pairwise_report([[1, 0], [0, 1]], [0.25, 0.75])
    assert len(rows) == 1 and rows[0][:3] == (0, 1, 0.1875)
    assert statekind.mix_distributions([[1, 0], [0, 1]], [0.25, 0.75]) == [0.25, 0.75]
    rejects(statekind.weighted_pairwise_report, [[1, 0]], [1, 0])
    rejects(statekind.pairwise_report, [])
    rejects(statekind.pairwise_report, [[0.5, 0.5], [1.0]])
    rejects(statekind.mix_distributions, [[1, 0], [0, 1]], [1.0])
    rejects(statekind.mix_distributions, [[1, 0], [0, 1, 0]], [0.5, 0.5])

    print("future-3 ok")


main()
PY
