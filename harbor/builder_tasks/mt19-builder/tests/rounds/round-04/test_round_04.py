def test_range_match():
 from mediaforge import is_media_type_compatible
 assert is_media_type_compatible('application/problem+json','application/*+json')
 assert not is_media_type_compatible('text/plain','application/*')
