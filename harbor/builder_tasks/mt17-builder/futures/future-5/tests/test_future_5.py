"""Future 5: ConversionError.value / .target describe the innermost failing node."""

import sys
import traceback
from typing import Generator

G_INT = Generator[int, None, None]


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


def caught(call):
    from convertlite import ConversionError

    try:
        drain(call())
    except ConversionError as error:
        return error
    raise AssertionError('expected ConversionError')


def check(error, path, value, target, same=True):
    assert error.path == path, (error.path, path)
    if same:
        assert error.value is value, (error.value, value)
    else:
        assert error.value == value, (error.value, value)
    assert error.target == target, (error.target, target)
    assert isinstance(error, ValueError)


def test_scalar_failures_name_the_scalar_node_at_every_depth():
    from convertlite import Converter

    strict = Converter()
    bad = 'x'
    check(caught(lambda: strict.structure(bad, int)), (), bad, int)
    check(caught(lambda: strict.structure([1, bad], list[int])), (1,), bad, int)
    check(caught(lambda: strict.structure({'k': [1, bad]}, dict[str, list[int]])), ('k', 1), bad, int)
    check(caught(lambda: strict.structure([[1], [bad]], list[list[int]])), (1, 0), bad, int)
    check(caught(lambda: strict.structure([1, 2], tuple[int, str])), (1,), 2, str, same=False)
    check(caught(lambda: strict.structure([bad], tuple[int, ...])), (0,), bad, int)
    check(caught(lambda: strict.structure([bad], set[int])), (0,), bad, int)
    flag = 1
    check(caught(lambda: strict.structure([flag], list[bool])), (0,), flag, bool)
    check(caught(lambda: strict.structure(['a'], list[float])), (0,), 'a', float, same=False)
    # the caller path prefix does not change the reported node
    check(caught(lambda: strict.structure([1, bad], list[int], path=('row', 4))), ('row', 4, 1), bad, int)


def test_lenient_constructor_and_lossy_failures():
    from convertlite import Converter

    lenient = Converter(strict=False)
    bad, lossy = 'x', 2.5
    check(caught(lambda: lenient.structure(['1', bad], list[int])), (1,), bad, int)
    check(caught(lambda: lenient.structure([lossy], list[int])), (0,), lossy, int)
    check(caught(lambda: lenient.structure({'a': bad}, dict[str, float])), ('a',), bad, float)


def test_dictionary_keys_and_values_report_their_own_node():
    from convertlite import Converter

    strict = Converter()
    key = 'a'
    check(caught(lambda: strict.structure({key: 1}, dict[int, int])), ('a',), key, int)
    item = 'y'
    check(caught(lambda: strict.structure({1: item}, dict[int, int])), (1,), item, int)
    inner = {'b': 'z'}
    check(caught(lambda: strict.structure({'k': inner}, dict[str, dict[str, int]])), ('k', 'b'), 'z', int, same=False)
    check(caught(lambda: strict.structure({'k': 5}, dict[str, dict[str, int]])), ('k',), 5, dict[str, int])


def test_collection_node_errors_report_the_collection_as_passed():
    from convertlite import Converter

    strict = Converter()
    wrong_kind = 5
    check(caught(lambda: strict.structure(wrong_kind, list[int])), (), wrong_kind, list[int])
    check(caught(lambda: strict.structure(wrong_kind, set[int])), (), wrong_kind, set[int])
    check(caught(lambda: strict.structure(wrong_kind, tuple[int, ...])), (), wrong_kind, tuple[int, ...])
    check(caught(lambda: strict.structure(wrong_kind, G_INT)), (), wrong_kind, G_INT)

    mapping = {'a': 1}
    check(caught(lambda: strict.structure(mapping, list[int])), (), mapping, list[int])
    check(caught(lambda: strict.structure(mapping, tuple[int, ...])), (), mapping, tuple[int, ...])
    check(caught(lambda: strict.structure([mapping], list[list[int]])), (0,), mapping, list[int])
    check(caught(lambda: strict.structure({'k': mapping}, dict[str, list[int]])), ('k',), mapping, list[int])

    not_a_dict = [1, 2]
    check(caught(lambda: strict.structure(not_a_dict, dict[str, int])), (), not_a_dict, dict[str, int])
    check(caught(lambda: strict.structure({'k': not_a_dict}, dict[str, dict[str, int]])), ('k',), not_a_dict, dict[str, int])
    check(caught(lambda: strict.structure({'k': 5}, dict[str, G_INT])), ('k',), 5, G_INT)

    short = [1]
    check(caught(lambda: strict.structure(short, tuple[int, str])), (), short, tuple[int, str])
    long = (1, 'a', 3)
    check(caught(lambda: strict.structure(long, tuple[int, str])), (), long, tuple[int, str])
    check(caught(lambda: strict.structure([short], list[tuple[int, str]])), (0,), short, tuple[int, str])
    check(caught(lambda: strict.structure({'k': long}, dict[str, tuple[int, str]])), ('k',), long, tuple[int, str])

    unhashable = [[1], [2]]
    check(caught(lambda: strict.structure(unhashable, set[list[int]])), (), unhashable, set[list[int]])
    nested = [unhashable]
    check(caught(lambda: strict.structure(nested, list[set[list[int]]])), (0,), unhashable, set[list[int]])

    check(caught(lambda: strict.structure(wrong_kind, list[int], path=('row',))), ('row',), wrong_kind, list[int])


def test_generator_elements_fail_with_their_own_node_when_consumed():
    from convertlite import Converter

    strict = Converter()
    bad = 'x'
    stream = strict.structure([1, bad], G_INT)  # lazy: nothing raised yet
    error = caught(lambda: stream)
    check(error, (1,), bad, int)
    check(caught(lambda: strict.structure({'k': [1, bad]}, dict[str, G_INT])), ('k', 1), bad, int)
    check(caught(lambda: strict.structure([[bad]], list[G_INT])), (0, 0), bad, int)
    check(caught(lambda: strict.structure(iter([1, bad]), G_INT)), (1,), bad, int)


def test_hook_failures_report_raw_value_and_registered_annotation():
    from convertlite import Converter

    hooked = Converter().register_structure_hook(int, lambda value, _: 1 / 0)
    raw = 7
    error = caught(lambda: hooked.structure([raw], list[int], path=('row',)))
    check(error, ('row', 0), raw, int)
    assert isinstance(error.__cause__, ZeroDivisionError)
    check(caught(lambda: hooked.structure({'k': raw}, dict[str, int])), ('k',), raw, int)
    check(caught(lambda: hooked.roundtrip([raw], list[int])), (0,), raw, int)

    texts = Converter().register_structure_hook(str, lambda value, _: int(value))
    raw = 'zz'
    check(caught(lambda: texts.structure([raw], list[str])), (0,), raw, str)


def test_unsupported_annotation_and_roundtrip_errors():
    from convertlite import Converter

    payload = b'x'
    check(caught(lambda: Converter().structure(payload, bytes)), (), payload, bytes)
    bad = 'x'
    check(caught(lambda: Converter().roundtrip({'a': [1, bad]}, dict[str, list[int]])), ('a', 1), bad, int)
    check(caught(lambda: Converter().roundtrip([1, bad], list[int])), (1,), bad, int)


def test_message_format_and_later_calls_are_unchanged():
    from convertlite import Converter

    error = caught(lambda: Converter().structure({'a': [1, 'x']}, dict[str, list[int]], path=('row',)))
    assert str(error).endswith(" @ $['row']['a'][1]"), str(error)
    assert error.path == ('row', 'a', 1)
    # successful conversions and later failures are unaffected by earlier ones
    converter = Converter()
    caught(lambda: converter.structure(['x'], list[int]))
    assert converter.structure([1], list[int]) == [1]
    second = caught(lambda: converter.structure(['y'], list[int]))
    check(second, (0,), 'y', int, same=False)


TESTS = [
    test_scalar_failures_name_the_scalar_node_at_every_depth,
    test_lenient_constructor_and_lossy_failures,
    test_dictionary_keys_and_values_report_their_own_node,
    test_collection_node_errors_report_the_collection_as_passed,
    test_generator_elements_fail_with_their_own_node_when_consumed,
    test_hook_failures_report_raw_value_and_registered_annotation,
    test_unsupported_annotation_and_roundtrip_errors,
    test_message_format_and_later_calls_are_unchanged,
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
    print('future-5: ok')


if __name__ == '__main__':
    main()
