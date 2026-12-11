def test_round_33(tmp_path):
    from importtidy import organize_result
    from dataclasses import FrozenInstanceError
    import pytest
    result = organize_result('import zeta\nimport alpha\n')
    assert result.changed and result.source == 'import alpha\nimport zeta\n'
    with pytest.raises(FrozenInstanceError): result.changed = False
