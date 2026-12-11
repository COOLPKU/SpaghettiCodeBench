"""Future 2: collection-target hooks and the caller path they keep on failure."""

from convertlite import ConversionError, Converter


def expect_error(call, path, fragment=None):
    try:
        call()
    except ConversionError as error:
        assert error.path == path, (error.path, path)
        if fragment is not None:
            assert fragment in str(error), str(error)
        return error
    raise AssertionError(f'expected ConversionError at {path}')


def test_root_collection_hook_failure_keeps_the_caller_prefix():
    def explode(value, target):
        raise ValueError('boom')

    converter = Converter().register_structure_hook(list[int], explode)
    error = expect_error(
        lambda: converter.structure([1, 2], list[int], path=('row',)),
        ('row',),
        'boom',
    )
    assert str(error).endswith(" @ $['row']"), str(error)

    plain = expect_error(lambda: converter.structure([1, 2], list[int]), (), 'boom')
    assert str(plain).endswith(' @ $'), str(plain)


def test_collection_hook_replaces_conversion_of_its_node():
    seen = []

    def tag(value, target):
        seen.append((value, target))
        return ('hook', tuple(value))

    converter = Converter().register_structure_hook(list[int], tag)
    assert converter.structure([1, 2], list[int]) == ('hook', (1, 2))
    assert seen == [([1, 2], list[int])]

    # Strictness and nested targets are not reached once the hook owns the node.
    assert converter.structure(['1', '2'], list[int]) == ('hook', ('1', '2'))
    assert len(seen) == 2


def test_collection_hook_dispatch_matches_the_exact_annotation():
    calls = []

    def mark(value, target):
        calls.append(value)
        return ['marked', list(value)]

    converter = Converter().register_structure_hook(list[int], mark)
    # list[list[int]] has no hook, its inner list[int] nodes do.
    assert converter.structure([[1], [2]], list[list[int]]) == [
        ['marked', [1]],
        ['marked', [2]],
    ]
    assert calls == [[1], [2]]

    assert converter.structure({'k': [3]}, dict[str, list[int]]) == {'k': ['marked', [3]]}
    assert calls == [[1], [2], [3]]


def test_collection_hook_failure_deep_in_a_mapping_keeps_the_node_path():
    def explode(value, target):
        raise RuntimeError('nope')

    converter = Converter().register_structure_hook(tuple[int, str], explode)
    expect_error(
        lambda: converter.structure({'k': [1, 'x']}, dict[str, tuple[int, str]]),
        ('k',),
        'nope',
    )
    error = expect_error(
        lambda: converter.structure({'k': [1, 'x']}, dict[str, tuple[int, str]], path=('row',)),
        ('row', 'k'),
        'nope',
    )
    assert str(error).endswith(" @ $['row']['k']"), str(error)


def test_element_hooks_and_element_paths_are_unchanged():
    converter = Converter().register_structure_hook(int, lambda value, _: value + 1)
    assert converter.structure([1, 2], list[int]) == [2, 3]
    assert converter.structure({1: 'x'}, dict[int, str]) == {2: 'x'}

    failing = Converter().register_structure_hook(int, lambda value, _: 1 / 0)
    expect_error(
        lambda: failing.structure(['x'], list[int], path=('row',)),
        ('row', 0),
    )
    expect_error(
        lambda: failing.structure({'k': 'x'}, dict[str, int]),
        ('k',),
    )


def test_hooks_stay_instance_local():
    hooked = Converter().register_structure_hook(list[int], lambda value, target: 'hooked')
    plain = Converter()
    assert hooked.structure([1], list[int]) == 'hooked'
    assert plain.structure([1], list[int]) == [1]

    plain.register_structure_hook(list[str], lambda value, target: 'strings')
    assert plain.structure(['a'], list[str]) == 'strings'
    assert hooked.structure(['a'], list[str]) == ['a']


def main():
    test_root_collection_hook_failure_keeps_the_caller_prefix()
    test_collection_hook_replaces_conversion_of_its_node()
    test_collection_hook_dispatch_matches_the_exact_annotation()
    test_collection_hook_failure_deep_in_a_mapping_keeps_the_node_path()
    test_element_hooks_and_element_paths_are_unchanged()
    test_hooks_stay_instance_local()


if __name__ == '__main__':
    main()
    print('future-2: ok')
