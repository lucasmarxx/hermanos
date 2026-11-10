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

def test_abrir_atendimento(client):
    r = client.post('/atendimentos', json={
        'servico_ids': [1, 2],
        'barbeiro_id': 2
    })
    assert r.status_code == 401

def test_adicionar_produto(client):
    r = client.post('/atendimentos/3/produtos', json={
        'produto_id': 4,
        'quantidade': 10
    })
    assert r.status_code == 401

def test_deletar_item(client):
    r = client.delete('/atendimentos/3/itens/4')
    assert r.status_code == 401

def test_finalizar_atendimento(client):
    r = client.post('/atendimentos/3/finalizar', json={
        'forma_pagamento': 5
    })
    assert r.status_code == 401