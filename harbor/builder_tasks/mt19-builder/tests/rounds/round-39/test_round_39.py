def test_content_length():
 from mediaforge import success_response
 status,headers,body=success_response({'é':1},'application/json')
 assert body == '{"é":1}'.encode('utf-8')
 assert headers['Content-Length'] == str(len(body))
 assert success_response({}, 'application/json')[1]['Content-Length'] == '2'
