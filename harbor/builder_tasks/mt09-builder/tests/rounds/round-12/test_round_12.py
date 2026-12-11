def test_flatten_reports_depth_and_cost():
    from stackprofile import build_tree,flatten_tree
    rows=flatten_tree(build_tree([(["a"],.5)]))
    assert rows[1]["depth"]==1 and rows[1]["inclusive_time"]==.5
