import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from dependencies import pegar_session
from main import app

############# BANCO TESTE, NÃO AFETA O PRINCIPAL DO PROJETO ###############

engine_teste = create_engine(
    'sqlite://',
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,
)

SessionTeste = sessionmaker(bind=engine_teste)