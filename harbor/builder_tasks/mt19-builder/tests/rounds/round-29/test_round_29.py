def test_29():
 from mediaforge import success_response
 assert success_response({},"*/*")[0] == 200
 assert success_response({'ok':1}, '*/*')[2] == b'{"ok":1}'
 assert success_response({}, 'application/json')[1]['Content-Type'] == 'application/json'
