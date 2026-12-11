def test_prune_by_cost():
    from stackprofile import build_tree,prune_by_cost,walk_tree
    t=prune_by_cost(build_tree([(["a"],.2),(["b"],.8)]),.5)
    assert [n["name"] for n in walk_tree(t)]==["<root>","b"]
