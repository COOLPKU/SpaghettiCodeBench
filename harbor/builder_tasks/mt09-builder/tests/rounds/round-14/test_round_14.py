def test_report_can_rank_self_cost():
    from stackprofile import build_tree,tree_report
    rows=tree_report(build_tree([(["a"],.2),(["b"],.8)]),by="self_time")
    assert rows[0]["name"]=="b"
