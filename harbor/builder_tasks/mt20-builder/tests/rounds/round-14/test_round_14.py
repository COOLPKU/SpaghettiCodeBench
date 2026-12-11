from types import SimpleNamespace

def test_round_14():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry()
    @r.operation('m.add')
    def add(a,b): return a+b
    assert r.resolve('m.add')(2,3)==5
    
    assert r.resolve('m.add') is add
