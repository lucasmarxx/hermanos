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
        'estoque_atual': 0,
        'estoque_minimo': 5
    })
    assert r.status_code == 401

def test_venda_com_estoque_zerado(client, admin_token, produto_sem_estoque, atendimento_aberto):
    """ garante que o sistema não deixa vender produto sem estoque """
    response = client.post(
        f'/atendimentos/{atendimento_aberto["id"]}/produtos',
        json={'produto_id': produto_sem_estoque['id'], 'quantidade': 1},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert response.status_code == 400
    assert 'estoque insuficiente' in response.json()['detail'].lower()