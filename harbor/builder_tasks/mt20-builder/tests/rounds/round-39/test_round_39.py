from types import SimpleNamespace

def test_round_39():
    import pytest
    from routekit import qualify_relative
    assert qualify_relative('show','api.pets') == 'api.pets.show'
    assert qualify_relative('.pets.show','api') == 'api.pets.show'
    assert qualify_relative('other.show','api') == 'other.show'
    with pytest.raises(ValueError): qualify_relative('show','')
