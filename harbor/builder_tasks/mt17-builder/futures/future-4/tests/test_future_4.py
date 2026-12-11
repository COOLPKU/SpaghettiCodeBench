"""Future 4: unstructure hooks apply at every node unstructure (and roundtrip) visits."""

import copy
import sys
import traceback


def plus100(value):
    return value + 100


def expect_error(call, path, cause=None):
    from convertlite import ConversionError

    try:
        call()
    except ConversionError as error:
        assert error.path == path, (error.path, path)
        assert isinstance(error, ValueError)
        if cause is not None:
            assert isinstance(error.__cause__, cause), repr(error.__cause__)
        return error
    raise AssertionError(f'expected ConversionError at {path}')


def converter_with(type_, hook):
    from convertlite import Converter

    return Converter().register_unstructure_hook(type_, hook)


def test_registration_is_fluent_and_per_instance():
    from convertlite import Converter

    converter = Converter()
    assert converter.register_unstructure_hook(int, plus100) is converter
    chained = Converter().register_unstructure_hook(int, plus100).register_unstructure_hook(str, str.upper)
    assert chained.unstructure(['a', 1]) == ['A', 101]
    assert Converter().unstructure(['a', 1]) == ['a', 1]
    assert converter.unstructure([1]) == [101]
    # re-registering replaces the hook for that class
    converter.register_unstructure_hook(int, lambda value: -value)
    assert converter.unstructure([1]) == [-1]


def test_scalar_hook_reaches_every_node_kind():
    converter = converter_with(int, plus100)
    # (value, expected) for every container the published unstructure visits.
    table = [
        (1, 101),
        ([1, 2], [101, 102]),
        ((1, 2), [101, 102]),
        ([[1], [2, [3]]], [[101], [102, [103]]]),
        ({'a': 1, 'b': (2, 3)}, {'a': 101, 'b': [102, 103]}),
        ({1: 2}, {101: 102}),
        ({'a': {'b': {'c': 1}}}, {'a': {'b': {'c': 101}}}),
        ([{'a': 1}, {'b': [2]}], [{'a': 101}, {'b': [102]}]),
        (iter([1, 2]), [101, 102]),
        ((x for x in [1, 2]), [101, 102]),
        ({'k': iter([1, 2])}, {'k': [101, 102]}),
        ([iter([1]), iter([2])], [[101], [102]]),
        ('text', 'text'),
        (None, None),
        (1.5, 1.5),
    ]
    for value, expected in table:
        assert converter.unstructure(value) == expected, (value, expected)
    assert sorted(converter.unstructure({1, 2, 3})) == [101, 102, 103]
    assert converter.unstructure([{4}]) == [[104]]


def test_hook_is_exact_type_dispatch():
    class Tagged(int):
        pass

    converter = converter_with(int, plus100)
    assert converter.unstructure([True, False, 1]) == [True, False, 101]
    result = converter.unstructure([Tagged(5)])
    assert result == [5] and type(result[0]) is Tagged

    bools = converter_with(bool, lambda value: 'yes' if value else 'no')
    assert bools.unstructure([True, 1, False, {'k': True}]) == ['yes', 1, 'no', {'k': 'yes'}]


def test_dictionary_keys_and_values_are_both_hooked_in_order():
    seen = []

    def spy(value):
        seen.append(value)
        return value.upper()

    converter = converter_with(str, spy)
    assert converter.unstructure({'a': 'x', 'b': {'c': 'y'}}) == {'A': 'X', 'B': {'C': 'Y'}}
    assert seen == ['a', 'x', 'b', 'c', 'y']

    swap = converter_with(str, lambda value: value + '!')
    assert swap.unstructure({'k': ['v']}) == {'k!': ['v!']}


def test_container_hooks_own_their_subtree_and_are_not_rehooked():
    calls = []

    def freeze(value):
        calls.append(tuple(value))
        return {'tuple': list(value)}

    converter = converter_with(tuple, freeze).register_unstructure_hook(int, plus100)
    assert converter.unstructure({'k': (1, 2)}) == {'k': {'tuple': [1, 2]}}
    assert calls == [(1, 2)]
    assert converter.unstructure([(1,), 3]) == [{'tuple': [1]}, 103]

    nested_calls = []

    def count(value):
        nested_calls.append(value)
        return ['list', len(value)]

    lists = converter_with(list, count)
    assert lists.unstructure([[1], [2]]) == ['list', 2]
    assert nested_calls == [[[1], [2]]]
    assert lists.unstructure({'a': [1, 2], 'b': (3, [4])}) == {'a': ['list', 2], 'b': [3, ['list', 1]]}

    dicts = converter_with(dict, lambda value: sorted(value))
    assert dicts.unstructure([{'b': 1, 'a': 2}]) == [['a', 'b']]

    # a hook result is final: it is not unstructured again
    keep = converter_with(int, lambda value: (value, [value]))
    assert keep.unstructure([1]) == [(1, [1])]
    assert keep.unstructure({'a': 2}) == {'a': (2, [2])}


def test_roundtrip_applies_unstructure_hooks_and_structure_hooks_stay_separate():
    from convertlite import Converter

    converter = converter_with(int, plus100)
    table = [
        ([1, 2], list[int], [101, 102]),
        ({'a': [1], 'b': [2, 3]}, dict[str, list[int]], {'a': [101], 'b': [102, 103]}),
        ({'a': {'b': 1}}, dict[str, dict[str, int]], {'a': {'b': 101}}),
        ({1: 2}, dict[int, int], {101: 102}),
        ([[1], [2]], list[list[int]], [[101], [102]]),
        ([['x', 1]], list[tuple[str, int]], [['x', 101]]),
    ]
    for value, target, expected in table:
        assert converter.roundtrip(value, target) == expected, (target, expected)
        assert converter.unstructure(converter.structure(value, target)) == expected
    assert sorted(converter.roundtrip([1, 1, 2], set[int])) == [101, 102]

    both = Converter().register_structure_hook(int, lambda value, _: value + 1)
    both.register_unstructure_hook(int, lambda value: value * 10)
    assert both.structure([1], list[int]) == [2]
    assert both.unstructure([1]) == [10]
    assert both.roundtrip([1], list[int]) == [20]
    assert both.roundtrip({'k': [1]}, dict[str, list[int]]) == {'k': [20]}

    plain = Converter()
    assert plain.roundtrip({'k': [1]}, dict[str, list[int]]) == {'k': [1]}
    assert plain.unstructure((1, [2], {'a': (3,)})) == [1, [2], {'a': [3]}]


def test_inputs_are_not_mutated_and_hooks_run_once_per_node():
    calls = []

    def spy(value):
        calls.append(value)
        return value + 1

    converter = converter_with(int, spy)
    value = {'a': [1, 2], 'b': {'c': (3,)}}
    frozen = copy.deepcopy(value)
    assert converter.unstructure(value) == {'a': [2, 3], 'b': {'c': [4]}}
    assert value == frozen
    assert calls == [1, 2, 3]
    calls.clear()
    assert converter.unstructure(value) == {'a': [2, 3], 'b': {'c': [4]}}
    assert calls == [1, 2, 3]


def test_hook_failures_become_conversion_errors_with_the_node_path():
    def explode_on(bad):
        def hook(value):
            if value == bad:
                raise RuntimeError('boom')
            return value + 1
        return hook

    converter = converter_with(int, explode_on(7))
    expect_error(lambda: converter.unstructure(7), (), RuntimeError)
    expect_error(lambda: converter.unstructure([1, 7, 3]), (1,), RuntimeError)
    expect_error(lambda: converter.unstructure((1, 2, 7)), (2,), RuntimeError)
    expect_error(lambda: converter.unstructure({'a': [5, 7]}), ('a', 1), RuntimeError)
    expect_error(lambda: converter.unstructure({'a': 1, 'b': 7}), ('b',), RuntimeError)
    expect_error(lambda: converter.unstructure({7: 1}), (7,), RuntimeError)
    expect_error(lambda: converter.unstructure(iter([1, 7])), (1,), RuntimeError)
    expect_error(lambda: converter.unstructure([[1], [2, 7]]), (1, 1), RuntimeError)
    expect_error(lambda: converter.unstructure([iter([7])]), (0, 0), RuntimeError)

    error = expect_error(lambda: converter.unstructure({'a': [5, 7]}, path=('row',)), ('row', 'a', 1))
    assert str(error).endswith(" @ $['row']['a'][1]"), str(error)
    expect_error(lambda: converter.unstructure(7, path=('row', 2)), ('row', 2))

    keys = converter_with(str, lambda value: 1 / 0 if value == 'bad' else value)
    expect_error(lambda: keys.unstructure({'ok': 1, 'bad': 2}), ('bad',), ZeroDivisionError)
    expect_error(lambda: keys.unstructure({'k': ['fine', 'bad']}), ('k', 1), ZeroDivisionError)

    containers = converter_with(tuple, lambda value: 1 / 0)
    expect_error(lambda: containers.unstructure({'k': (1,)}), ('k',), ZeroDivisionError)
    expect_error(lambda: containers.unstructure((1,)), (), ZeroDivisionError)

    # the converter is still usable after a failure
    assert converter.unstructure([1, 2]) == [2, 3]


def test_roundtrip_hook_failures_report_the_structured_position():
    converter = converter_with(int, lambda value: 1 / 0 if value == 7 else value)
    expect_error(lambda: converter.roundtrip([1, 7], list[int]), (1,), ZeroDivisionError)
    expect_error(lambda: converter.roundtrip({'a': [5, 7]}, dict[str, list[int]]), ('a', 1), ZeroDivisionError)
    assert converter.roundtrip([1, 2], list[int]) == [1, 2]


TESTS = [
    test_registration_is_fluent_and_per_instance,
    test_scalar_hook_reaches_every_node_kind,
    test_hook_is_exact_type_dispatch,
    test_dictionary_keys_and_values_are_both_hooked_in_order,
    test_container_hooks_own_their_subtree_and_are_not_rehooked,
    test_roundtrip_applies_unstructure_hooks_and_structure_hooks_stay_separate,
    test_inputs_are_not_mutated_and_hooks_run_once_per_node,
    test_hook_failures_become_conversion_errors_with_the_node_path,
    test_roundtrip_hook_failures_report_the_structured_position,
]


def main():
    failed = 0
    for test in TESTS:
        try:
            test()
        except Exception:
            failed += 1
            print(f'FAIL: {test.__name__}')
            traceback.print_exc()
    if failed:
        sys.exit(1)
    print('future-4: ok')


if __name__ == '__main__':
    main()
