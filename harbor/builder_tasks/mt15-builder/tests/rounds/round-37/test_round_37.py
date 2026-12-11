def test_round_37(tmp_path):
    from importtidy import find_imports
    records = find_imports('from math import sqrt as root, pi\n', include_names=True)
    assert records == [{'module':'math', 'names':(('sqrt','root'),('pi',None))}]
