def test_report_ranks_inclusive_cost():
    from stackprofile import build_tree,tree_report
    assert tree_report(build_tree([(["a"],.2),(["b"],.8)]))[0]["name"]=="<root>"
