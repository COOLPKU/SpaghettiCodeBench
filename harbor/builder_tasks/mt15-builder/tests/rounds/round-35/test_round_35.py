def test_round_35(tmp_path):
    from importtidy import find_imports
    source = 'import os, sys\nfrom .pkg import item\ndef f():\n    import math\n'
    assert find_imports(source) == [{'module':'os'}, {'module':'sys'}, {'module':'.pkg'}]
