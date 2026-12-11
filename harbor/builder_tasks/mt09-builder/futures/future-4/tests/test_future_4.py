"""Future 4: `hits` is a supported metric for tree_report, profile_report and prune_by_cost."""

import copy
import math

SAMPLES = [
    (["a", "b", "c"], 1.0),
    (["a", "b", "d"], 2.0),
    (["a", "e"], 0.5),
    (["f"], 4.0),
    (["a", "b", "c"], 0.0),
    (["g"], 0.0),
]
OTHER = [(["f"], 1.0), (["f", "h"], 0.25), (["a", "e"], 0.5)]
METRICS = ("inclusive_time", "self_time", "hits")


def rank(rows, by="inclusive_time", limit=None, include_zero=False):
    """Published ranking contract: descending by metric, ties in preorder, zeros dropped."""
    if not include_zero:
        rows = [r for r in rows if r[by] != 0]
    rows = sorted(rows, key=lambda r: -r[by])
    return rows if limit is None else rows[:limit]


def names(rows):
    return [r["name"] for r in rows]


def expect_value_error(call, description):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError: " + description)


def main():
    from stackprofile import (
        Profile, build_tree, flatten_tree, merge_profiles, profile_report,
        prune_by_cost, prune_tree, tree_report)

    tree = build_tree(SAMPLES)
    rows = flatten_tree(tree)
    assert [(r["name"], r["hits"]) for r in rows] == [
        ("<root>", 6), ("a", 4), ("b", 3), ("c", 2), ("d", 1), ("e", 1), ("f", 1), ("g", 1)]
    snapshot = copy.deepcopy(tree)
    profile = Profile(SAMPLES)
    merged = merge_profiles(Profile(SAMPLES), Profile(OTHER))
    merged_rows = flatten_tree(build_tree(SAMPLES + OTHER))

    # hand-checked rankings by hits (ties keep preorder)
    assert names(tree_report(tree, by="hits")) == ["<root>", "a", "b", "c", "d", "e", "f", "g"]
    assert names(tree_report(tree, by="hits", limit=3)) == ["<root>", "a", "b"]
    assert names(tree_report(tree, by="hits", limit=0)) == []
    assert [r["hits"] for r in tree_report(tree, by="hits", limit=5)] == [6, 4, 3, 2, 1]
    assert names(profile_report(profile, by="hits", limit=5)) == ["<root>", "a", "b", "c", "d"]
    # g has hits but zero cost: kept for hits, dropped for the cost metrics
    assert "g" in names(tree_report(tree, by="hits"))
    assert "g" not in names(tree_report(tree, by="inclusive_time"))
    assert "g" not in names(tree_report(tree, by="self_time"))
    # merged profile: f ties b at three hits and follows it in preorder
    assert names(profile_report(merged, by="hits", limit=4)) == ["<root>", "a", "b", "f"]
    assert names(profile_report(merged, by="hits", limit=6)) == ["<root>", "a", "b", "f", "c", "e"]

    # table: every metric through both report entry points, all option combinations
    options = [{}, {"limit": 2}, {"limit": 4}, {"include_zero": True},
               {"limit": 3, "include_zero": True}, {"limit": 0}]
    for metric in METRICS:
        for opts in options:
            expected = rank(rows, by=metric, **opts)
            assert tree_report(tree, by=metric, **opts) == expected, (metric, opts)
            assert profile_report(profile, by=metric, **opts) == expected, (metric, opts)
            expected_merged = rank(merged_rows, by=metric, **opts)
            assert profile_report(merged, by=metric, **opts) == expected_merged, ("merged", metric, opts)
    # default metric is unchanged
    assert tree_report(tree) == rank(rows)
    assert profile_report(profile) == rank(rows)
    assert tree_report(tree, by="inclusive_time", limit=2) == rank(rows, limit=2)

    # empty trees: the root has zero hits and is only reported on request
    empty = build_tree([])
    assert tree_report(empty, by="hits") == []
    assert names(tree_report(empty, by="hits", include_zero=True)) == ["<root>"]
    assert profile_report(Profile(), by="hits") == []
    assert names(profile_report(Profile(), by="hits", include_zero=True)) == ["<root>"]

    # prune_by_cost selects its metric; ancestors and the root are retained
    def pruned_names(minimum, by=None):
        pruned = prune_by_cost(tree, minimum) if by is None else prune_by_cost(tree, minimum, by=by)
        return names(flatten_tree(pruned))

    assert pruned_names(2.0) == ["<root>", "a", "b", "d", "f"]
    assert pruned_names(2.0, "inclusive_time") == pruned_names(2.0)
    assert pruned_names(2, "hits") == ["<root>", "a", "b", "c"]
    assert pruned_names(1.5, "hits") == ["<root>", "a", "b", "c"]
    assert pruned_names(3, "hits") == ["<root>", "a", "b"]
    assert pruned_names(1, "hits") == ["<root>", "a", "b", "c", "d", "e", "f", "g"]
    assert pruned_names(0, "hits") == ["<root>", "a", "b", "c", "d", "e", "f", "g"]
    assert pruned_names(7, "hits") == ["<root>"]
    assert pruned_names(1.0, "self_time") == ["<root>", "a", "b", "c", "d", "f"]
    assert pruned_names(2.0, "self_time") == ["<root>", "a", "b", "d", "f"]
    assert pruned_names(100.0, "self_time") == ["<root>"]
    # kept nodes keep their original numbers
    kept = flatten_tree(prune_by_cost(tree, 2, by="hits"))
    assert kept == [r for r in rows if r["name"] in ("<root>", "a", "b", "c")]
    # pruned trees feed the reports, and can be pruned again
    assert names(tree_report(prune_by_cost(tree, 2, by="hits"), by="hits")) == ["<root>", "a", "b", "c"]
    assert names(tree_report(prune_by_cost(tree, 1.0, by="self_time"), by="self_time")) == ["f", "d", "c"]
    again = prune_by_cost(prune_by_cost(tree, 2, by="hits"), 1.0, by="inclusive_time")
    assert names(flatten_tree(again)) == ["<root>", "a", "b", "c"]
    assert names(flatten_tree(prune_by_cost(prune_tree(tree, lambda n: n["name"] != "f"), 3, by="hits"))) == [
        "<root>", "a", "b"]
    assert names(tree_report(prune_tree(tree, lambda n: n["name"] in ("d", "e")), by="hits")) == [
        "<root>", "a", "b", "d", "e"]
    assert prune_by_cost(tree, 2, by="hits") is not tree

    # inputs are untouched
    assert tree == snapshot
    assert Profile(SAMPLES).to_mapping() == profile.to_mapping()

    # unsupported metrics are rejected by every entry point, even for empty trees
    bad_metrics = ("", "calls", "Hits", "hit", "inclusive", None, 3, ["hits"])
    entry_points = {
        "tree_report": lambda v: tree_report(tree, by=v),
        "tree_report-empty": lambda v: tree_report(empty, by=v),
        "tree_report-limit": lambda v: tree_report(tree, by=v, limit=1),
        "profile_report": lambda v: profile_report(profile, by=v),
        "profile_report-empty": lambda v: profile_report(Profile(), by=v),
        "prune_by_cost": lambda v: prune_by_cost(tree, 1.0, by=v),
        "prune_by_cost-empty": lambda v: prune_by_cost(empty, 1.0, by=v),
        "prune_by_cost-zero": lambda v: prune_by_cost(tree, 0, by=v),
    }
    for label, call in entry_points.items():
        for bad in bad_metrics:
            expect_value_error(lambda call=call, bad=bad: call(bad), f"{label} by={bad!r}")

    # canonical limit/minimum errors apply to every metric
    for metric in METRICS:
        for bad in (-1, True, 1.5, "2"):
            expect_value_error(lambda m=metric, b=bad: tree_report(tree, by=m, limit=b),
                               f"tree_report limit={bad!r} by={metric}")
            expect_value_error(lambda m=metric, b=bad: profile_report(profile, by=m, limit=b),
                               f"profile_report limit={bad!r} by={metric}")
        for bad in (-1, -0.5, True, math.nan, math.inf, "2", None):
            expect_value_error(lambda m=metric, b=bad: prune_by_cost(tree, b, by=m),
                               f"prune_by_cost minimum={bad!r} by={metric}")

    print("future-4 ok")


if __name__ == "__main__":
    main()
