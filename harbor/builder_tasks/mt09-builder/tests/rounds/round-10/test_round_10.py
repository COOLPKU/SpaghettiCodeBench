def test_prune_keeps_matching_branch():
    from stackprofile import build_tree,prune_tree,walk_tree
    tree=prune_tree(build_tree([(["a","b"],1),(["x"],1)]),lambda n:n["name"]=="b")
    assert [n["name"] for n in walk_tree(tree)]==["<root>","a","b"]
