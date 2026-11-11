import random

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from dependencies import pegar_session
from main import app
from models import Usuario

servicos_atendimento = ['corte social', 'corte degrade', 'degrade e barba']
randomiza_atendimento = random.randint(1, len(servicos_atendimento))

############# BANCO TESTE, NÃO AFETA O PRINCIPAL DO PROJETO ###############

engine_teste = create_engine(
    'sqlite://',
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,
)

SessionTeste = sessionmaker(bind=engine_teste)

@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine_teste)
    app.dependency_overrides[pegar_session] = lambda: SessionTeste()
    with TestClient(app) as c:
        yield c

    Base.metadata.drop_all(bind=engine_teste)
    app.dependency_overrides.clear()

@pytest.fixture
def admin_token(client):
    client.post('/autenticacao/criar_conta', json={
        'nome': 'Admin', 'email': 'admin@a.com', 'senha': '123'
    })
    session = SessionTeste()
    user = session.query(Usuario).filter(Usuario.email == 'admin@a.com').first()
    user.role = 'admin'
    session.commit()
    session.close()

    r = client.post('/autenticacao/login', json={
        'email': 'admin@a.com', 'senha': '123'
    })
    return r.json()['access_token']

@pytest.fixture
def produto_sem_estoque(client, admin_token):
    response = client.post('/produtos/', json = {
        'nome': 'Coca-Cola Zero',
        'preco_venda': 6,
        'estoque_atual': 0,    ## já nasce zerado, fins de teste
        'estoque_minimo': 3
    }, headers ={"Authorization": f"Bearer {admin_token}"})
    return response.json()

@pytest.fixture
def atendimento_aberto(client, admin_token):
    r = client.post('/servicos/', json={
        'nome': 'corte social', 'preco': 25
    }, headers={'Authorization': f'Bearer {admin_token}'})
    
    servico = r.json()

    r = client.post('/atendimentos/', json={
        'servico_ids': [servico['id']],
    }, headers={'Authorization': f'Bearer {admin_token}'})
    return r.json()