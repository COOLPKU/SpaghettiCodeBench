"""Future 3: coalesce=True merges equal stacks in every profile-producing operation."""

import json

A = [(["a", "x"], 1.0), (["b"], 2.0), (["a", "x"], 0.5), (["c"], 4.0)]
B = [(["b"], 0.25), (["d"], 8.0), (["a", "x"], 0.25)]
BAD_FLAGS = (1, 0, None, "yes", [True], 1.0)


def oracle(records):
    """Published coalesce rule: first position, durations added in record order."""
    out = {}
    for path, duration in records:
        out[path] = out[path] + duration if path in out else duration
    return list(out.items())


def expect_value_error(call, description):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError: " + description)


def main():
    from stackprofile import (
        Profile, filter_profile_frame, merge_profile_sequence, merge_profiles,
        profile_hits, profile_inclusive_time, profile_records, profile_report,
        profile_sample_count)

    pa, pb = Profile(A), Profile(B)
    a_records = profile_records(pa)
    b_records = profile_records(pb)
    assert a_records == [(("a", "x"), 1.0), (("b",), 2.0), (("a", "x"), 0.5), (("c",), 4.0)]

    # every profile-producing operation, called with and without coalescing
    merged_input = [pa, pb, pa]
    operations = {
        "merge pair": lambda **kw: merge_profiles(pa, pb, **kw),
        "merge list": lambda **kw: merge_profiles([pa, pb], **kw),
        "merge tuple of three": lambda **kw: merge_profiles(tuple(merged_input), **kw),
        "merge generator": lambda **kw: merge_profiles((p for p in (pb, pa)), **kw),
        "merge_profile_sequence": lambda **kw: merge_profile_sequence([pa, pb], **kw),
        "filtered min": lambda **kw: pa.filtered(min_duration=0.5, **kw),
        "filtered min cuts duplicate": lambda **kw: pa.filtered(min_duration=1.0, **kw),
        "filtered max": lambda **kw: pa.filtered(max_duration=1.0, **kw),
        "filtered both": lambda **kw: pa.filtered(min_duration=0.5, max_duration=2.0, **kw),
        "filtered of merge": lambda **kw: merge_profiles(pa, pb).filtered(min_duration=0.25, **kw),
        "filter_profile_frame leaf": lambda **kw: filter_profile_frame(pa, "x", **kw),
        "filter_profile_frame root": lambda **kw: filter_profile_frame(pa, "a", **kw),
        "filter_profile_frame of merge": lambda **kw: filter_profile_frame(merge_profiles(pa, pb), "b", **kw),
        "filter_profile_frame absent": lambda **kw: filter_profile_frame(pa, "zzz", **kw),
        "copy": lambda **kw: pa.copy(**kw),
        "copy of merge": lambda **kw: merge_profiles(pa, pb).copy(**kw),
    }
    for label, run in operations.items():
        plain = run()
        explicit = run(coalesce=False)
        coalesced = run(coalesce=True)
        for result in (plain, explicit, coalesced):
            assert isinstance(result, Profile), label
        plain_records = profile_records(plain)
        assert profile_records(explicit) == plain_records, label
        assert profile_records(coalesced) == oracle(plain_records), (label, profile_records(coalesced))
        # a coalesced profile is an ordinary profile with consistent derived values
        assert coalesced.summary()["sample_count"] == len(oracle(plain_records)), label
        assert profile_sample_count(coalesced) == len(oracle(plain_records)), label
        assert coalesced.summary()["total_duration"] == plain.summary()["total_duration"], label
        assert coalesced.summary()["distinct_stack_count"] == plain.summary()["distinct_stack_count"], label
        assert Profile.from_json(coalesced.to_json()).to_mapping() == coalesced.to_mapping(), label
        assert [r["inclusive_time"] for r in profile_report(coalesced)] == [
            r["inclusive_time"] for r in profile_report(plain)], label
        # coalescing an already coalesced profile is a no-op
        assert profile_records(coalesced.copy(coalesce=True)) == profile_records(coalesced), label
        assert profile_records(coalesced.copy()) == profile_records(coalesced), label

    # hand-checked values
    assert profile_records(merge_profiles(pa, pb, coalesce=True)) == [
        (("a", "x"), 1.75), (("b",), 2.25), (("c",), 4.0), (("d",), 8.0)]
    assert profile_records(merge_profiles(pb, pa, coalesce=True)) == [
        (("b",), 2.25), (("d",), 8.0), (("a", "x"), 1.75), (("c",), 4.0)]
    assert profile_records(merge_profile_sequence([pa, pb], coalesce=True)) == profile_records(
        merge_profiles([pa, pb], coalesce=True))
    assert profile_records(pa.filtered(min_duration=1.0, coalesce=True)) == [
        (("a", "x"), 1.0), (("b",), 2.0), (("c",), 4.0)]
    assert profile_records(pa.filtered(min_duration=0.5, coalesce=True)) == [
        (("a", "x"), 1.5), (("b",), 2.0), (("c",), 4.0)]
    assert profile_records(pa.filtered(max_duration=1.0, coalesce=True)) == [(("a", "x"), 1.5)]
    assert profile_records(filter_profile_frame(pa, "a", coalesce=True)) == [(("a", "x"), 1.5)]
    assert profile_records(filter_profile_frame(merge_profiles(pa, pb), "b", coalesce=True)) == [
        (("b",), 2.25)]
    assert profile_records(filter_profile_frame(pa, "zzz", coalesce=True)) == []
    assert profile_records(pa.copy(coalesce=True)) == [
        (("a", "x"), 1.5), (("b",), 2.0), (("c",), 4.0)]
    assert profile_records(merge_profiles([], coalesce=True)) == []
    assert profile_records(merge_profile_sequence([], coalesce=True)) == []
    assert profile_records(merge_profiles([Profile()], coalesce=True)) == []

    # coalesced records count once for hits; costs are preserved
    assert profile_hits(merge_profiles(pa, pb), "a") == 3
    assert profile_hits(merge_profiles(pa, pb, coalesce=True), "a") == 1
    assert profile_inclusive_time(merge_profiles(pa, pb, coalesce=True), "a") == 1.75
    assert profile_inclusive_time(merge_profiles(pa, pb), "a") == 1.75
    assert json.loads(merge_profiles(pa, pb, coalesce=True).to_json())["samples"] == [
        [["a", "x"], 1.75], [["b"], 2.25], [["c"], 4.0], [["d"], 8.0]]

    # operands and supplied sequences are untouched; results do not alias them
    sequence = [pa, pb]
    result = merge_profile_sequence(sequence, coalesce=True)
    assert sequence == [pa, pb] and len(sequence) == 2
    copied = pa.copy(coalesce=True)
    assert copied is not pa
    assert profile_records(pa) == a_records and profile_records(pb) == b_records
    assert profile_records(result) == oracle(a_records + b_records)

    # coalesce must be a bool for every operation, also for empty inputs or results
    flag_checks = {
        "merge pair": lambda v: merge_profiles(pa, pb, coalesce=v),
        "merge list": lambda v: merge_profiles([pa, pb], coalesce=v),
        "merge empty": lambda v: merge_profiles([], coalesce=v),
        "merge_profile_sequence": lambda v: merge_profile_sequence([pa], coalesce=v),
        "merge_profile_sequence empty": lambda v: merge_profile_sequence([], coalesce=v),
        "filtered": lambda v: pa.filtered(min_duration=0.5, coalesce=v),
        "filtered to nothing": lambda v: pa.filtered(min_duration=100.0, coalesce=v),
        "filtered empty profile": lambda v: Profile().filtered(coalesce=v),
        "filter_profile_frame": lambda v: filter_profile_frame(pa, "a", coalesce=v),
        "filter_profile_frame absent": lambda v: filter_profile_frame(pa, "zzz", coalesce=v),
        "copy": lambda v: pa.copy(coalesce=v),
        "copy empty": lambda v: Profile().copy(coalesce=v),
    }
    for label, call in flag_checks.items():
        for bad in BAD_FLAGS:
            expect_value_error(lambda call=call, bad=bad: call(bad), f"{label} coalesce={bad!r}")

    # canonical errors still apply together with coalesce=True
    expect_value_error(lambda: pa.filtered(min_duration=-1.0, coalesce=True), "negative minimum")
    expect_value_error(lambda: pa.filtered(min_duration=2.0, max_duration=1.0, coalesce=True),
                       "maximum below minimum")
    expect_value_error(lambda: pa.filtered(min_duration=True, coalesce=True), "boolean minimum")
    expect_value_error(lambda: pa.filtered(min_duration=float("nan"), coalesce=True), "nan minimum")

    print("future-3 ok")


if __name__ == "__main__":
    main()
