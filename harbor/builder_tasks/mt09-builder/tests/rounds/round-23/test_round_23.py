def test_display_path():
    from stackprofile import display_path
    assert display_path(["module","func"])=="module -> func"
