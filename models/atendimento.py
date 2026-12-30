from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import relationship

from database import Base


class Atendimento(Base):
    __tablename__ = 'atendimentos'

    id = Column(Integer, primary_key=True, autoincrement=True)
    barbeiro_id = Column(Integer, ForeignKey('usuarios.id'), nullable=False)
    cliente_nome = Column(String, nullable=True)
    data_criacao = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    data_fechamento = Column(DateTime, nullable=True)
    status = Column(String, default='ABERTO', nullable=False)
    forma_pagamento = Column(String, nullable=True)
    total = Column(Numeric(10, 2), default=0, nullable=False)
    observacao = Column(String, nullable=True)
    editado_por = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    editado_em = Column(DateTime, nullable=True)

    barbeiro = relationship('Usuario', foreign_keys=[barbeiro_id])
    editador = relationship('Usuario', foreign_keys=[editado_por])
    itens = relationship(
        'ItemAtendimento',
        back_populates='atendimento',
        cascade='all, delete-orphan',
    )

    def recalcular_total(self):
        self.total = sum(
            (item.preco_unitario * item.quantidade) for item in self.itens
        )

class ItemAtendimento(Base):
    __tablename__ = 'itens_atendimento'

    id = Column(Integer, primary_key=True, autoincrement=True)
    atendimento_id = Column(Integer, ForeignKey('atendimentos.id'), nullable=False)
    tipo = Column(String, nullable=False)                       # SERVICO | PRODUTO
    servico_id = Column(Integer, ForeignKey('servicos.id'), nullable=True)
    produto_id = Column(Integer, ForeignKey('produtos.id'), nullable=True)
    quantidade = Column(Integer, default=1, nullable=False)
    preco_unitario = Column(Numeric(10, 2), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "(tipo = 'SERVICO' AND servico_id IS NOT NULL AND produto_id IS NULL) OR "
            "(tipo = 'PRODUTO' AND produto_id IS NOT NULL AND servico_id IS NULL)",
            name = 'ck_item_tipo_consistente',
        ),
    )

    atendimento = relationship('Atendimento', back_populates='itens')
    servico = relationship('Servico')
    produto = relationship('Produto')