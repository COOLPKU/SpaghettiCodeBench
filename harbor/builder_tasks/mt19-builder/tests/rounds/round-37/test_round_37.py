def test_examples():
 from mediaforge import example_from_schema
 schema={'type':'object','properties':{'id':{'type':'integer'},'name':{'example':'Ada'}}}
 assert example_from_schema(schema) == {'id':0,'name':'Ada'}
 assert example_from_schema({'type':'string','example':None}) is None
 assert example_from_schema({'type':'string','enum':['a','b']}) == 'a'
 assert example_from_schema({'type':'object','properties':{'n':{'type':'integer'},'ok':{'type':'boolean'}}}) == {'n':0,'ok':False}
