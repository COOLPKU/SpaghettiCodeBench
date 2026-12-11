def test_round_40(tmp_path):
    from importtidy import organize, SourceError
    import pytest
    with pytest.raises(SourceError) as caught:
        organize('import (\n')
    assert isinstance(caught.value.__cause__, SyntaxError)
