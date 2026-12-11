"""Future 2: explain=True adds a reason to every result, on every code path."""

import pytest

CANONICAL_KEYS = {"action", "schema", "table", "name", "sql"}


def rec(name, sql, table="t", schema=None, origin="metadata"):
    from constraint_compare import ConstraintRecord

    return ConstraintRecord(name, sql, table, schema, origin)


def old(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "reflected")


def new(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "metadata")


def brief(results):
    return [(r["action"], r["name"], r.get("reason")) for r in results]


def strip(results):
    return [{k: v for k, v in r.items() if k != "reason"} for r in results]



# (id, reflected, metadata, options, expected [(action, name, reason)])
CASES = [
    (
        "one-sided-drop",
        [old("gone", "1")],
        [],
        {},
        [("drop", "gone", "missing_in_metadata")],
    ),
    (
        "one-sided-add",
        [],
        [new("fresh", "1")],
        {},
        [("add", "fresh", "missing_in_reflected")],
    ),
    (
        "sql-differs-exact",
        [old("a", "x > 0")],
        [new("a", "x>0")],
        {"compare_sql": False, "dialect": "generic"},
        [("drop", "a", "sql_differs"), ("add", "a", "sql_differs")],
    ),
    (
        "sql-differs-sqlite",
        [old("a", "x > 0")],
        [new("a", "x > 1")],
        {"compare_sql": True, "dialect": "sqlite"},
        [("drop", "a", "sql_differs"), ("add", "a", "sql_differs")],
    ),
    (
        "sqlite-equivalent-no-result",
        [old("a", "x != 0")],
        [new("a", "X <> 0")],
        {"compare_sql": True, "dialect": "sqlite"},
        [],
    ),
    (
        "non-sqlite-dialect-stays-exact",
        [old("a", "x != 0")],
        [new("a", "x <> 0")],
        {"compare_sql": True, "dialect": "generic"},
        [("drop", "a", "sql_differs"), ("add", "a", "sql_differs")],
    ),
    (
        "callback-true-equal-sql",
        [old("a", "same")],
        [new("a", "same")],
        {"compare_checks": lambda *args: True},
        [("drop", "a", "callback"), ("add", "a", "callback")],
    ),
    (
        "callback-true-differing-sql-is-still-callback",
        [old("a", "one")],
        [new("a", "two")],
        {"compare_checks": lambda *args: True},
        [("drop", "a", "callback"), ("add", "a", "callback")],
    ),
    (
        "callback-false-forces-equal",
        [old("a", "one")],
        [new("a", "two")],
        {"compare_checks": lambda *args: False},
        [],
    ),
    (
        "callback-none-delegates-to-sql",
        [old("a", "one")],
        [new("a", "two")],
        {"compare_checks": lambda *args: None},
        [("drop", "a", "sql_differs"), ("add", "a", "sql_differs")],
    ),
    (
        "callback-none-delegates-equal-sql",
        [old("a", "one")],
        [new("a", "one")],
        {"compare_checks": lambda *args: None},
        [],
    ),
    (
        "compare-checks-false-only-one-sided",
        [old("a", "one"), old("gone", "1")],
        [new("a", "two"), new("fresh", "1")],
        {"compare_checks": False},
        [("add", "fresh", "missing_in_reflected"), ("drop", "gone", "missing_in_metadata")],
    ),
    (
        "normalized-pair-keeps-original-names",
        [old("CK_A", "one")],
        [new("ck_a", "two")],
        {"name_normalizer": str.casefold},
        [("add", "ck_a", "sql_differs"), ("drop", "CK_A", "sql_differs")],
    ),
    (
        "mixed",
        [old("a", "1"), old("b", "old"), old("c", "same"), old("gone", "9")],
        [new("a", "1"), new("b", "new"), new("c", "same"), new("fresh", "8")],
        {"compare_checks": lambda ctx, left, right: True if left.name == "c" else None},
        [
            ("drop", "b", "sql_differs"),
            ("add", "b", "sql_differs"),
            ("drop", "c", "callback"),
            ("add", "c", "callback"),
            ("add", "fresh", "missing_in_reflected"),
            ("drop", "gone", "missing_in_metadata"),
        ],
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_reason_matches_the_code_path(case):
    from constraint_compare import compare

    _, reflected, metadata, options, expected = case
    explained = compare(reflected, metadata, explain=True, **options)
    got = brief(explained)
    key = lambda item: (item[1], 0 if item[0] == "drop" else 1)
    assert sorted(got, key=key) == sorted(expected, key=key)
    for result in explained:
        assert set(result) == CANONICAL_KEYS | {"reason"}


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_explain_does_not_change_the_canonical_results(case):
    from constraint_compare import compare

    _, reflected, metadata, options, _ = case
    plain = compare(reflected, metadata, **options)
    assert strip(compare(reflected, metadata, explain=True, **options)) == plain
    assert compare(reflected, metadata, explain=False, **options) == plain
    for result in plain:
        assert set(result) == CANONICAL_KEYS


def test_sort_order_is_the_published_canonical_order():
    from constraint_compare import compare

    reflected = [old("z", "1"), old("b", "old", table="t2", schema="s"), old("a", "1", table="t0")]
    metadata = [new("b", "new", table="t2", schema="s"), new("m", "1")]
    results = compare(reflected, metadata, explain=True)
    keys = [(r["schema"] or "", r["table"], r["name"], 0 if r["action"] == "drop" else 1) for r in results]
    assert keys == sorted(keys)
    assert all("reason" in r for r in results)


def test_empty_inputs_return_empty_list_in_both_modes():
    from constraint_compare import compare

    assert compare([], [], explain=True) == []
    assert compare([], [], explain=False) == []


def test_every_result_is_a_fresh_mapping_per_call():
    from constraint_compare import compare

    reflected, metadata = [old("a", "1")], []
    first = compare(reflected, metadata, explain=True)
    first[0]["reason"] = "tampered"
    assert compare(reflected, metadata, explain=True)[0]["reason"] == "missing_in_metadata"
    assert reflected[0].sql == "1"


@pytest.mark.parametrize("bad", [0, 1, "yes", "True", None, [], object()])
def test_explain_must_be_a_bool(bad):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [], explain=bad)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "2")], explain=bad)


def test_published_validation_still_applies_with_explain():
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [new("x", "1"), new("x", "2")], explain=True)
    with pytest.raises(ConstraintCompareError):
        compare([], [old("x", "1")], explain=True)
    with pytest.raises(ConstraintCompareError):
        compare([], [new("CK", "1"), new("ck", "2")], name_normalizer=str.casefold, explain=True)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "2")], compare_checks=lambda *args: 1, explain=True)
    with pytest.raises(ConstraintCompareError):
        compare([], [], compare_checks="yes", explain=True)
