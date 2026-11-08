from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship

from database import Base


class Comissao(Base):
    __tablename__ = 'comissoes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    atendimento_id = Column(Integer, ForeignKey('atendimentos.id'), nullable=False)
    barbeiro_id = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)       ## Valor em R$ de comissao
    percentual = Column(Numeric(5, 2), nullable=False)   ## Ex: 50.00 = 50%
    pago = Column(Boolean, default=False, nullable=False)
    data_pagamento = Column(DateTime, nullable=True)
    data_criacao = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    atendimento = relationship('Atendimento')
    barbeiro = relationship('Usuario')