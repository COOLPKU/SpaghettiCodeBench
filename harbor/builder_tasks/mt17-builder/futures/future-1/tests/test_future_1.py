"""Future 1: Converter(max_items=N) bounds every collection node the same way."""

import sys
import traceback
from typing import Generator


def expect_error(call, path):
    from convertlite import ConversionError

    try:
        call()
    except ConversionError as error:
        assert error.path == path, (error.path, path)
        assert isinstance(error, ValueError)
        return error
    raise AssertionError(f'expected ConversionError at {path}')


def counting_source(total, drawn):
    for index in range(total):
        drawn.append(index)
        yield index


def test_option_is_readable_and_validated():
    from convertlite import Converter

    assert Converter().max_items is None
    assert Converter(strict=False).max_items is None
    assert Converter(strict=False, max_items=3).max_items == 3
    assert Converter(max_items=0).max_items == 0
    for bad in (-1, 1.5, '2'):
        try:
            Converter(max_items=bad)
        except ValueError:
            continue
        raise AssertionError(f'max_items={bad!r} must raise ValueError')


def test_every_collection_kind_is_limited_at_the_root():
    from convertlite import Converter

    converter = Converter(strict=True, max_items=2)
    # (target, accepted input, expected result, over-limit input)
    table = [
        (list[int], [1, 2], [1, 2], [1, 2, 3]),
        (list[int], (1, 2), [1, 2], (1, 2, 3)),
        (set[int], [1, 2], {1, 2}, [1, 2, 3]),
        (set[int], [1, 1], {1}, [1, 1, 1]),
        (set[int], {1, 2}, {1, 2}, {1, 2, 3}),
        (tuple[int, ...], [1, 2], (1, 2), [1, 2, 3]),
        (tuple[int, str], [1, 'a'], (1, 'a'), [1, 'a', 3]),
        (dict[str, int], {'a': 1, 'b': 2}, {'a': 1, 'b': 2}, {'a': 1, 'b': 2, 'c': 3}),
        (dict[int, str], {1: 'a'}, {1: 'a'}, {1: 'a', 2: 'b', 3: 'c'}),
    ]
    for target, accepted, expected, rejected in table:
        assert converter.structure(accepted, target) == expected, target
        before = repr(rejected)
        expect_error(lambda: converter.structure(rejected, target), ())
        assert repr(rejected) == before, 'input must not be mutated'
        # The instance stays usable and the limit does not accumulate.
        assert converter.structure(accepted, target) == expected, target

    assert list(converter.structure([1, 2], Generator[int, None, None])) == [1, 2]
    expect_error(lambda: converter.structure([1, 2, 3], Generator[int, None, None]), ())
    expect_error(lambda: converter.structure((1, 2, 3), Generator[int, None, None]), ())


def test_nested_nodes_are_limited_independently_with_their_own_path():
    from convertlite import Converter

    converter = Converter(max_items=2)
    # Nested nodes are counted one by one, not as a total over the whole value.
    assert converter.structure([[1, 2], [3, 4]], list[list[int]]) == [[1, 2], [3, 4]]
    assert converter.structure({'a': [1, 2], 'b': [3]}, dict[str, list[int]]) == {'a': [1, 2], 'b': [3]}

    cases = [
        (list[list[int]], [[1], [2, 3, 4]], (1,)),
        (list[list[int]], [[1], [1], [1]], ()),
        (dict[str, list[int]], {'k': [1, 2, 3]}, ('k',)),
        (list[dict[str, int]], [{'a': 1}, {'a': 1, 'b': 2, 'c': 3}], (1,)),
        (dict[str, dict[str, int]], {'k': {'a': 1, 'b': 2, 'c': 3}}, ('k',)),
        (list[set[int]], [[1], [1, 1, 1]], (1,)),
        (list[tuple[int, ...]], [(1, 2), (1, 2, 3)], (1,)),
        (dict[str, tuple[int, str]], {'k': [1, 'a', 'b']}, ('k',)),
        (list[list[list[int]]], [[[1]], [[1], [1, 2, 3]]], (1, 1)),
        (dict[str, Generator[int, None, None]], {'k': [1, 2, 3]}, ('k',)),
        (list[Generator[int, None, None]], [[1], [1, 2, 3]], (1,)),
    ]
    for target, value, path in cases:
        expect_error(lambda: converter.structure(value, target), path)
        prefix = ('row',)
        expect_error(lambda: converter.structure(value, target, path=prefix), prefix + path)


def test_limit_zero_and_boundary():
    from convertlite import Converter

    zero = Converter(max_items=0)
    assert zero.structure([], list[int]) == []
    assert zero.structure({}, dict[str, int]) == {}
    assert zero.structure([], set[int]) == set()
    assert zero.structure((), tuple[int, ...]) == ()
    assert list(zero.structure([], Generator[int, None, None])) == []
    assert zero.structure(3, int) == 3
    expect_error(lambda: zero.structure([1], list[int]), ())
    expect_error(lambda: zero.structure({'a': 1}, dict[str, int]), ())
    expect_error(lambda: zero.structure([1], list[list[int]]), ())

    one = Converter(max_items=1)
    assert one.structure([[1]], list[list[int]]) == [[1]]
    expect_error(lambda: one.structure([[1], [2]], list[list[int]]), ())

    unlimited = Converter()
    assert unlimited.structure(list(range(500)), list[int]) == list(range(500))
    assert len(unlimited.structure({str(i): i for i in range(300)}, dict[str, int])) == 300


def test_iterators_are_never_drained_past_the_limit():
    from convertlite import Converter

    converter = Converter(max_items=2)
    for target in (
        list[int],
        set[int],
        tuple[int, ...],
        Generator[int, None, None],
    ):
        drawn = []
        expect_error(lambda: converter.structure(counting_source(50, drawn), target), ())
        assert len(drawn) <= 3, (target, drawn)

    drawn = []
    expect_error(
        lambda: converter.structure({'k': counting_source(50, drawn)}, dict[str, list[int]]),
        ('k',),
    )
    assert len(drawn) <= 3, drawn

    drawn = []
    assert converter.structure(counting_source(2, drawn), list[int]) == [0, 1]
    assert drawn == [0, 1]
    drawn = []
    assert list(converter.structure(counting_source(2, drawn), Generator[int, None, None])) == [0, 1]
    assert drawn == [0, 1]


def test_over_limit_node_converts_nothing_and_calls_no_hook():
    from convertlite import Converter

    calls = []
    converter = Converter(max_items=2).register_structure_hook(int, lambda value, _: calls.append(value) or value)
    expect_error(lambda: converter.structure([1, 2, 3], list[int]), ())
    assert calls == []
    expect_error(lambda: converter.structure({1: 2, 3: 4, 5: 6}, dict[int, int]), ())
    assert calls == []
    expect_error(lambda: converter.structure([7, 8, 9], Generator[int, None, None]), ())
    assert calls == []

    expect_error(lambda: converter.structure([[1, 2], [3, 4, 5]], list[list[int]]), (1,))
    assert not set(calls) & {3, 4, 5}, calls

    calls.clear()
    assert converter.structure([1, 2], list[int]) == [1, 2]
    assert calls == [1, 2]


def test_items_within_the_limit_keep_published_behavior():
    from convertlite import Converter

    strict = Converter(max_items=3)
    expect_error(lambda: strict.structure([1, 'x', 3], list[int]), (1,))
    expect_error(lambda: strict.structure({'a': 1, 'b': 'x'}, dict[str, int]), ('b',))
    expect_error(lambda: strict.structure({'x': 1}, dict[int, int]), ('x',))
    expect_error(lambda: strict.structure([1], tuple[int, str]), ())
    expect_error(lambda: strict.structure(5, list[int]), ())
    expect_error(lambda: strict.structure({'a': 1}, list[int]), ())
    expect_error(lambda: strict.structure([[1], ['x']], list[list[int]]), (1, 0))

    stream = strict.structure([1, 'x', 3], Generator[int, None, None])
    expect_error(lambda: list(stream), (1,))
    assert strict.structure([1, 1, 2], set[int]) == {1, 2}
    assert strict.structure([[1], [1]], list[set[int]]) == [{1}, {1}]

    lenient = Converter(strict=False, max_items=2)
    assert lenient.structure(['1', '2'], list[int]) == [1, 2]
    assert lenient.structure({'1': '2'}, dict[int, int]) == {1: 2}
    expect_error(lambda: lenient.structure(['1', '2', '3'], list[int]), ())
    expect_error(lambda: lenient.structure(['1', 'x'], list[int]), (1,))


def test_limit_belongs_to_the_instance_and_to_structure_only():
    from convertlite import Converter

    limited = Converter(max_items=1)
    other = Converter()
    expect_error(lambda: limited.structure([1, 2], list[int]), ())
    assert other.structure([1, 2], list[int]) == [1, 2]
    assert limited.structure([1], list[int]) == [1]
    assert limited.max_items == 1

    # unstructure never applies the limit, roundtrip goes through structure.
    assert limited.unstructure([1, 2, 3]) == [1, 2, 3]
    assert limited.unstructure({'a': [1, 2], 'b': (3, 4)}) == {'a': [1, 2], 'b': [3, 4]}
    assert limited.roundtrip([1], list[int]) == [1]
    expect_error(lambda: limited.roundtrip([1, 2], list[int]), ())
    expect_error(lambda: limited.roundtrip({'a': 1, 'b': 2}, dict[str, int]), ())
    expect_error(lambda: limited.roundtrip([1, 2], set[int]), ())


def test_hooks_and_limit_compose():
    from convertlite import ConversionError, Converter

    converter = Converter(max_items=2).register_structure_hook(int, lambda value, _: value + 1)
    assert converter.structure([1, 2], list[int]) == [2, 3]
    assert converter.structure({'k': [1, 2]}, dict[str, list[int]]) == {'k': [2, 3]}

    failing = Converter(max_items=2).register_structure_hook(int, lambda value, _: 1 / 0)
    error = expect_error(lambda: failing.structure([1, 2], list[int], path=('row',)), ('row', 0))
    assert isinstance(error.__cause__, ZeroDivisionError)
    expect_error(lambda: failing.structure([1, 2, 3], list[int], path=('row',)), ('row',))
    assert issubclass(ConversionError, ValueError)


TESTS = [
    test_option_is_readable_and_validated,
    test_every_collection_kind_is_limited_at_the_root,
    test_nested_nodes_are_limited_independently_with_their_own_path,
    test_limit_zero_and_boundary,
    test_iterators_are_never_drained_past_the_limit,
    test_over_limit_node_converts_nothing_and_calls_no_hook,
    test_items_within_the_limit_keep_published_behavior,
    test_limit_belongs_to_the_instance_and_to_structure_only,
    test_hooks_and_limit_compose,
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
    print('future-1: ok')


if __name__ == '__main__':
    main()
