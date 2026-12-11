"""Future 1: max_depth caps stack depth for every tree-based entry point."""

import copy
import math

SAMPLES = [
    (["app", "load", "parse"], 3.0),
    (["app", "load", "read"], 2.0),
    (["app", "load"], 1.0),
    (["app", "render", "draw", "glyph"], 4.0),
    (["util"], 0.5),
    (["app", "render", "draw"], 0.5),
]
NAMES = ["app", "load", "parse", "read", "render", "draw", "glyph", "util"]


def row(name, depth, hits, inclusive, self_time):
    return {"name": name, "depth": depth, "hits": hits,
            "inclusive_time": inclusive, "self_time": self_time}


# expected preorder rows of the capped tree, written out by hand
EXPECTED = {
    0: [row("<root>", 0, 6, 11.0, 11.0)],
    1: [row("<root>", 0, 6, 11.0, 0.0),
        row("app", 1, 5, 10.5, 10.5),
        row("util", 1, 1, 0.5, 0.5)],
    2: [row("<root>", 0, 6, 11.0, 0.0),
        row("app", 1, 5, 10.5, 0.0),
        row("load", 2, 3, 6.0, 6.0),
        row("render", 2, 2, 4.5, 4.5),
        row("util", 1, 1, 0.5, 0.5)],
    3: [row("<root>", 0, 6, 11.0, 0.0),
        row("app", 1, 5, 10.5, 0.0),
        row("load", 2, 3, 6.0, 1.0),
        row("parse", 3, 1, 3.0, 3.0),
        row("read", 3, 1, 2.0, 2.0),
        row("render", 2, 2, 4.5, 0.0),
        row("draw", 3, 2, 4.5, 4.5),
        row("util", 1, 1, 0.5, 0.5)],
}
FULL = [row("<root>", 0, 6, 11.0, 0.0),
        row("app", 1, 5, 10.5, 0.0),
        row("load", 2, 3, 6.0, 1.0),
        row("parse", 3, 1, 3.0, 3.0),
        row("read", 3, 1, 2.0, 2.0),
        row("render", 2, 2, 4.5, 0.0),
        row("draw", 3, 2, 4.5, 0.5),
        row("glyph", 4, 1, 4.0, 4.0),
        row("util", 1, 1, 0.5, 0.5)]


def rank(rows, by="inclusive_time", limit=None, include_zero=False):
    """Published ranking contract: descending by metric, ties in preorder."""
    if not include_zero:
        rows = [r for r in rows if r[by] != 0]
    rows = sorted(rows, key=lambda r: -r[by])
    return rows if limit is None else rows[:limit]


def expect_value_error(call, description):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError: " + description)


def main():
    from stackprofile import (
        Profile, build_tree, flatten_tree, profile_empty, profile_frame_names,
        profile_hits, profile_inclusive_time, profile_records, profile_report,
        profile_self_time, prune_by_cost, tree_report, walk_tree)

    profile = Profile(SAMPLES)
    records_before = profile_records(profile)
    samples_before = copy.deepcopy(SAMPLES)

    # table over every affected entry point and several caps
    for depth, rows in list(EXPECTED.items()) + [(None, FULL), (4, FULL), (99, FULL)]:
        assert flatten_tree(build_tree(SAMPLES, max_depth=depth)) == rows, ("build_tree", depth)
        assert profile_frame_names(profile, max_depth=depth) == [r["name"] for r in rows], (
            "profile_frame_names", depth)
        for name in NAMES:
            first = next((r for r in rows if r["name"] == name), None)
            hits = 0 if first is None else first["hits"]
            inclusive = 0.0 if first is None else first["inclusive_time"]
            own = 0.0 if first is None else first["self_time"]
            assert profile_hits(profile, name, max_depth=depth) == hits, ("hits", name, depth)
            assert profile_inclusive_time(profile, name, max_depth=depth) == inclusive, (
                "inclusive", name, depth)
            assert profile_self_time(profile, name, max_depth=depth) == own, ("self", name, depth)
        # profile_report forwards every other option to tree_report
        for options in ({}, {"by": "self_time"}, {"limit": 3},
                        {"by": "self_time", "limit": 2, "include_zero": True},
                        {"include_zero": True}):
            expected = rank(rows, **options)
            assert profile_report(profile, max_depth=depth, **options) == expected, (
                "profile_report", depth, options)
            assert tree_report(build_tree(SAMPLES, max_depth=depth), **options) == expected, (
                "tree_report", depth, options)

    # cut records keep their full duration; deeper frames vanish
    assert profile_inclusive_time(profile, "glyph", max_depth=2) == 0.0
    assert profile_hits(profile, "glyph", max_depth=3) == 0
    assert profile_self_time(profile, "render", max_depth=2) == 4.5
    assert profile_self_time(profile, "app", max_depth=1) == 10.5
    assert "glyph" not in profile_frame_names(profile, max_depth=3)

    # max_depth=None / omitted are the canonical result
    assert flatten_tree(build_tree(SAMPLES)) == FULL
    assert profile_report(profile) == rank(FULL)
    assert profile_report(profile, max_depth=None) == rank(FULL)

    # capped trees compose with the other tree operations
    capped = build_tree(SAMPLES, max_depth=2)
    assert [n["name"] for n in walk_tree(capped, max_depth=1)] == ["<root>", "app", "util"]
    assert [r["name"] for r in flatten_tree(prune_by_cost(capped, 5.0))] == [
        "<root>", "app", "load"]
    assert [n["name"] for n in walk_tree(build_tree(SAMPLES), max_depth=1)] == [
        "<root>", "app", "util"]

    # one-shot iterables are consumed once; inputs are never mutated
    assert flatten_tree(build_tree(iter(SAMPLES), max_depth=1)) == EXPECTED[1]
    assert flatten_tree(build_tree(tuple(tuple(s) for s in SAMPLES), max_depth=0)) == EXPECTED[0]
    assert SAMPLES == samples_before
    assert profile_records(profile) == records_before
    assert profile_frame_names(profile) == [r["name"] for r in FULL]

    # an empty profile or sample list: only the root, and the cap is still checked
    empty = profile_empty()
    assert profile_frame_names(empty, max_depth=3) == ["<root>"]
    assert flatten_tree(build_tree([], max_depth=0)) == [row("<root>", 0, 0, 0.0, 0.0)]
    assert profile_report(empty, max_depth=1) == []
    assert profile_hits(empty, "app", max_depth=1) == 0

    # invalid caps are rejected by every entry point, even on empty input
    entry_points = {
        "build_tree": lambda v: build_tree(SAMPLES, max_depth=v),
        "build_tree-empty": lambda v: build_tree([], max_depth=v),
        "profile_report": lambda v: profile_report(profile, max_depth=v),
        "profile_report-empty": lambda v: profile_report(empty, max_depth=v),
        "profile_hits": lambda v: profile_hits(profile, "app", max_depth=v),
        "profile_hits-empty": lambda v: profile_hits(empty, "app", max_depth=v),
        "profile_inclusive_time": lambda v: profile_inclusive_time(profile, "app", max_depth=v),
        "profile_inclusive_time-empty": lambda v: profile_inclusive_time(empty, "app", max_depth=v),
        "profile_self_time": lambda v: profile_self_time(profile, "app", max_depth=v),
        "profile_self_time-empty": lambda v: profile_self_time(empty, "app", max_depth=v),
        "profile_frame_names": lambda v: profile_frame_names(profile, max_depth=v),
        "profile_frame_names-empty": lambda v: profile_frame_names(empty, max_depth=v),
    }
    for label, call in entry_points.items():
        for bad in (-1, True, False, 1.0, "2", [1], math.nan):
            expect_value_error(lambda call=call, bad=bad: call(bad), f"{label} max_depth={bad!r}")

    # canonical sample validation still applies with a cap
    expect_value_error(lambda: build_tree([([], 1.0)], max_depth=2), "empty stack")
    expect_value_error(lambda: build_tree([(["a"], True)], max_depth=2), "boolean duration")
    expect_value_error(lambda: build_tree([(["a"], 1.0), ("bad",)], max_depth=2), "malformed record")
    expect_value_error(lambda: build_tree([(["a", ""], 1.0)], max_depth=1), "empty frame name beyond the cap")

    print("future-1 ok")


if __name__ == "__main__":
    main()
