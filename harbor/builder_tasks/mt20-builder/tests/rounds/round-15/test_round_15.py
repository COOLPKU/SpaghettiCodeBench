from types import SimpleNamespace

def test_round_15():
    import pytest
    from routekit import OperationRegistry
    r=OperationRegistry(); fn=lambda:1
    assert r.register_module('fixture', SimpleNamespace(run=fn, label='x')) == ('fixture.run',)
    
    assert r.operation_ids == ('fixture.run',)
