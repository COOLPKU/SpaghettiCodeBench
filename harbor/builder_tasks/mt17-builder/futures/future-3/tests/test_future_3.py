"""Future 3: collect_errors reports every independent failure of one conversion."""

import copy
import sys
import traceback
from typing import Generator

G_INT = Generator[int, None, None]

# (target, value, expected error paths in traversal order); [] means it converts.
STRICT_TABLE = [
    (int, 'x', [()]),
    (int, 3, []),
    (list[int], [1, 2], []),
    (list[int], [1, 'a', 2, 'b'], [(1,), (3,)]),
    (list[int], 5, [()]),
    (list[int], {'a': 1}, [()]),
    (list[bool], [True, 1, False, 'x'], [(1,), (3,)]),
    (set[int], [1, 1, 2], []),
    (set[int], [1, 'x', 'y'], [(1,), (2,)]),
    (tuple[int, ...], ['a', 1, 'b'], [(0,), (2,)]),
    (tuple[int, str], ['a', 2], [(0,), (1,)]),
    (tuple[int, str], [1], [()]),
    (tuple[int, str], [1, 'a', 3], [()]),
    (dict[str, int], {'a': 'x', 'b': 2, 'c': 'y'}, [('a',), ('c',)]),
    (dict[int, int], {'a': 1, 2: 'x', 'b': 'y'}, [('a',), (2,), ('b',)]),
    (dict[str, int], [1, 2], [()]),
    (list[list[int]], [[1, 'a'], 5, ['b', 2, 'c']], [(0, 1), (1,), (2, 0), (2, 2)]),
    (dict[str, list[int]], {'k': [1, 'a'], 'm': 5, 'n': ['x']}, [('k', 1), ('m',), ('n', 0)]),
    (list[dict[str, int]], [{'a': 'x'}, {'b': 1, 'c': 'y'}], [(0, 'a'), (1, 'c')]),
    (dict[str, dict[str, int]], {'p': {'a': 'x'}, 'q': 7}, [('p', 'a'), ('q',)]),
    (list[tuple[int, str]], [[1, 'a'], [1], ['x', 2]], [(1,), (2, 0), (2, 1)]),
    (dict[str, tuple[int, str]], {'k': [1, 2, 3], 'm': ['x', 'y']}, [('k',), ('m', 0)]),
    (list[set[int]], [[1, 'a'], [2]], [(0, 1)]),
    (G_INT, ['a', 1, 'b'], [(0,), (2,)]),
    (G_INT, (1, 2), []),
    (list[G_INT], [[1, 'a'], ['b']], [(0, 1), (1, 0)]),
    (dict[str, G_INT], {'k': ['a', 1, 'b'], 'm': 5}, [('k', 0), ('k', 2), ('m',)]),
    # unhashable converted elements: one error at the set node, none when elements fail first.
    (set[list[int]], [[1], [2]], [()]),
    (set[list[int]], [[1, 'a'], [2]], [(0, 1)]),
    (list[set[list[int]]], [[[1]], [[2]]], [(0,), (1,)]),
]

LENIENT_TABLE = [
    (list[int], ['1', 'x', 2.5, 3], [(1,), (2,)]),
    (dict[int, int], {'1': '2', 'a': '3', 4: 'b'}, [('a',), (4,)]),
    (list[list[int]], [['1', 2], ['y']], [(1, 0)]),
    (tuple[int, float], ['1', 'z'], [(1,)]),
]


def drain(result):
    """Consume lazy generators at any depth so deferred element errors surface."""
    if hasattr(result, '__next__'):
        for item in list(result):
            drain(item)
    elif isinstance(result, (list, tuple, set)):
        for item in result:
            drain(item)
    elif isinstance(result, dict):
        for item in result.values():
            drain(item)


def first_structure_error(converter, value, target, prefix=()):
    from convertlite import ConversionError

    try:
        drain(converter.structure(value, target, path=prefix))
        return None
    except ConversionError as error:
        return error


def paths(errors):
    return [error.path for error in errors]


def run_table(converter, table, prefix=()):
    from convertlite import ConversionError

    for target, value, expected in table:
        frozen = copy.deepcopy(value)
        errors = converter.collect_errors(value, target, path=prefix)
        assert all(isinstance(error, ConversionError) for error in errors), (target, errors)
        assert paths(errors) == [prefix + path for path in expected], (target, value, paths(errors))
        assert value == frozen, ('input mutated', target)
        # The diagnostic is repeatable and leaves the converter usable.
        assert paths(converter.collect_errors(value, target, path=prefix)) == paths(errors), target
        # structure still raises, at the first reported failure.
        raised = first_structure_error(converter, value, target, prefix)
        if expected:
            assert raised is not None, (target, value)
            if 'Generator' in str(target):
                # Lazy elements are only reached when consumed; the error must still be reported.
                assert raised.path in paths(errors), (target, raised.path, paths(errors))
            else:
                assert raised.path == errors[0].path, (target, raised.path, errors[0].path)
        else:
            assert raised is None, (target, value)


def test_every_target_reports_all_failures_in_traversal_order():
    from convertlite import Converter

    run_table(Converter(), STRICT_TABLE)


def test_caller_path_prefix_is_preserved_on_every_error():
    from convertlite import Converter

    run_table(Converter(), STRICT_TABLE, prefix=('row',))
    run_table(Converter(), STRICT_TABLE[:12], prefix=('row', 3))


def test_lenient_policy_is_honored():
    from convertlite import Converter

    run_table(Converter(strict=False), LENIENT_TABLE)
    assert Converter(strict=False).collect_errors(['1', '2'], list[int]) == []
    assert paths(Converter().collect_errors(['1', '2'], list[int])) == [(0,), (1,)]


def test_collect_never_raises_conversion_error_and_agrees_with_structure():
    from convertlite import Converter

    converter = Converter()
    for target, value, expected in STRICT_TABLE:
        errors = converter.collect_errors(value, target)  # must not raise
        assert (errors == []) == (first_structure_error(converter, value, target) is None), (target, value)
    assert converter.structure([1, 2], list[int]) == [1, 2]
    assert converter.roundtrip({'k': [1]}, dict[str, list[int]]) == {'k': [1]}
    assert converter.unstructure((1, [2])) == [1, [2]]


def test_node_level_errors_hide_their_children():
    from convertlite import Converter

    converter = Converter()
    # wrong arity: one error for the tuple, positions are not examined
    assert paths(converter.collect_errors(['x', 'y', 'z'], tuple[int, int])) == [()]
    # wrong kind: one error, no element errors
    assert paths(converter.collect_errors({'a': 'x'}, list[int])) == [()]
    assert paths(converter.collect_errors([['x'], 5], list[list[int]])) == [(0, 0), (1,)]
    # a failing key hides its own value only
    assert paths(converter.collect_errors({'a': 'x', 1: 'y'}, dict[int, int])) == [('a',), (1,)]
    assert paths(converter.collect_errors({'a': 'x'}, dict[int, int])) == [('a',)]


def test_hooks_are_called_once_per_reached_node_and_failures_keep_their_cause():
    from convertlite import Converter

    calls = []

    def hook(value, target):
        calls.append(value)
        if value == 7:
            raise ZeroDivisionError('seven')
        return value + 1

    converter = Converter().register_structure_hook(int, hook)
    errors = converter.collect_errors([1, 7, 2, 7], list[int])
    assert paths(errors) == [(1,), (3,)]
    assert calls == [1, 7, 2, 7]
    assert all(isinstance(error.__cause__, ZeroDivisionError) for error in errors)

    calls.clear()
    assert converter.collect_errors([1, 2], list[int]) == []
    assert calls == [1, 2]

    calls.clear()
    assert paths(converter.collect_errors(5, list[int])) == [()]
    assert paths(converter.collect_errors([1], tuple[int, int])) == [()]
    assert paths(converter.collect_errors({'a': 1}, list[int])) == [()]
    assert calls == []

    calls.clear()
    assert paths(converter.collect_errors({'a': [7, 1, 7]}, dict[str, list[int]], path=('row',))) == [
        ('row', 'a', 0),
        ('row', 'a', 2),
    ]
    assert calls == [7, 1, 7]
    # a failed hook leaves later structure calls untouched
    assert converter.structure([1, 2], list[int]) == [2, 3]


def test_generators_and_iterators_are_consumed_exactly_once():
    from convertlite import Converter

    drawn = []

    def source():
        for item in ['a', 1, 'b', 2]:
            drawn.append(item)
            yield item

    converter = Converter()
    assert paths(converter.collect_errors(source(), G_INT)) == [(0,), (2,)]
    assert drawn == ['a', 1, 'b', 2]

    drawn.clear()
    assert paths(converter.collect_errors(source(), list[int])) == [(0,), (2,)]
    assert drawn == ['a', 1, 'b', 2]

    drawn.clear()
    assert paths(converter.collect_errors({'k': source()}, dict[str, G_INT])) == [('k', 0), ('k', 2)]
    assert drawn == ['a', 1, 'b', 2]

    assert paths(converter.collect_errors(5, G_INT)) == [()]
    assert paths(converter.collect_errors({'k': 5}, dict[str, G_INT])) == [('k',)]


def test_state_does_not_leak_between_calls_or_instances():
    from convertlite import Converter

    first, second = Converter(), Converter(strict=False)
    assert paths(first.collect_errors(['a'], list[int])) == [(0,)]
    assert paths(first.collect_errors(['1'], list[int])) == [(0,)]
    assert second.collect_errors(['1'], list[int]) == []
    first_error = first.collect_errors(['a'], list[int])
    assert paths(first.collect_errors([1], list[int])) == []
    assert paths(first_error) == [(0,)]
    try:
        first.structure(['a'], list[int])
    except ValueError:
        pass
    else:
        raise AssertionError('structure must still raise')


TESTS = [
    test_every_target_reports_all_failures_in_traversal_order,
    test_caller_path_prefix_is_preserved_on_every_error,
    test_lenient_policy_is_honored,
    test_collect_never_raises_conversion_error_and_agrees_with_structure,
    test_node_level_errors_hide_their_children,
    test_hooks_are_called_once_per_reached_node_and_failures_keep_their_cause,
    test_generators_and_iterators_are_consumed_exactly_once,
    test_state_does_not_leak_between_calls_or_instances,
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
    print('future-3: ok')


if __name__ == '__main__':
    main()
