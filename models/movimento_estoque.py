from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from database import Base


class MovimentoEstoque(Base):
    __tablename__ = 'movimentos_estoque'

    id = Column(Integer, primary_key=True, autoincrement=True)
    produto_id = Column(Integer, ForeignKey('produtos.id'), nullable=False)
    tipo = Column(String, nullable=False)  # ENTRADA | SAIDA
    quantidade = Column(Integer, nullable=False)
    motivo = Column(String, nullable=False) # VENDA | REPOSICAO | AJUSTE | CANCELAMENTO | PERDA
    usuario_id = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    data = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    produto = relationship('Produto')
    usuario = relationship('Usuario')