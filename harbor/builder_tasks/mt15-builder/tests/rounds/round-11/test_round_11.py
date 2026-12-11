def test_round_11(tmp_path):
    from importtidy import organize
    header = '#!/usr/bin/env python3\n# coding: utf-8\n'
    assert organize(header + 'import zeta\nimport alpha\n') == header + 'import alpha\nimport zeta\n'
