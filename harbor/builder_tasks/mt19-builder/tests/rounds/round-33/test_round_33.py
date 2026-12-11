def test_replace():
 from mediaforge import replace_content_type_parameters
 assert replace_content_type_parameters('text/plain; a=1;b=2',{'A':None,'b':'3'}) == 'text/plain; b=3'
 assert replace_content_type_parameters('text/plain', {'charset':'utf-8'}) == 'text/plain; charset=utf-8'
