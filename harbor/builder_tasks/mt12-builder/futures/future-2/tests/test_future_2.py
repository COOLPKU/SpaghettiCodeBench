"""Future 2: from_mapping converts nested models inside list/dict/Optional annotations."""

import copy
import dataclasses
import typing

import fieldwire


def models():
    @dataclasses.dataclass
    class Leaf:
        leaf_id: int = dataclasses.field(metadata={"encode_name": "leafId"})
        label: str = ""

    @dataclasses.dataclass
    class Other:
        other_id: int

    @fieldwire.wire(rename="camel")
    @dataclasses.dataclass
    class Outer:
        outer_id: int
        direct: Leaf = None
        leaf_list: list[Leaf] = dataclasses.field(default_factory=list)
        leaf_map: dict[str, Leaf] = dataclasses.field(default_factory=dict)
        maybe_leaf: typing.Optional[Leaf] = None
        pipe_leaf: Leaf | None = None
        grid: dict[str, list[Leaf]] = dataclasses.field(default_factory=dict)
        opt_list: list[typing.Optional[Leaf]] = dataclasses.field(default_factory=list)
        names: list[str] = dataclasses.field(default_factory=list)
        scores: dict[str, int] = dataclasses.field(default_factory=dict)
        either: typing.Union[Leaf, Other, None] = None

    return Leaf, Other, Outer


# Python field name -> encoded name for Outer (camel style) and Leaf (leafId alias).
OUTER_ENC = {
    "outer_id": "outerId",
    "direct": "direct",
    "leaf_list": "leafList",
    "leaf_map": "leafMap",
    "maybe_leaf": "maybeLeaf",
    "pipe_leaf": "pipeLeaf",
    "grid": "grid",
    "opt_list": "optList",
    "names": "names",
    "scores": "scores",
    "either": "either",
}
MODEL_FIELDS = ("direct", "leaf_list", "leaf_map", "maybe_leaf", "pipe_leaf", "grid", "opt_list")


def leaf_payload(encoded, leaf_id, label, **extra):
    return {("leafId" if encoded else "leaf_id"): leaf_id, "label": label, **extra}


def outer_payload(encoded, **leaf_extra):
    def leaf(i, label):
        return leaf_payload(encoded, i, label, **leaf_extra)

    payload = {
        "outer_id": 1,
        "direct": leaf(10, "d"),
        "leaf_list": [leaf(11, "a"), leaf(12, "b")],
        "leaf_map": {"zeta": leaf(13, "z"), "alpha": leaf(14, "y")},
        "maybe_leaf": leaf(15, "m"),
        "pipe_leaf": leaf(16, "p"),
        "grid": {"r1": [leaf(17, "g1"), leaf(18, "g2")], "r0": []},
        "opt_list": [leaf(19, "o"), None],
        "names": ["n1", "n2"],
        "scores": {"s": 3},
        "either": {"unconverted": True},
    }
    if encoded:
        return {OUTER_ENC[key]: value for key, value in payload.items()}
    return payload


def expected_outer(Leaf, Outer):
    return Outer(
        1,
        direct=Leaf(10, "d"),
        leaf_list=[Leaf(11, "a"), Leaf(12, "b")],
        leaf_map={"zeta": Leaf(13, "z"), "alpha": Leaf(14, "y")},
        maybe_leaf=Leaf(15, "m"),
        pipe_leaf=Leaf(16, "p"),
        grid={"r1": [Leaf(17, "g1"), Leaf(18, "g2")], "r0": []},
        opt_list=[Leaf(19, "o"), None],
        names=["n1", "n2"],
        scores={"s": 3},
        either={"unconverted": True},
    )


def test_every_container_shape_converts_in_both_name_domains():
    from fieldwire import from_mapping

    Leaf, Other, Outer = models()
    for encoded in (False, True):
        for strict in (False, True):
            payload = outer_payload(encoded)
            built = from_mapping(Outer, payload, encoded=encoded, strict=strict)
            assert built == expected_outer(Leaf, Outer), (encoded, strict, built)
            assert isinstance(built.direct, Leaf)
            assert all(isinstance(item, Leaf) for item in built.leaf_list)
            assert list(built.leaf_map) == ["zeta", "alpha"]
            assert all(isinstance(item, Leaf) for item in built.leaf_map.values())
            assert isinstance(built.maybe_leaf, Leaf) and isinstance(built.pipe_leaf, Leaf)
            assert all(isinstance(item, Leaf) for item in built.grid["r1"])
            assert list(built.grid) == ["r1", "r0"]
            assert isinstance(built.opt_list[0], Leaf) and built.opt_list[1] is None
    assert from_mapping(Outer, outer_payload(True), encoded=True) == from_mapping(Outer, outer_payload(False))


def test_round_trip_with_asdict_is_the_python_name_payload():
    from fieldwire import asdict, from_mapping

    Leaf, Other, Outer = models()
    payload = outer_payload(False)
    assert asdict(from_mapping(Outer, payload)) == payload


def test_containers_are_fresh_and_unmatched_values_pass_through():
    from fieldwire import from_mapping

    Leaf, Other, Outer = models()
    payload = outer_payload(False)
    snapshot = copy.deepcopy(payload)
    built = from_mapping(Outer, payload)
    assert payload == snapshot, "input mapping must not be mutated"
    assert built.leaf_list is not payload["leaf_list"]
    assert built.leaf_map is not payload["leaf_map"]
    assert built.grid is not payload["grid"] and built.grid["r0"] is not payload["grid"]["r0"]
    assert built.opt_list is not payload["opt_list"]
    # annotations without a model keep the caller's objects, as before
    assert built.names is payload["names"]
    assert built.scores is payload["scores"]
    # a union with several non-None branches is not converted
    assert built.either is payload["either"]

    extras = ("x", {"leaf_id": 2, "label": "k"}, 7)
    odd = from_mapping(Outer, {"outer_id": 2, "leaf_list": list(extras)})
    assert odd.leaf_list == ["x", Leaf(2, "k"), 7]

    tupled = ({"leaf_id": 1},)
    keep = from_mapping(Outer, {"outer_id": 2, "leaf_list": tupled, "leaf_map": [("a", 1)], "direct": 5})
    assert keep.leaf_list is tupled
    assert keep.leaf_map == [("a", 1)]
    assert keep.direct == 5
    already = Leaf(9, "ready")
    kept = from_mapping(Outer, {"outer_id": 2, "direct": already, "maybe_leaf": None})
    assert kept.direct is already and kept.maybe_leaf is None


def shape_mutators():
    """Replace one nested leaf by `bad(leaf_key_encoded)` in a given container shape."""

    def direct(payload, key, leaf):
        payload[key["direct"]] = leaf

    def in_list(payload, key, leaf):
        payload[key["leaf_list"]] = [leaf]

    def in_map(payload, key, leaf):
        payload[key["leaf_map"]] = {"k": leaf}

    def optional(payload, key, leaf):
        payload[key["maybe_leaf"]] = leaf

    def pipe(payload, key, leaf):
        payload[key["pipe_leaf"]] = leaf

    def grid(payload, key, leaf):
        payload[key["grid"]] = {"row": [leaf]}

    def opt_list(payload, key, leaf):
        payload[key["opt_list"]] = [None, leaf]

    return {
        "direct": direct,
        "list": in_list,
        "dict": in_map,
        "optional": optional,
        "pipe": pipe,
        "dict-of-list": grid,
        "list-of-optional": opt_list,
    }


def keys_for(encoded):
    return OUTER_ENC if encoded else {name: name for name in OUTER_ENC}


def test_strict_reaches_every_nested_shape_and_lenient_ignores_unknown_keys():
    from fieldwire import from_mapping

    Leaf, Other, Outer = models()
    for encoded in (False, True):
        key = keys_for(encoded)
        for shape, place in shape_mutators().items():
            clean = {key["outer_id"]: 1}
            place(clean, key, leaf_payload(encoded, 1, "ok"))
            assert from_mapping(Outer, clean, encoded=encoded, strict=True) is not None
            noisy = {key["outer_id"]: 1}
            place(noisy, key, leaf_payload(encoded, 1, "ok", surplus=1))
            built = from_mapping(Outer, noisy, encoded=encoded)
            assert built.outer_id == 1, (shape, encoded)
            try:
                from_mapping(Outer, noisy, encoded=encoded, strict=True)
            except ValueError:
                pass
            else:
                raise AssertionError(f"strict=True ignored a nested unexpected key ({shape}, encoded={encoded})")
            # a top-level unexpected key keeps raising too
            try:
                from_mapping(Outer, {**clean, "stray": 1}, encoded=encoded, strict=True)
            except ValueError:
                pass
            else:
                raise AssertionError("strict top-level unexpected key accepted")


def test_nested_missing_and_collision_errors_are_value_errors_in_every_shape():
    from fieldwire import from_mapping

    Leaf, Other, Outer = models()
    for encoded in (False, True):
        key = keys_for(encoded)
        for shape, place in shape_mutators().items():
            missing = {key["outer_id"]: 1}
            place(missing, key, {"label": "no id"})
            for strict in (False, True):
                try:
                    from_mapping(Outer, missing, encoded=encoded, strict=strict)
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"missing nested required field accepted ({shape}, {encoded})")
            clash = {key["outer_id"]: 1}
            place(clash, key, {"leaf_id": 1, "leafId": 2, "label": "x"})
            try:
                from_mapping(Outer, clash, encoded=encoded)
            except ValueError:
                pass
            else:
                raise AssertionError(f"nested alias collision accepted ({shape}, {encoded})")
        # the opposite name domain is not recognised inside nested mappings
        wrong = {key["outer_id"]: 1, key["leaf_list"]: [leaf_payload(not encoded, 1, "x")]}
        try:
            from_mapping(Outer, wrong, encoded=encoded)
        except ValueError:
            pass
        else:
            raise AssertionError(f"nested keys of the wrong name domain accepted (encoded={encoded})")


def test_outer_contract_is_unchanged():
    from fieldwire import from_mapping

    Leaf, Other, Outer = models()
    for bad in ([("outer_id", 1)], 3, None):
        try:
            from_mapping(Outer, bad)
        except TypeError:
            pass
        else:
            raise AssertionError("non-mapping accepted")
    try:
        from_mapping(Outer, {})
    except ValueError:
        pass
    else:
        raise AssertionError("missing outer required field accepted")
    assert from_mapping(Outer, {"outer_id": 1, "extra": 2}) == Outer(1)
    assert from_mapping(Leaf, {"leaf_id": 1}) == Leaf(1)
    assert from_mapping(Leaf, {"leafId": 4, "label": "x"}, encoded=True, strict=True) == Leaf(4, "x")


def main():
    test_every_container_shape_converts_in_both_name_domains()
    test_round_trip_with_asdict_is_the_python_name_payload()
    test_containers_are_fresh_and_unmatched_values_pass_through()
    test_strict_reaches_every_nested_shape_and_lenient_ignores_unknown_keys()
    test_nested_missing_and_collision_errors_are_value_errors_in_every_shape()
    test_outer_contract_is_unchanged()


if __name__ == "__main__":
    main()
    print("future-2: ok")
