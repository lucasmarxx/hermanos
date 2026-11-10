def test_estoque_toddynho(client):
    response = client.post('/produtos', json={
        'nome': 'toddynho',
        'preco_venda': 5,
        'estoque_atual': 50,
        'estoque_minimo': 5
    })

    assert response.status_code == 200

def test_estoque_coca_zero(client):
    response = client.post('/produtos', json={
        'nome': 'coca zero',
        'preco_venda': 5,
        'estoque_atual': 50,
        'estoque_minimo': 5
    })
    assert response.status_code == 200