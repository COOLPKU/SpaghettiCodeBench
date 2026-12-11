def test_report_limit_and_tie_order():
    from stackprofile import build_tree,tree_report
    assert [r["name"] for r in tree_report(build_tree([(["a"],1),(["b"],1)]),limit=2)]==["<root>","a"]
