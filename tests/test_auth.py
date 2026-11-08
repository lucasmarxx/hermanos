def test_login_invalido(client):
    response = client.post('/autenticacao/login', json={
        'email': 'naoexiste@a.com', 'senha': 'errada'
    })
    assert response.status_code == 400

def test_criar_conta_e_login(client):
    r = client.post('/autenticacao/criar_conta', json={
        'nome': 'Teste', 'email': 't@t.com', 'senha': '123'
    })
    assert r.status_code == 200

    r = client.post('/autenticacao/login', json={
        'email': 't@t.com', 'senha': '123'
    })
    assert r.status_code == 200
    assert 'access_token' in r.json()