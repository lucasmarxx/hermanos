from sqlalchemy import Column, Integer, String, Boolean, Numeric
from database import Base

class Servico(Base):
    __tablename__ = 'servicos'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, nullable=False)
    preco = Column(Numeric(10, 2), nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)

    