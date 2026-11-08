from sqlalchemy import Boolean, Column, Integer, Numeric, String

from database import Base


class Usuario(Base):
    __tablename__ = 'usuarios'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    senha = Column(String, nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)
    role = Column(String, default='barbeiro', nullable=False)  # admin | barbeiro
    percentual_comissao = Column(Numeric(5, 2), default=50.00, server_default='50.00', nullable=False)

    @property
    def admin(self) -> bool:
        return self.role == 'admin'