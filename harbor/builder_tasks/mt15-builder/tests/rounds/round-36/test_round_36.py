def test_round_36(tmp_path):
    from importtidy import find_imports
    source = 'import pkgextra\nimport pkg.sub\nfrom pkg import item\n'
    assert find_imports(source, module_prefix='pkg') == [{'module':'pkg.sub'}, {'module':'pkg'}]
