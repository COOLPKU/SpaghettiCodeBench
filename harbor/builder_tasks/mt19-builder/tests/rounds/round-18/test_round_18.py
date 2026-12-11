def test_18():
 from mediaforge import validate
 assert validate({'ok':1},{'type':'object','properties':{'ok':{'type':'boolean'}}}) == ['field ok must be boolean']
 assert validate({'ok':True}, {'type':'object','properties':{'ok':{'type':'boolean'}}}) == []
