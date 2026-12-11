def test_report_can_include_zero_cost_nodes():
    from stackprofile import build_tree,tree_report
    assert tree_report(build_tree([]),include_zero=True)[0]["name"]=="<root>"
