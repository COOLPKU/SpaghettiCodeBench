def test_negotiate():
 from mediaforge import negotiate_content_type
 assert negotiate_content_type(['text/plain','application/json'],'text/*;q=0.5,application/json') == 'application/json'
