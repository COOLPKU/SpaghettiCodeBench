def test_specific_quality():
 from mediaforge import media_type_quality
 assert media_type_quality('application/json','*/*;q=1,application/json;q=0') == 0
