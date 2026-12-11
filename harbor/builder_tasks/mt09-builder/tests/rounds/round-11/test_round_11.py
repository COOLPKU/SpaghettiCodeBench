def test_traversal_depth_bound():
    from stackprofile import build_tree,walk_tree
    assert [n["name"] for n in walk_tree(build_tree([(["a","b"],1)]),1)]==["<root>","a"]
