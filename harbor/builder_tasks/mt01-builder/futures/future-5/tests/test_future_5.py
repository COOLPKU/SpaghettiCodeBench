"""Future 5: duplicates='first'|'last' resolves duplicates in either source."""

import pytest


def rec(name, sql, table="t", schema=None, origin="metadata"):
    from constraint_compare import ConstraintRecord

    return ConstraintRecord(name, sql, table, schema, origin)


def old(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "reflected")


def new(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "metadata")


def res(action, name, sql, table="t", schema=None):
    return {"action": action, "schema": schema, "table": table, "name": name, "sql": sql}


def replacement(old_name, old_sql, new_name, new_sql):
    results = [res("drop", old_name, old_sql), res("add", new_name, new_sql)]
    return sorted(results, key=lambda r: (r["schema"] or "", r["table"], r["name"], 0 if r["action"] == "drop" else 1))


# (id, reflected, metadata, options, {policy: expected results})
CASES = [
    (
        "reflected-exact-duplicates",
        [old("a", "v1"), old("a", "v2")],
        [new("a", "v1")],
        {},
        {"first": [], "last": replacement("a", "v2", "a", "v1")},
    ),
    (
        "metadata-exact-duplicates",
        [old("a", "v1")],
        [new("a", "v1"), new("a", "v2")],
        {},
        {"first": [], "last": replacement("a", "v1", "a", "v2")},
    ),
    (
        "reflected-normalized-collision",
        [old("CK_A", "v1"), old("ck_a", "v2")],
        [new("ck_a", "v2")],
        {"name_normalizer": str.casefold},
        {"first": replacement("CK_A", "v1", "ck_a", "v2"), "last": []},
    ),
    (
        "metadata-normalized-collision",
        [old("ck_a", "v1")],
        [new("CK_A", "v1"), new("ck_a", "v2")],
        {"name_normalizer": str.casefold},
        {"first": [], "last": replacement("ck_a", "v1", "ck_a", "v2")},
    ),
    (
        "one-sided-duplicates-collapse-to-one-result",
        [old("a", "v1"), old("a", "v2")],
        [new("b", "w1"), new("b", "w2")],
        {},
        {
            "first": [res("drop", "a", "v1"), res("add", "b", "w1")],
            "last": [res("drop", "a", "v2"), res("add", "b", "w2")],
        },
    ),
    (
        "three-way-duplicate",
        [old("a", "v1"), old("a", "v2"), old("a", "v3")],
        [new("a", "v3")],
        {},
        {"first": replacement("a", "v1", "a", "v3"), "last": []},
    ),
    (
        "duplicates-in-both-sources",
        [old("a", "r1"), old("a", "r2")],
        [new("a", "r2"), new("a", "r1")],
        {},
        {"first": replacement("a", "r1", "a", "r2"), "last": replacement("a", "r2", "a", "r1")},
    ),
    (
        "sqlite-equivalence-on-survivor",
        [old("a", "x != 0"), old("a", "y")],
        [new("a", "X <> 0"), new("a", "z")],
        {"compare_sql": True, "dialect": "sqlite"},
        {"first": [], "last": replacement("a", "y", "a", "z")},
    ),
    (
        "callback-true-on-survivor",
        [old("a", "same"), old("a", "other")],
        [new("a", "same")],
        {"compare_checks": lambda *args: True},
        {"first": replacement("a", "same", "a", "same"), "last": replacement("a", "other", "a", "same")},
    ),
    (
        "compare-checks-false-skips-survivor-pair",
        [old("a", "v1"), old("a", "v2"), old("gone", "1")],
        [new("a", "w"), new("a", "w2")],
        {"compare_checks": False},
        {"first": [res("drop", "gone", "1")], "last": [res("drop", "gone", "1")]},
    ),
    (
        "different-tables-and-schemas-are-not-duplicates",
        [old("a", "v1", table="t1"), old("a", "v2", table="t2"), old("a", "v3", schema="s")],
        [],
        {},
        {
            "first": [res("drop", "a", "v3", schema="s"), res("drop", "a", "v1", table="t1"), res("drop", "a", "v2", table="t2")],
            "last": [res("drop", "a", "v3", schema="s"), res("drop", "a", "v1", table="t1"), res("drop", "a", "v2", table="t2")],
        },
    ),
]

POLICY_CASES = [(c, policy) for c in CASES for policy in ("first", "last")]


@pytest.mark.parametrize(
    "case,policy", POLICY_CASES, ids=[f"{c[0]}-{policy}" for c, policy in POLICY_CASES]
)
def test_policy_keeps_the_first_or_last_record_of_each_key(case, policy):
    from constraint_compare import compare

    _, reflected, metadata, options, expected = case
    got = compare(reflected, metadata, duplicates=policy, **options)
    key = lambda r: (r["schema"] or "", r["table"], r["name"], 0 if r["action"] == "drop" else 1)
    assert got == sorted(expected[policy], key=key)


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_error_policy_is_the_default_and_rejects_duplicates(case):
    from constraint_compare import ConstraintCompareError, compare

    _, reflected, metadata, options, _ = case
    if case[0] == "different-tables-and-schemas-are-not-duplicates":
        assert len(compare(reflected, metadata, **options)) == 3
        assert len(compare(reflected, metadata, duplicates="error", **options)) == 3
        return
    with pytest.raises(ConstraintCompareError):
        compare(reflected, metadata, **options)
    with pytest.raises(ConstraintCompareError):
        compare(reflected, metadata, duplicates="error", **options)


@pytest.mark.parametrize("policy", ["error", "first", "last"])
def test_inputs_without_duplicates_are_identical_under_every_policy(policy):
    from constraint_compare import compare

    reflected = [old("a", "1"), old("b", "old"), old("c", "3")]
    metadata = [new("b", "new"), new("c", "3"), new("d", "4")]
    assert compare(reflected, metadata, duplicates=policy) == compare(reflected, metadata)
    assert len(compare(reflected, metadata, duplicates=policy)) == 4


@pytest.mark.parametrize("policy", ["first", "last"])
def test_discarded_records_never_reach_the_callback(policy):
    from constraint_compare import compare

    reflected = [old("a", "r1"), old("a", "r2")]
    metadata = [new("a", "m1"), new("a", "m2")]
    seen = []

    def callback(context, left, right):
        seen.append((left, right))
        return None

    compare(reflected, metadata, compare_checks=callback, duplicates=policy)
    kept_r = reflected[0] if policy == "first" else reflected[1]
    kept_m = metadata[0] if policy == "first" else metadata[1]
    assert len(seen) == 1
    assert seen[0][0] is kept_r and seen[0][1] is kept_m


@pytest.mark.parametrize("policy", ["first", "last"])
def test_first_and_last_follow_iteration_order_of_any_iterable(policy):
    from constraint_compare import compare

    rows = [old("a", "v1"), old("a", "v2")]
    forward = compare((r for r in rows), [], duplicates=policy)
    backward = compare(iter(list(reversed(rows))), [], duplicates=policy)
    expected_forward = "v1" if policy == "first" else "v2"
    expected_backward = "v2" if policy == "first" else "v1"
    assert forward == [res("drop", "a", expected_forward)]
    assert backward == [res("drop", "a", expected_backward)]


@pytest.mark.parametrize("policy", ["first", "last"])
def test_discarded_records_are_still_validated(policy):
    from constraint_compare import ConstraintCompareError, compare

    # A discarded record whose origin disagrees with its iterable.
    for pair in ([old("a", "1"), new("a", "2")], [new("a", "2"), old("a", "1")]):
        with pytest.raises(ConstraintCompareError):
            compare(pair, [], duplicates=policy)
    for pair in ([new("a", "1"), old("a", "2")], [old("a", "2"), new("a", "1")]):
        with pytest.raises(ConstraintCompareError):
            compare([], pair, duplicates=policy)

    # A discarded record that is not a ConstraintRecord at all.
    for rows in ([old("a", "1"), "not a record"], ["not a record", old("a", "1")]):
        with pytest.raises(ConstraintCompareError):
            compare(rows, [], duplicates=policy)

    # A discarded record whose normalized name is invalid.
    def picky(name):
        return "" if name == "BAD" else name.casefold()

    with pytest.raises(ConstraintCompareError):
        compare([old("ok", "1"), old("BAD", "2")], [], name_normalizer=picky, duplicates=policy)
    with pytest.raises(ConstraintCompareError):
        compare([], [new("BAD", "2"), new("ok", "1")], name_normalizer=picky, duplicates=policy)


@pytest.mark.parametrize("policy", ["first", "last"])
def test_callback_contract_errors_survive_the_policy(policy):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1"), old("a", "2")], [new("a", "1")], compare_checks=lambda *args: 1, duplicates=policy)
    with pytest.raises(ConstraintCompareError):
        compare([], [], compare_checks="yes", duplicates=policy)
    with pytest.raises(ConstraintCompareError):
        compare([], [], name_normalizer=5, duplicates=policy)
    with pytest.raises(ConstraintCompareError):
        compare([], [], compare_sql="yes", duplicates=policy)


@pytest.mark.parametrize("bad", ["FIRST", "Last", "", " first", "keep", "drop", "all", None, True, 0, 1, ["first"], object()])
def test_duplicates_must_be_one_of_the_three_strings(bad):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [], duplicates=bad)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "1")], duplicates=bad)


def test_results_are_independent_of_policy_for_survivors_and_keep_original_names():
    from constraint_compare import compare

    reflected = [old("CK_A", "v1"), old("ck_a", "v2")]
    metadata = [new("Ck_A", "m")]
    first = compare(reflected, metadata, name_normalizer=str.casefold, duplicates="first")
    last = compare(reflected, metadata, name_normalizer=str.casefold, duplicates="last")
    assert sorted((r["action"], r["name"], r["sql"]) for r in first) == [
        ("add", "Ck_A", "m"),
        ("drop", "CK_A", "v1"),
    ]
    assert sorted((r["action"], r["name"], r["sql"]) for r in last) == [
        ("add", "Ck_A", "m"),
        ("drop", "ck_a", "v2"),
    ]


def test_inputs_are_not_mutated():
    from constraint_compare import compare

    reflected = [old("a", "1"), old("a", "2")]
    metadata = [new("a", "3"), new("a", "4")]
    before = (list(reflected), list(metadata))
    compare(reflected, metadata, duplicates="last")
    compare(reflected, metadata, duplicates="first")
    assert (reflected, metadata) == before
