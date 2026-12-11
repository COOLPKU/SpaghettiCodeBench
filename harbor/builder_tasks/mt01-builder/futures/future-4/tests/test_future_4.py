"""Future 4: sql_normalizer runs before every matched-pair SQL comparison."""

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


def replacement(name, old_sql, new_sql):
    return [res("drop", name, old_sql), res("add", name, new_sql)]


class Hook:
    """Strips a trailing ' NOT VALID' marker and records every argument."""

    def __init__(self, result=None):
        self.calls = []
        self.result = result

    def __call__(self, sql):
        self.calls.append(sql)
        if self.result is not None:
            return self.result(sql)
        return sql.replace(" NOT VALID", "")


# (id, reflected, metadata, options, expected results)
CASES = [
    (
        "exact-equal-after-hook",
        [old("a", "x > 0 NOT VALID")],
        [new("a", "x > 0")],
        {"compare_sql": True, "dialect": "generic"},
        [],
    ),
    (
        "exact-still-differs-after-hook",
        [old("a", "x > 0 NOT VALID")],
        [new("a", "X > 0")],
        {"compare_sql": True, "dialect": "generic"},
        replacement("a", "x > 0 NOT VALID", "X > 0"),
    ),
    (
        "generic-dialect-never-uses-sqlite-tokens",
        [old("a", "x != 0 NOT VALID")],
        [new("a", "x <> 0")],
        {"compare_sql": True, "dialect": "generic"},
        replacement("a", "x != 0 NOT VALID", "x <> 0"),
    ),
    (
        "sqlite-tokens-apply-after-hook",
        [old("a", "X != 0 NOT VALID")],
        [new("a", "x <> 0")],
        {"compare_sql": True, "dialect": "sqlite"},
        [],
    ),
    (
        "sqlite-still-differs-after-hook",
        [old("a", "x != 0 NOT VALID")],
        [new("a", "x != 1")],
        {"compare_sql": True, "dialect": "sqlite"},
        replacement("a", "x != 0 NOT VALID", "x != 1"),
    ),
    (
        "normalized-name-pair",
        [old("CK_A", "x > 0 NOT VALID")],
        [new("ck_a", "x > 0")],
        {"compare_sql": True, "dialect": "generic", "name_normalizer": str.casefold},
        [],
    ),
    (
        "callback-none-delegates-to-hooked-comparison",
        [old("a", "x > 0 NOT VALID")],
        [new("a", "x > 0")],
        {"compare_sql": True, "dialect": "generic", "compare_checks": lambda *args: None},
        [],
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_hook_decides_matched_pair_comparison(case):
    from constraint_compare import compare

    _, reflected, metadata, options, expected = case
    hook = Hook()
    got = compare(reflected, metadata, sql_normalizer=hook, **options)
    key = lambda r: (r["schema"] or "", r["table"], r["name"], 0 if r["action"] == "drop" else 1)
    assert got == sorted(expected, key=key)
    assert set(hook.calls) <= {r.sql for r in reflected + metadata}
    assert hook.calls, "the hook must run for a matched pair that reaches SQL comparison"


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_without_hook_marker_makes_the_pair_differ(case):
    from constraint_compare import compare

    _, reflected, metadata, options, _ = case
    got = compare(reflected, metadata, sql_normalizer=None, **options)
    assert got == compare(reflected, metadata, **options)
    assert any(r["action"] == "drop" for r in got)


def test_hook_called_with_each_records_own_sql():
    from constraint_compare import compare

    hook = Hook()
    compare([old("a", "left NOT VALID")], [new("a", "right")], compare_sql=True, dialect="generic", sql_normalizer=hook)
    assert sorted(set(hook.calls)) == ["left NOT VALID", "right"]


def test_original_sql_is_preserved_in_results_and_callback_arguments():
    from constraint_compare import compare

    reflected = old("a", "x > 0 NOT VALID")
    metadata = new("a", "x > 1 NOT VALID")
    seen = []

    def callback(context, left, right):
        seen.append((left.sql, right.sql))
        return None

    got = compare(
        [reflected],
        [metadata],
        compare_checks=callback,
        compare_sql=True,
        dialect="generic",
        sql_normalizer=Hook(),
    )
    assert got == replacement("a", "x > 0 NOT VALID", "x > 1 NOT VALID")
    assert seen == [("x > 0 NOT VALID", "x > 1 NOT VALID")]
    assert reflected.sql == "x > 0 NOT VALID" and metadata.sql == "x > 1 NOT VALID"


@pytest.mark.parametrize("dialect", ["generic", "sqlite"])
def test_hook_is_never_called_when_compare_sql_is_false(dialect):
    from constraint_compare import compare

    hook = Hook()
    got = compare(
        [old("a", "x > 0 NOT VALID")],
        [new("a", "x > 0")],
        compare_sql=False,
        dialect=dialect,
        sql_normalizer=hook,
    )
    assert hook.calls == []
    assert got == replacement("a", "x > 0 NOT VALID", "x > 0")


@pytest.mark.parametrize("dialect", ["generic", "sqlite"])
def test_hook_is_never_called_for_one_sided_records(dialect):
    from constraint_compare import compare

    hook = Hook()
    got = compare(
        [old("gone", "1 NOT VALID")],
        [new("fresh", "2 NOT VALID")],
        compare_sql=True,
        dialect=dialect,
        sql_normalizer=hook,
    )
    assert hook.calls == []
    assert [(r["action"], r["name"], r["sql"]) for r in got] == [
        ("add", "fresh", "2 NOT VALID"),
        ("drop", "gone", "1 NOT VALID"),
    ]


@pytest.mark.parametrize("dialect", ["generic", "sqlite"])
def test_hook_is_never_called_when_matching_is_skipped(dialect):
    from constraint_compare import compare

    hook = Hook()
    got = compare(
        [old("a", "x NOT VALID"), old("gone", "1")],
        [new("a", "y"), new("fresh", "2")],
        compare_checks=False,
        compare_sql=True,
        dialect=dialect,
        sql_normalizer=hook,
    )
    assert hook.calls == []
    assert [r["name"] for r in got] == ["fresh", "gone"]


@pytest.mark.parametrize("decision,expected_actions", [(True, ["drop", "add"]), (False, [])])
def test_callback_true_and_false_bypass_the_hook(decision, expected_actions):
    from constraint_compare import compare

    hook = Hook()
    got = compare(
        [old("a", "x > 0 NOT VALID")],
        [new("a", "x > 0")],
        compare_checks=lambda *args: decision,
        compare_sql=True,
        dialect="generic",
        sql_normalizer=hook,
    )
    assert hook.calls == []
    assert [r["action"] for r in got] == expected_actions


@pytest.mark.parametrize("bad", [None, 5, b"x > 0", ["x"], True])
@pytest.mark.parametrize("dialect", ["generic", "sqlite"])
def test_non_string_hook_result_raises_when_the_hook_is_called(bad, dialect):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare(
            [old("a", "x > 0")],
            [new("a", "x > 0")],
            compare_sql=True,
            dialect=dialect,
            sql_normalizer=lambda sql: bad,
        )


@pytest.mark.parametrize("bad", [None, 5, b"x"])
def test_non_string_result_is_ignored_where_the_hook_does_not_run(bad):
    from constraint_compare import compare

    not_called = lambda sql: bad
    assert compare([old("a", "1")], [new("a", "1")], compare_sql=False, sql_normalizer=not_called) == []
    assert compare([old("a", "1")], [new("a", "1")], compare_checks=lambda *args: False, compare_sql=True, sql_normalizer=not_called) == []
    assert len(compare([], [new("a", "1")], compare_sql=True, sql_normalizer=not_called)) == 1


@pytest.mark.parametrize("value", [1, "strip", {"a": "b"}, object(), True])
def test_option_must_be_none_or_callable(value):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [], sql_normalizer=value)


@pytest.mark.parametrize("dialect", ["generic", "sqlite"])
def test_hook_exceptions_propagate_unchanged(dialect):
    from constraint_compare import compare

    def boom(sql):
        raise RuntimeError("sql boom")

    with pytest.raises(RuntimeError, match="sql boom"):
        compare([old("a", "1")], [new("a", "1")], compare_sql=True, dialect=dialect, sql_normalizer=boom)


def test_validation_and_ordering_are_unchanged_with_a_hook():
    from constraint_compare import ConstraintCompareError, compare

    hook = Hook()
    with pytest.raises(ConstraintCompareError):
        compare([], [old("a", "1")], compare_sql=True, sql_normalizer=hook)
    with pytest.raises(ConstraintCompareError):
        compare([], [new("a", "1"), new("a", "2")], compare_sql=True, sql_normalizer=hook)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "2")], compare_checks=lambda *args: 1, compare_sql=True, sql_normalizer=hook)
    reflected = [old("z", "1 NOT VALID"), old("b", "2")]
    metadata = [new("z", "9"), new("b", "2 NOT VALID")]
    got = compare(reflected, metadata, compare_sql=True, dialect="generic", sql_normalizer=hook)
    assert got == replacement("z", "1 NOT VALID", "9")
    assert compare(list(reversed(reflected)), list(reversed(metadata)), compare_sql=True, dialect="generic", sql_normalizer=Hook()) == got
