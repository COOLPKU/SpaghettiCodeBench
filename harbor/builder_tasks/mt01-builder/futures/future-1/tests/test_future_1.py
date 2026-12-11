"""Future 1: schema_normalizer rewrites the schema part of every lookup key."""

import pytest


def rec(name, sql, table="t", schema=None, origin="metadata"):
    from constraint_compare import ConstraintRecord

    return ConstraintRecord(name, sql, table, schema, origin)


def old(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "reflected")


def new(name, sql, table="t", schema=None):
    return rec(name, sql, table, schema, "metadata")


def fold_main(schema):
    return None if schema in (None, "main") else schema


def sort_key(result):
    return (result["schema"] or "", result["table"], result["name"], 0 if result["action"] == "drop" else 1)


def as_set(results):
    return {(r["action"], r["schema"], r["table"], r["name"], r["sql"]) for r in results}


def assert_published_order(results):
    assert [sort_key(r) for r in results] == sorted(sort_key(r) for r in results)


def run(reflected, metadata, **options):
    from constraint_compare import compare

    return compare(reflected, metadata, schema_normalizer=fold_main, **options)


def test_default_preserves_canonical_matching():
    from constraint_compare import compare

    reflected = [old("a", "1", schema="main")]
    metadata = [new("a", "1")]
    canonical = compare(reflected, metadata)
    assert compare(reflected, metadata, schema_normalizer=None) == canonical
    assert as_set(canonical) == {
        ("drop", "main", "t", "a", "1"),
        ("add", None, "t", "a", "1"),
    }


def test_equal_sql_matches_across_schema_spellings():
    assert run([old("a", "x > 0", schema="main")], [new("a", "x > 0")]) == []
    assert run([old("a", "x > 0")], [new("a", "x > 0", schema="main")]) == []


def test_differing_sql_replacement_keeps_original_schemas():
    results = run([old("a", "old", schema="main")], [new("a", "new")])
    assert as_set(results) == {
        ("drop", "main", "t", "a", "old"),
        ("add", None, "t", "a", "new"),
    }
    assert len(results) == 2
    assert_published_order(results)


def test_one_sided_records_keep_original_schema_and_are_not_matched_by_other_schemas():
    results = run([old("a", "1", schema="other")], [new("a", "1")])
    assert as_set(results) == {("drop", "other", "t", "a", "1"), ("add", None, "t", "a", "1")}
    assert_published_order(results)

    only_old = run([old("a", "1", schema="main")], [])
    assert only_old == [{"action": "drop", "schema": "main", "table": "t", "name": "a", "sql": "1"}]
    only_new = run([], [new("a", "1", schema="main")])
    assert only_new == [{"action": "add", "schema": "main", "table": "t", "name": "a", "sql": "1"}]


def test_table_part_is_never_normalized():
    results = run([old("a", "1", table="t1", schema="main")], [new("a", "1", table="t2")])
    assert as_set(results) == {("drop", "main", "t1", "a", "1"), ("add", None, "t2", "a", "1")}


@pytest.mark.parametrize(
    "dialect,expected_actions",
    [("sqlite", []), ("generic", ["drop", "add"])],
)
def test_sql_comparison_policy_applies_to_normalized_pairs(dialect, expected_actions):
    results = run(
        [old("a", "amount != 0", schema="main")],
        [new("a", "amount <> 0")],
        compare_sql=True,
        dialect=dialect,
    )
    assert sorted(r["action"] for r in results) == sorted(expected_actions)


def test_compare_checks_false_skips_normalized_pairs_but_keeps_one_sided_records():
    results = run(
        [old("a", "old", schema="main"), old("gone", "1", schema="main")],
        [new("a", "new"), new("fresh", "2")],
        compare_checks=False,
    )
    assert as_set(results) == {
        ("drop", "main", "t", "gone", "1"),
        ("add", None, "t", "fresh", "2"),
    }


@pytest.mark.parametrize(
    "decision,expected",
    [(True, {"drop", "add"}), (False, set()), (None, set())],
)
def test_callback_runs_for_normalized_pair_with_original_arguments(decision, expected):
    reflected = old("a", "same", schema="main")
    metadata = new("a", "same")
    seen = []

    def callback(context, left, right):
        seen.append((context.schema, context.table, left is reflected, right is metadata))
        return decision

    results = run([reflected], [metadata], compare_checks=callback)
    assert seen == [("main", "t", True, True)]
    assert {r["action"] for r in results} == expected
    assert_published_order(results)


def test_callback_is_not_invoked_for_one_sided_or_different_schema_records():
    calls = []
    results = run(
        [old("a", "1", schema="other")],
        [new("a", "1")],
        compare_checks=lambda *args: calls.append(args) or None,
    )
    assert calls == []
    assert len(results) == 2


def test_invalid_callback_return_still_rejected_on_normalized_pair():
    from constraint_compare import ConstraintCompareError

    with pytest.raises(ConstraintCompareError):
        run([old("a", "1", schema="main")], [new("a", "1")], compare_checks=lambda *args: 1)


def test_composes_with_name_normalizer_and_keeps_original_names():
    results = run(
        [old("CK_A", "old", schema="main")],
        [new("ck_a", "new")],
        name_normalizer=str.casefold,
    )
    assert as_set(results) == {
        ("drop", "main", "t", "CK_A", "old"),
        ("add", None, "t", "ck_a", "new"),
    }
    assert_published_order(results)


def test_many_records_are_matched_independently():
    reflected = [
        old("a", "1", schema="main"),
        old("b", "old", schema="main"),
        old("c", "3", schema="aux"),
        old("only_old", "9", schema="main"),
    ]
    metadata = [
        new("a", "1"),
        new("b", "new"),
        new("c", "3", schema="aux"),
        new("only_new", "8"),
    ]
    expected = {
        ("drop", "main", "t", "b", "old"),
        ("add", None, "t", "b", "new"),
        ("drop", "main", "t", "only_old", "9"),
        ("add", None, "t", "only_new", "8"),
    }
    results = run(reflected, metadata)
    assert as_set(results) == expected
    assert len(results) == 4
    assert_published_order(results)
    assert as_set(run(list(reversed(reflected)), list(reversed(metadata)))) == expected


@pytest.mark.parametrize("source", ["reflected", "metadata"])
def test_normalized_key_collision_within_one_source_is_rejected(source):
    from constraint_compare import ConstraintCompareError, compare

    make = old if source == "reflected" else new
    records = [make("a", "1"), make("a", "2", schema="main")]
    args = (records, []) if source == "reflected" else ([], records)
    with pytest.raises(ConstraintCompareError):
        run(*args)
    # The two schema spellings are distinct keys without the normalizer.
    assert len(compare(*args)) == 2


def test_same_key_in_both_sources_is_a_match_not_a_collision():
    assert run([old("a", "1", schema="main")], [new("a", "1", schema="main")]) == []
    assert run([old("a", "1")], [new("a", "1", schema="main")]) == []


def test_collision_check_also_applies_when_matching_is_skipped():
    from constraint_compare import ConstraintCompareError

    with pytest.raises(ConstraintCompareError):
        run([], [new("a", "1"), new("a", "2", schema="main")], compare_checks=False)


def test_normalizer_receives_every_schema_of_both_sources_including_none():
    seen = []

    def spy(schema):
        seen.append(schema)
        return schema

    run_with = __import__("constraint_compare").compare
    run_with(
        [old("a", "1", schema="r_only"), old("b", "1")],
        [new("c", "1", schema="m_only")],
        schema_normalizer=spy,
    )
    assert set(seen) == {"r_only", None, "m_only"}


@pytest.mark.parametrize("value", [1, "main", {"main": None}, object(), True])
def test_option_must_be_none_or_callable(value):
    from constraint_compare import ConstraintCompareError, compare

    with pytest.raises(ConstraintCompareError):
        compare([], [], schema_normalizer=value)


@pytest.mark.parametrize("bad", [5, "", b"main", ["main"], True])
@pytest.mark.parametrize("shape", ["matched", "reflected_only", "metadata_only"])
def test_invalid_normalizer_results_raise_for_every_record_shape(bad, shape):
    from constraint_compare import ConstraintCompareError, compare

    if shape == "matched":
        reflected, metadata = [old("a", "1", schema="main")], [new("a", "1", schema="main")]
    elif shape == "reflected_only":
        reflected, metadata = [old("a", "1", schema="main")], []
    else:
        reflected, metadata = [], [new("a", "1", schema="main")]
    with pytest.raises(ConstraintCompareError):
        compare(reflected, metadata, schema_normalizer=lambda schema: bad)


def test_invalid_result_for_only_the_metadata_source_is_still_rejected():
    from constraint_compare import ConstraintCompareError, compare

    def picky(schema):
        return 7 if schema == "bad" else schema

    with pytest.raises(ConstraintCompareError):
        compare([old("a", "1")], [new("b", "1", schema="bad")], schema_normalizer=picky)


def test_none_and_string_results_are_both_valid():
    from constraint_compare import compare

    assert compare([old("a", "1", schema="x")], [new("a", "1", schema="y")], schema_normalizer=lambda schema: "same") == []
    assert compare([old("a", "1", schema="x")], [new("a", "1", schema="y")], schema_normalizer=lambda schema: None) == []


def test_normalizer_exceptions_propagate_unchanged():
    from constraint_compare import compare

    def boom(schema):
        raise RuntimeError("schema boom")

    with pytest.raises(RuntimeError, match="schema boom"):
        compare([old("a", "1")], [new("a", "1")], schema_normalizer=boom)


def test_inputs_are_not_mutated_and_records_are_original_objects():
    reflected = [old("a", "1", schema="main")]
    metadata = [new("a", "2")]
    before = (list(reflected), list(metadata), reflected[0], metadata[0])
    results = run(reflected, metadata)
    assert (reflected, metadata, reflected[0], metadata[0]) == before
    assert reflected[0].schema == "main" and metadata[0].schema is None
    assert len(results) == 2


def test_published_origin_validation_still_applies():
    from constraint_compare import ConstraintCompareError

    with pytest.raises(ConstraintCompareError):
        run([new("a", "1")], [])
    with pytest.raises(ConstraintCompareError):
        run([], [old("a", "1")])
