# def test_criar_conta_e_login(client):
#     r = client.post('/autenticacao/criar_conta', json={
#         'nome': 'Teste', 'email': 't@t.com', 'senha': '123'
#     })
#     assert r.status_code == 200

#     r = client.post('/autenticacao/login', json={
#         'email': 't@t.com', 'senha': '123'
#     })
#     assert r.status_code == 200
#     assert 'access_token' in r.json()

def test_checar_estoque_toddynho(client):
    response = client.get('/produtos')

def test_estoque_toddynho(client):
    r = client.post('/produtos', json={
        'nome': 'toddynho',
        'preco_venda': 5,
        'estoque_atual': 50,
        'estoque_minimo': 5
    })

    assert r.status_code == 401

def test_estoque_coca_zero(client):
    r = client.post('/produtos', json={
        'nome': 'coca zero',
        'preco_venda': 5,
        'estoque_atual': 50,
        'estoque_minimo': 5
    })
    assert r.status_code == 401