def test_round_34(tmp_path):
    from importtidy import unsupported_spans
    source = 'import os\nfrom pkg import *\nimport a; import b\n'
    assert unsupported_spans(source) == ((2, 2), (3, 3))
