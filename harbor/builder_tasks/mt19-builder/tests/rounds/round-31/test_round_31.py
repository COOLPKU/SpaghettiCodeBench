def test_31():
 import pytest
 from mediaforge import negotiate_headers
 assert negotiate_headers(["application/json"],{"accept":"application/json"}) == "application/json"
 assert negotiate_headers(['application/json'], {'accept':'*/*;q=0'}) is None
