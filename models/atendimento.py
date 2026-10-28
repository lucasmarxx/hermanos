from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Numeric, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base

class Atendimento(Base):
    __tablename__ = 'atendimentos'

    id = Column(Integer, primary_key=True, autoincrement=True)
    barbeiro_id = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    cliente_nome = Column(String, nullable=True)
    data_criacao = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    data_fechamento = Column(DateTime, nullable=True)
    status = Column(String, default='ABERTO', nullable=False)  # ABERTO | FINALIZADO | CANCELADO
    forma_pagamento = Column(String, nullable=True)            # DINHEIRO | PIX | DEBITO | CREDITO
    total = Column(Numeric(10, 2), default=0, nullable=False)

    barbeiro = relationship('Usuario')
    itens = relationship(
        'ItemAtendimento',
        back_populates='atendimento',
        cascade='all, delete-orphan',
    )
