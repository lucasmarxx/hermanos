from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base

class MovimentoEstoque(Base):
    __tablename__ = 'movimentos_estoque'

    id = Column(Integer, primary_key=True, autoincrement=True)
    produto_id = Column(Integer, ForeignKey('produtos.id'), nullable=False)
    tipo = Column(String, nullable=False)  # ENTRADA | SAIDA
    quantidade = Column(Integer, nullable=False)
    motivo = Column(String, nullable=False) # VENDA | REPOSICAO | AJUSTE | CANCELAMENTO | PERDA
    usuario_id = Column(Integer, ForeignKey('usuarios.id'), nullable=True)
    data = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    produto = relationship('Produto')
    usuario = relationship('Usuario')