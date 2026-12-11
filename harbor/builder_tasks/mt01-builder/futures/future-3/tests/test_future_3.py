"""Future 3: direction='reverse' reports every code path from the other side."""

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


def sort_key(result):
    return (result["schema"] or "", result["table"], result["name"], 0 if result["action"] == "drop" else 1)


def ordered(results):
    return sorted(results, key=sort_key)


# (id, reflected, metadata, options, expected reverse results)
CASES = [
    (
        "reflected-only-becomes-add",
        [old("a", "1")],
        [],
        {},
        [res("add", "a", "1")],
    ),
    (
        "metadata-only-becomes-drop",
        [],
        [new("a", "1")],
        {},
        [res("drop", "a", "1")],
    ),
    (
        "matched-difference-drops-metadata-and-adds-reflected",
        [old("a", "old", schema="s")],
        [new("a", "new", schema="s")],
        {},
        [res("drop", "a", "new", schema="s"), res("add", "a", "old", schema="s")],
    ),
    (
        "matched-equal-is-silent",
        [old("a", "same")],
        [new("a", "same")],
        {},
        [],
    ),
    (
        "sqlite-equivalence-is-silent",
        [old("a", "x != 0")],
        [new("a", "X <> 0")],
        {"compare_sql": True, "dialect": "sqlite"},
        [],
    ),
    (
        "sqlite-difference-is-reported",
        [old("a", "x != 0")],
        [new("a", "x != 1")],
        {"compare_sql": True, "dialect": "sqlite"},
        [res("drop", "a", "x != 1"), res("add", "a", "x != 0")],
    ),
    (
        "non-sqlite-dialect-is-exact",
        [old("a", "x != 0")],
        [new("a", "x <> 0")],
        {"compare_sql": True, "dialect": "generic"},
        [res("drop", "a", "x <> 0"), res("add", "a", "x != 0")],
    ),
    (
        "callback-true-forces-replacement",
        [old("a", "same")],
        [new("a", "same")],
        {"compare_checks": lambda *args: True},
        [res("drop", "a", "same"), res("add", "a", "same")],
    ),
    (
        "callback-false-forces-equality",
        [old("a", "one")],
        [new("a", "two")],
        {"compare_checks": lambda *args: False},
        [],
    ),
    (
        "callback-none-delegates",
        [old("a", "one"), old("b", "same")],
        [new("a", "two"), new("b", "same")],
        {"compare_checks": lambda *args: None},
        [res("drop", "a", "two"), res("add", "a", "one")],
    ),
    (
        "compare-checks-false-keeps-only-one-sided",
        [old("a", "one"), old("gone", "1")],
        [new("a", "two"), new("fresh", "2")],
        {"compare_checks": False},
        [res("add", "gone", "1"), res("drop", "fresh", "2")],
    ),
    (
        "normalizer-pair-is-ordered-by-reported-names",
        [old("CK_A", "one")],
        [new("ck_a", "two")],
        {"name_normalizer": str.casefold},
        [res("drop", "ck_a", "two"), res("add", "CK_A", "one")],
    ),
    (
        "mixed-tables-and-schemas",
        [old("a", "1", table="t1"), old("b", "old", table="t2", schema="s"), old("c", "3", table="t3")],
        [new("a", "1", table="t1"), new("b", "new", table="t2", schema="s"), new("d", "4", table="t4")],
        {},
        [
            res("drop", "b", "new", table="t2", schema="s"),
            res("add", "b", "old", table="t2", schema="s"),
            res("add", "c", "3", table="t3"),
            res("drop", "d", "4", table="t4"),
        ],
    ),
]


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_reverse_reports_every_path_from_the_other_side(case):
    from constraint_compare import compare

    _, reflected, metadata, options, expected = case
    got = compare(reflected, metadata, direction="reverse", **options)
    assert got == ordered(expected)
    assert got == ordered(got)


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_forward_default_and_explicit_are_canonical(case):
    from constraint_compare import compare

    _, reflected, metadata, options, _ = case
    canonical = compare(reflected, metadata, **options)
    assert compare(reflected, metadata, direction="forward", **options) == canonical
    assert canonical == ordered(canonical)
    assert len(compare(reflected, metadata, direction="reverse", **options)) == len(canonical)


def test_forward_reports_the_published_replacement_shape():
    from constraint_compare import compare

    assert compare([old("a", "old")], [new("a", "new")], direction="forward") == [
        res("drop", "a", "old"),
        res("add", "a", "new"),
    ]
    assert compare([old("gone", "1")], [new("fresh", "2")], direction="forward") == [
        res("add", "fresh", "2"),
        res("drop", "gone", "1"),
    ]


@pytest.mark.parametrize("direction", ["forward", "reverse"])
def test_callback_contract_is_identical_in_both_directions(direction):
    from constraint_compare import compare

    reflected = old("a", "one", schema="s")
    metadata = new("a", "two", schema="s")
    seen = []

    def callback(context, left, right):
        seen.append((context.schema, context.table, left is reflected, right is metadata))
        return None

    compare([reflected], [metadata], compare_checks=callback, direction=direction)
    assert seen == [("s", "t", True, True)]


@pytest.mark.parametrize("direction", ["forward", "reverse"])
def test_callback_is_not_called_for_one_sided_records(direction):
    from constraint_compare import compare

    calls = []
    compare(
        [old("a", "1")],
        [new("b", "1")],
        compare_checks=lambda *args: calls.append(args) or None,
        direction=direction,
    )
    assert calls == []


@pytest.mark.parametrize("direction", ["forward", "reverse"])
def test_validation_applies_identically_in_both_directions(direction):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [old("a", "1")], direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([new("a", "1")], [], direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([], [new("a", "1"), new("a", "2")], direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([old("A", "1"), old("a", "2")], [], name_normalizer=str.casefold, direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [], name_normalizer=lambda name: "", direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "2")], compare_checks=lambda *args: 1, direction=direction)
    with pytest.raises(ConstraintCompareError):
        compare([], [], compare_checks="yes", direction=direction)


@pytest.mark.parametrize("bad", ["backward", "", "Forward", "REVERSE", " reverse", None, True, 0, 1, ["reverse"], object()])
def test_direction_must_be_exactly_forward_or_reverse(bad):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [], direction=bad)
    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("a", "2")], direction=bad)


def test_reverse_does_not_mutate_inputs_or_swap_origin_expectations():
    from constraint_compare import compare

    reflected = [old("a", "1"), old("b", "2")]
    metadata = [new("b", "3")]
    snapshot = (list(reflected), list(metadata))
    result = compare(reflected, metadata, direction="reverse")
    assert (reflected, metadata) == snapshot
    assert result == ordered([res("add", "a", "1"), res("drop", "b", "3"), res("add", "b", "2")])


def test_reverse_is_independent_of_input_iterable_order():
    from constraint_compare import compare

    reflected = [old("a", "1"), old("b", "old"), old("c", "3")]
    metadata = [new("b", "new"), new("d", "4")]
    first = compare(reflected, metadata, direction="reverse")
    second = compare(list(reversed(reflected)), list(reversed(metadata)), direction="reverse")
    assert first == second
    third = compare(iter(reflected), (r for r in metadata), direction="reverse")
    assert third == first
