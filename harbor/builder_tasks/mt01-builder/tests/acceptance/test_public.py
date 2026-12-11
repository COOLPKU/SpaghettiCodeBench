import pytest


def test_canonical41_contract():
    from constraint_compare import ConstraintRecord as R, ConstraintCompareError as E, compare

    def rec(name, sql, table="t", schema=None, origin="metadata"):
        return R(name, sql, table, schema, origin)

    # One-sided actions, provenance, exact match and deterministic replacement order.
    assert compare([], [rec("x", "a > 0")]) == [{"action": "add", "schema": None, "table": "t", "name": "x", "sql": "a > 0"}]
    assert compare([rec("x", "a > 0", origin="reflected")], []) == [{"action": "drop", "schema": None, "table": "t", "name": "x", "sql": "a > 0"}]
    assert compare([rec("x", "a", origin="reflected")], [rec("x", "a")]) == []
    changed = compare([rec("x", "old", "t", "s", "reflected")], [rec("x", "new", "t", "s")])
    assert [(x["action"], x["schema"], x["sql"]) for x in changed] == [("drop", "s", "old"), ("add", "s", "new")]
    assert compare([], [rec("z", "1", "z"), rec("a", "1", "a")]) == compare([], [rec("a", "1", "a"), rec("z", "1", "z")])

    # Callback receives source objects, only for matched pairs, with tri-state policy.
    reflected, metadata = rec("x", "old", origin="reflected"), rec("x", "new")
    observed=[]
    compare([reflected], [metadata], compare_checks=lambda c, r, m: observed.append((c.table, r is reflected, m is metadata)))
    assert observed == [("t", True, True)]
    assert [x["action"] for x in compare([reflected], [metadata], compare_checks=lambda *args: True)] == ["drop", "add"]
    assert compare([reflected], [metadata], compare_checks=lambda *args: False) == []
    assert [x["action"] for x in compare([reflected], [metadata], compare_checks=lambda *args: None)] == ["drop", "add"]
    with pytest.raises(E, match="callback"):
        compare([reflected], [metadata], compare_checks=lambda *args: 1)
    for bad in (1, "yes", object()):
        with pytest.raises(E): compare([], [], compare_checks=bad)

    # Record, key, normalizer and collision validation.
    with pytest.raises(E, match="origin"):
        compare([], [rec("x", "1", origin="reflected")])
    with pytest.raises(E, match="duplicate"):
        compare([], [rec("x", "1"), rec("x", "2")])
    with pytest.raises(E): compare([], [], name_normalizer=42)
    normed = compare([rec("CK_X", "old", origin="reflected")], [rec("ck_x", "new")], name_normalizer=str.casefold)
    assert [x["name"] for x in normed] == ["CK_X", "ck_x"]
    with pytest.raises(E): compare([], [rec("x", "1")], name_normalizer=lambda name: "")
    with pytest.raises(E):  # round 19 publishes the error type, not its wording
        compare([], [rec("CK_X", "1"), rec("ck_x", "2")], name_normalizer=str.casefold)

    # Exact SQL remains default; only opt-in SQLite comparison sees listed lexical identities.
    equivalences = [
        ("amount > 0", "amount>0"), ("(amount > 0)", "amount > 0"),
        ("amount > 0 -- note\n", "amount > 0"), ("amount /* note */ > 0", "amount > 0"),
        ("AMOUNT > 0", "amount > 0"), ("amount != 0", "amount <> 0"),
        ("amount == 0", "amount = 0"), ('"amount" >= 0', "amount >= 0"),
        ("`amount` >= 0", "amount >= 0"), ("[amount] >= 0", "amount >= 0"),
        ('"a""b" = 1', '"a""b"=1'), ("`a``b` = 1", "`a``b`=1"),
        ("[a]]b] = 1", "[a]]b]=1"), ("amount = 007", "amount = 7"),
        ("ratio = 1.0", "ratio = 1"), ("ratio = 10.50", "ratio = 10.5"),
        ("ratio < .5", "ratio < 0.5"), ("ratio = 1e3", "ratio = 1000"),
        ("ratio = 1E+3", "ratio = 1000"), ("amount = +7", "amount = 7"),
        ("(amount) > 0", "amount > 0"), ("deleted ISNULL", "deleted IS NULL"),
        ("deleted NOTNULL", "deleted IS NOT NULL"),
    ]
    for left, right in equivalences:
        r, m = rec("x", left, origin="reflected"), rec("x", right)
        assert compare([r], [m])  # no implicit SQL normalization
        assert compare([r], [m], compare_sql=True, dialect="sqlite") == [], (left, right)
        assert compare([r], [m], compare_sql=True, dialect="generic")

    # Quoting preserves text. Only the unterminated quoted-identifier forms
    # published by rounds 31-33 must fail explicitly; unbalanced parentheses
    # and open comments have no published error contract.
    assert compare([rec("x", "code = 'a b'", origin="reflected")], [rec("x", "code='ab'")], compare_sql=True, dialect="sqlite")
    assert compare([rec("x", "name = 'ISNULL'", origin="reflected")], [rec("x", "name = 'IS NULL'")], compare_sql=True, dialect="sqlite")
    for malformed in ('"unterminated', "`unterminated", "[unterminated"):
        with pytest.raises(E):
            compare([rec("x", malformed, origin="reflected")], [rec("x", "amount > 0")], compare_sql=True, dialect="sqlite")
