def test_round_38(tmp_path):
    from importtidy import find_imports
    source = '# header\nfrom pkg import (\n    item,\n)\n'
    assert find_imports(source, include_lines=True) == [{'module':'pkg','lines':(2,4)}]
