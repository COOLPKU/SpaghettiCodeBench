def test_stacks_containing_frame_keeps_order():
    from stackprofile import Profile,stacks_containing
    assert stacks_containing(Profile([(["a"],1),(["b","a"],2)]),"a")==[(( "a",),1.0),(( "b","a"),2.0)]
