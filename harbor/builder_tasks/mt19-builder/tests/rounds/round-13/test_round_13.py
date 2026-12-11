def test_13():
 from mediaforge import validate
 assert validate({}, {'type':'object','required':['id']}) == ['missing required field: id']
 assert validate({'id':1}, {'type':'object','required':['id']}) == []
