def test_tree_costs_are_inclusive_and_self():
    from stackprofile import build_tree
    tree=build_tree([(["a","b"],.5),(["a"],.25)])
    assert tree["children"]["a"]["inclusive_time"]==.75
    assert tree["children"]["a"]["self_time"]==.25
