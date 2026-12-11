"""Future 2: optional Profile title survives derivation and serialization."""

import json

SAMPLES = [(["main", "a"], 1.0), (["main", "b"], 2.0), (["idle"], 0.5), (["main", "a"], 4.0)]
RECORDS = [(("main", "a"), 1.0), (("main", "b"), 2.0), (("idle",), 0.5), (("main", "a"), 4.0)]
MAPPING = {"version": 1, "samples": [[["main", "a"], 1.0], [["main", "b"], 2.0],
                                     [["idle"], 0.5], [["main", "a"], 4.0]]}
TITLE = "nightly run"


def expect_value_error(call, description):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError: " + description)


def main():
    from stackprofile import (
        Profile, build_tree, flatten_tree, merge_profile_sequence, merge_profiles,
        profile_empty, profile_records, profile_report, filter_profile_frame)

    plain = Profile(SAMPLES)
    titled = Profile(SAMPLES, title=TITLE)

    # construction: keyword and positional, default None, records independent of title
    assert plain.title is None
    assert titled.title == TITLE
    assert Profile(SAMPLES, "positional").title == "positional"
    assert Profile(title="only").title == "only"
    assert profile_records(titled) == profile_records(plain) == RECORDS
    assert profile_report(titled) == profile_report(plain)
    assert flatten_tree(build_tree(profile_records(titled))) == flatten_tree(build_tree(SAMPLES))
    assert titled.summary() == plain.summary() == {
        "sample_count": 4, "total_duration": 7.5, "distinct_stack_count": 3}
    assert set(titled.summary()) == {"sample_count", "total_duration", "distinct_stack_count"}

    # serialization: unchanged without a title, one extra key with one
    assert plain.to_mapping() == MAPPING
    assert set(plain.to_mapping()) == {"version", "samples"}
    assert titled.to_mapping() == {**MAPPING, "title": TITLE}
    assert plain.to_json() == json.dumps(MAPPING, sort_keys=True, separators=(",", ":"))
    assert titled.to_json() == json.dumps({**MAPPING, "title": TITLE},
                                          sort_keys=True, separators=(",", ":"))

    # parsing restores the title; round trips keep records and title
    for label, restored in (
        ("from_mapping", Profile.from_mapping(titled.to_mapping())),
        ("from_json", Profile.from_json(titled.to_json())),
        ("mapping->json", Profile.from_json(json.dumps(titled.to_mapping()))),
    ):
        assert restored.title == TITLE, label
        assert profile_records(restored) == RECORDS, label
        assert restored.to_mapping() == titled.to_mapping(), label
    for restored in (Profile.from_mapping(MAPPING), Profile.from_json(plain.to_json())):
        assert restored.title is None
        assert profile_records(restored) == RECORDS
        assert restored.to_mapping() == MAPPING
    unicode_profile = Profile(SAMPLES, title="夜间 run")
    assert Profile.from_json(unicode_profile.to_json()).title == "夜间 run"

    # derived profiles keep the title of their source (table over every derivation)
    derivations = {
        "copy": (lambda p: p.copy(), RECORDS),
        "filtered-min": (lambda p: p.filtered(min_duration=1.0),
                         [(("main", "a"), 1.0), (("main", "b"), 2.0), (("main", "a"), 4.0)]),
        "filtered-max": (lambda p: p.filtered(max_duration=2.0),
                         [(("main", "a"), 1.0), (("main", "b"), 2.0), (("idle",), 0.5)]),
        "filtered-both": (lambda p: p.filtered(min_duration=1.0, max_duration=2.0),
                          [(("main", "a"), 1.0), (("main", "b"), 2.0)]),
        "filtered-nothing": (lambda p: p.filtered(min_duration=100.0), []),
        "filter_profile_frame": (lambda p: filter_profile_frame(p, "main"),
                                 [(("main", "a"), 1.0), (("main", "b"), 2.0), (("main", "a"), 4.0)]),
        "filter_profile_frame-none": (lambda p: filter_profile_frame(p, "absent"), []),
        "chain": (lambda p: filter_profile_frame(p.filtered(min_duration=1.0), "a").copy(),
                  [(("main", "a"), 1.0), (("main", "a"), 4.0)]),
    }
    for label, (derive, records) in derivations.items():
        out_titled = derive(titled)
        out_plain = derive(plain)
        assert isinstance(out_titled, Profile), label
        assert out_titled is not titled, label
        assert out_titled.title == TITLE, label
        assert out_plain.title is None, label
        assert profile_records(out_titled) == records, label
        assert profile_records(out_plain) == records, label
        expected = {"version": 1, "samples": [[list(p), d] for p, d in records]}
        assert out_plain.to_mapping() == expected, label
        assert out_titled.to_mapping() == {**expected, "title": TITLE}, label
        assert Profile.from_json(out_titled.to_json()).title == TITLE, label
    assert titled.title == TITLE and profile_records(titled) == RECORDS

    # merging never carries a title, whatever the call form
    other = Profile([(["extra"], 8.0)], title="other")
    merges = {
        "pair": lambda: merge_profiles(titled, other),
        "pair-plain": lambda: merge_profiles(titled, plain),
        "iterable": lambda: merge_profiles([titled, other]),
        "iterator": lambda: merge_profiles(iter([titled, titled])),
        "sequence": lambda: merge_profile_sequence([titled, other]),
        "sequence-single": lambda: merge_profile_sequence([titled]),
        "empty-iterable": lambda: merge_profiles([]),
        "empty-sequence": lambda: merge_profile_sequence([]),
        "profile_empty": lambda: profile_empty(),
    }
    for label, build in merges.items():
        merged = build()
        assert isinstance(merged, Profile), label
        assert merged.title is None, label
        assert set(merged.to_mapping()) == {"version", "samples"}, label
    assert profile_records(merge_profiles(titled, other)) == RECORDS + [(("extra",), 8.0)]
    assert profile_records(merge_profile_sequence([other, titled])) == [(("extra",), 8.0)] + RECORDS
    assert titled.title == TITLE and other.title == "other"
    assert profile_records(titled) == RECORDS

    # invalid titles are rejected before anything is stored
    for bad in ("", 5, 1.5, True, b"x", ["x"], ("x",)):
        expect_value_error(lambda bad=bad: Profile(SAMPLES, title=bad), f"title={bad!r}")
        expect_value_error(lambda bad=bad: Profile([], title=bad), f"empty profile title={bad!r}")
    for bad in ("", 5, True, ["x"], None):
        expect_value_error(lambda bad=bad: Profile.from_mapping({**MAPPING, "title": bad}),
                           f"mapping title={bad!r}")
        expect_value_error(lambda bad=bad: Profile.from_json(json.dumps({**MAPPING, "title": bad})),
                           f"json title={bad!r}")
    expect_value_error(lambda: Profile.from_mapping({**MAPPING, "extra": 1}), "unknown key")
    expect_value_error(lambda: Profile.from_mapping({**MAPPING, "title": "t", "extra": 1}),
                       "unknown key beside title")
    expect_value_error(lambda: Profile.from_mapping({"version": 1, "title": "t"}), "missing samples")
    expect_value_error(lambda: Profile.from_mapping({**MAPPING, "version": 2, "title": "t"}), "version")
    expect_value_error(lambda: Profile.from_json("not json"), "bad json")
    expect_value_error(lambda: Profile.from_json(json.dumps({**MAPPING, "extra": 1})), "json unknown key")

    # canonical sample validation and filter thresholds still apply to titled profiles
    expect_value_error(lambda: Profile([([], 1.0)], title="t"), "empty stack")
    expect_value_error(lambda: Profile([(["a"], True)], title="t"), "boolean duration")
    expect_value_error(lambda: Profile.from_mapping({"version": 1, "title": "t",
                                                     "samples": [[["a"], -1.0]]}), "negative duration")
    expect_value_error(lambda: titled.filtered(min_duration=-1.0), "negative minimum")
    expect_value_error(lambda: titled.filtered(min_duration=3.0, max_duration=1.0), "maximum below minimum")

    print("future-2 ok")


if __name__ == "__main__":
    main()
