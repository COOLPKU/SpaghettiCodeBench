def test_tree_hits_and_order():
    from stackprofile import build_tree
    tree=build_tree([(["a"],1),(["b"],1)])
    assert tree["hits"]==2 and list(tree["children"])==["a","b"]
