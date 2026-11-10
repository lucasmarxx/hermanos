import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from dependencies import pegar_session
from main import app

import random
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