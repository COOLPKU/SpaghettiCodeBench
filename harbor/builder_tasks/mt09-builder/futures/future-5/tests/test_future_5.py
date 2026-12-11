"""Future 5: trim_names normalizes frame names at every ingestion entry point."""

import copy
import json

RAW = [
    (["  main", "work "], 1.0),
    (["main", "work"], 2.0),
    ([" main", "\tidle\n"], 0.5),
    (["a b", " a b "], 4.0),
]
TRIMMED = [
    (("main", "work"), 1.0),
    (("main", "work"), 2.0),
    (("main", "idle"), 0.5),
    (("a b", "a b"), 4.0),
]
RAW_STACKS = [["  main", "work "], ["main", "work"], [" main", "\tidle\n"], ["a b", " a b "]]
BAD_FLAGS = (1, 0, None, "yes", [True], 1.0)


def expect_value_error(call, description):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError: " + description)


def main():
    from stackprofile import (
        Profile, aggregate_frames, aggregate_weighted, build_tree, filter_profile_frame,
        flatten_tree, merge_profiles, profile_hits, profile_records, profile_report)

    raw_snapshot = copy.deepcopy(RAW)
    stacks_snapshot = copy.deepcopy(RAW_STACKS)
    mapping = {"version": 1, "samples": [[list(s), d] for s, d in RAW]}
    mapping_snapshot = copy.deepcopy(mapping)
    text = json.dumps(mapping)
    clean = Profile([(list(p), d) for p, d in TRIMMED])

    # aggregators
    weighted = aggregate_weighted(RAW, trim_names=True)
    assert dict(weighted) == {("main", "work"): 3.0, ("main", "idle"): 0.5, ("a b", "a b"): 4.0}
    assert dict(aggregate_weighted(iter(RAW), trim_names=True)) == dict(weighted)
    assert len(aggregate_weighted(RAW)) == 4
    assert aggregate_weighted(RAW, trim_names=False) == aggregate_weighted(RAW)
    assert ("  main", "work ") in aggregate_weighted(RAW)
    assert dict(aggregate_frames(RAW_STACKS, trim_names=True)) == {
        "main": 3, "work": 2, "idle": 1, "a b": 2}
    assert dict(aggregate_frames(RAW_STACKS)) == {
        "  main": 1, "work ": 1, "main": 1, "work": 1, " main": 1, "\tidle\n": 1,
        "a b": 1, " a b ": 1}

    # trees
    rows = flatten_tree(build_tree(RAW, trim_names=True))
    assert [(r["name"], r["depth"], r["hits"], r["inclusive_time"], r["self_time"]) for r in rows] == [
        ("<root>", 0, 4, 7.5, 0.0),
        ("main", 1, 3, 3.5, 0.0),
        ("work", 2, 2, 3.0, 3.0),
        ("idle", 2, 1, 0.5, 0.5),
        ("a b", 1, 1, 4.0, 0.0),
        ("a b", 2, 1, 4.0, 4.0)]
    assert rows == flatten_tree(build_tree([(list(p), d) for p, d in TRIMMED]))
    raw_rows = flatten_tree(build_tree(RAW))
    assert [r["name"] for r in raw_rows] == [
        "<root>", "  main", "work ", "main", "work", " main", "\tidle\n", "a b", " a b "]
    assert flatten_tree(build_tree(RAW, trim_names=False)) == raw_rows

    # profiles: stored trimmed, so everything derived sees trimmed names
    trimmed = Profile(RAW, trim_names=True)
    padded = Profile(RAW)
    assert profile_records(trimmed) == TRIMMED
    assert profile_records(Profile(RAW, True)) == TRIMMED
    assert profile_records(padded) == [(tuple(s), d) for s, d in RAW]
    assert trimmed.to_mapping() == clean.to_mapping()
    assert trimmed.to_json() == clean.to_json()
    assert trimmed.summary() == clean.summary() == {
        "sample_count": 4, "total_duration": 7.5, "distinct_stack_count": 3}
    assert padded.summary()["distinct_stack_count"] == 4
    assert profile_report(trimmed) == profile_report(clean)
    assert profile_hits(trimmed, "main") == 3
    assert profile_hits(padded, "main") == 1
    assert profile_records(trimmed.copy()) == TRIMMED
    assert profile_records(trimmed.filtered(min_duration=1.0)) == [
        (("main", "work"), 1.0), (("main", "work"), 2.0), (("a b", "a b"), 4.0)]
    assert profile_records(filter_profile_frame(trimmed, "main")) == TRIMMED[:3]
    assert profile_records(merge_profiles(trimmed, clean)) == TRIMMED + TRIMMED
    assert profile_hits(trimmed, "idle") == 1
    assert Profile.from_json(trimmed.to_json()).to_mapping() == trimmed.to_mapping()

    # parsing: mappings and JSON text with padded names
    from_mapping = Profile.from_mapping(mapping, trim_names=True)
    from_json = Profile.from_json(text, trim_names=True)
    for label, parsed in (("from_mapping", from_mapping), ("from_json", from_json)):
        assert profile_records(parsed) == TRIMMED, label
        assert parsed.to_mapping() == clean.to_mapping(), label
    assert profile_records(Profile.from_mapping(mapping)) == [(tuple(s), d) for s, d in RAW]
    assert profile_records(Profile.from_mapping(mapping, trim_names=False)) == [
        (tuple(s), d) for s, d in RAW]
    assert profile_records(Profile.from_json(text)) == [(tuple(s), d) for s, d in RAW]
    assert profile_records(Profile.from_json(text, trim_names=False)) == [
        (tuple(s), d) for s, d in RAW]

    # whitespace-only names stay valid when not trimming
    assert dict(aggregate_weighted([([" "], 1.0)])) == {(" ",): 1.0}
    assert [r["name"] for r in flatten_tree(build_tree([([" "], 1.0)], trim_names=False))] == [
        "<root>", " "]
    assert profile_records(Profile([(["  "], 1.0)])) == [(("  ",), 1.0)]
    assert profile_records(Profile.from_mapping({"version": 1, "samples": [[[" "], 1.0]]})) == [
        ((" ",), 1.0)]

    # nothing the caller passed was mutated
    assert RAW == raw_snapshot
    assert RAW_STACKS == stacks_snapshot
    assert mapping == mapping_snapshot

    # invalid flags are rejected by every entry point, also for empty input
    flag_checks = {
        "aggregate_weighted": lambda v: aggregate_weighted(RAW, trim_names=v),
        "aggregate_weighted-empty": lambda v: aggregate_weighted([], trim_names=v),
        "aggregate_frames": lambda v: aggregate_frames(RAW_STACKS, trim_names=v),
        "aggregate_frames-empty": lambda v: aggregate_frames([], trim_names=v),
        "build_tree": lambda v: build_tree(RAW, trim_names=v),
        "build_tree-empty": lambda v: build_tree([], trim_names=v),
        "Profile": lambda v: Profile(RAW, trim_names=v),
        "Profile-empty": lambda v: Profile([], trim_names=v),
        "from_mapping": lambda v: Profile.from_mapping(mapping, trim_names=v),
        "from_mapping-empty": lambda v: Profile.from_mapping({"version": 1, "samples": []},
                                                              trim_names=v),
        "from_json": lambda v: Profile.from_json(text, trim_names=v),
        "from_json-empty": lambda v: Profile.from_json('{"samples":[],"version":1}', trim_names=v),
    }
    for label, call in flag_checks.items():
        for bad in BAD_FLAGS:
            expect_value_error(lambda call=call, bad=bad: call(bad), f"{label} trim_names={bad!r}")

    # names that are empty after trimming are empty frame names; other canonical errors persist
    def entry(sample_stacks, duration=1.0):
        records = [(s, duration) for s in sample_stacks]
        return {
            "aggregate_weighted": lambda: aggregate_weighted(records, trim_names=True),
            "build_tree": lambda: build_tree(records, trim_names=True),
            "Profile": lambda: Profile(records, trim_names=True),
            "from_mapping": lambda: Profile.from_mapping(
                {"version": 1, "samples": [[list(s), duration] for s in sample_stacks]},
                trim_names=True),
            "from_json": lambda: Profile.from_json(
                json.dumps({"version": 1, "samples": [[list(s), duration] for s in sample_stacks]}),
                trim_names=True),
        }

    for stacks in ([["   "]], [["ok"], ["a", "\t \n"]], [[""]], [["a", ""]], [[]],
                   [["ok"], [1]], [["ok"], [None]], [["ok", ["nested"]]]):
        for label, call in entry(stacks).items():
            expect_value_error(call, f"{label} stacks={stacks!r}")
    for label, call in {
        "aggregate_frames blank": lambda: aggregate_frames([["ok"], ["  "]], trim_names=True),
        "aggregate_frames empty stack": lambda: aggregate_frames([["ok"], []], trim_names=True),
        "aggregate_frames non-string": lambda: aggregate_frames([["ok", 3]], trim_names=True),
        "aggregate_weighted duration": lambda: aggregate_weighted([(["a"], -1.0)], trim_names=True),
        "build_tree bool duration": lambda: build_tree([(["a"], True)], trim_names=True),
        "Profile malformed": lambda: Profile([(["a"], 1.0), ("bad",)], trim_names=True),
        "Profile nan": lambda: Profile([(["a"], float("nan"))], trim_names=True),
        "from_mapping bad version": lambda: Profile.from_mapping(
            {"version": 2, "samples": []}, trim_names=True),
        "from_json bad text": lambda: Profile.from_json("[", trim_names=True),
    }.items():
        expect_value_error(call, label)

    print("future-5 ok")


if __name__ == "__main__":
    main()
