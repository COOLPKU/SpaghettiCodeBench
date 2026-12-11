def test_round_04(tmp_path):
    from importtidy import organize
    source = 'from __future__ import annotations\nimport zeta\nimport alpha\n'
    output = organize(source)
    assert output == 'from __future__ import annotations\nimport alpha\nimport zeta\n'
    compile(output, '<future>', 'exec')
